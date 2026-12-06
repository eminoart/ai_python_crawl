"""AI가 뽑은 표를 검수한다: 시세는 손 수집과, 공시 금액은 원문 표기와."""
import json
import re
from pathlib import Path

import pandas as pd
from bs4 import BeautifulSoup

HERE = Path(__file__).parent
BASE_PATH = HERE / "quotes.csv"  # collect_quotes.py 결과(기준값)
CSS_PATH = HERE / "quotes_css.csv"
LOG_PATH = HERE / "css_log.json"
LLM_PATH = HERE / "disclosures.csv"
RAW_DIR = HERE / "raw"  # 거래일 폴더(raw/2026-12-04/ 등)
FIELDS = {"종목명": "종목명", "종가": "종가",  # css 열: 기준값 열
          "등락률": "등락률(%)", "거래량": "거래량"}
UNITS = {"원": 1, "백만 원": 1_000_000}  # 표 위 '(단위: …)'


def to_number(text):
    """'16,176,540'·'+29.88%' 같은 화면 글자를 숫자로(collect_quotes)."""
    text = text.replace(",", "").replace("%", "")
    return float(text) if "." in text else int(text)


def value_of(value, name):
    if pd.isna(value) or value == "":
        return None  # 빈칸
    return value if name == "종목명" else to_number(str(value))


def compare(css, base):
    """칸마다 일치·불일치·빈칸을 세고, 맞지 않은 칸을 모은다."""
    counts = {"일치": 0, "불일치": 0, "빈칸": 0}
    problems = []
    css = css.set_index("종목코드")
    for _, row in base.iterrows():
        code = row["종목코드"]
        for name, base_name in FIELDS.items():
            got = None
            if code in css.index:
                got = value_of(css.at[code, name], name)
            expected = row[base_name]
            kind = ("일치" if got == expected
                    else "빈칸" if got is None else "불일치")
            counts[kind] += 1
            if kind != "일치":
                problems.append(f"{code} {name} {kind}: "
                                f"기준 {expected!r} / AI {got!r}")
    return counts, problems


def passed_quotes(css, base):
    """기준값과 네 칸이 모두 맞은 종목만(차트에 쓸 행)."""
    _, problems = compare(css, base)
    bad = {line.split()[0] for line in problems}
    return base[~base["종목코드"].isin(bad)]


def read_original(doc_id):
    """최근 거래일 폴더의 공시 원본에서 본문 글자, 단위, 제출일을 읽는다."""
    path = latest_folder() / f"disclosure-{doc_id}.html"
    soup = BeautifulSoup(path.read_bytes(), "lxml")
    unit = soup.select_one("p.unit")  # 예: (단위: 백만 원)
    return {
        "본문": soup.select_one("section.body").get_text(" "),
        "단위": unit.get_text().strip("()").split(": ")[1] if unit
                else "원",
        "제출일": soup.select_one("dd.submitted").get_text()[:10],
    }


def to_won(text, unit):
    """원문 금액 표기를 원으로: '184,200'+단위, '315억 원', '1억 2,000만 원'.
    읽지 못하는 표기면 None."""
    text = text.replace(",", "").replace(" ", "")
    if text.endswith("백만원"):  # 단위를 함께 옮겨 온 경우
        text, unit = text.removesuffix("백만원"), "백만 원"
    found = re.fullmatch(r"(?:(\d+)억)?(?:(\d+)만)?원", text)
    if found and text != "원":  # 억·만이 들어간 문장 표기
        eok, man = found.groups()
        return int(eok or 0) * 100_000_000 + int(man or 0) * 10_000
    number = text.removesuffix("원")
    return int(number) * UNITS[unit] if number.isdigit() else None


def as_won(value):
    return "없음" if value is None else f"{value:,}"


def check_amounts(llm):
    """AI의 원 단위 금액을, 원문 표기를 코드로 바꾼 값과 견준다."""
    counts = {"같음": 0, "다름": 0, "원문에 없는 표기": 0, "금액 없음": 0}
    for _, row in llm[llm["오류"].isna()].iterrows():
        original = read_original(row["공시번호"])
        if row["공시일"] != original["제출일"]:
            print(f"  {row['공시번호']} 공시일 다름: 원문 "
                  f"{original['제출일']} / AI {row['공시일']}")
        ai = None if pd.isna(row["금액_원"]) else int(row["금액_원"])
        if pd.isna(row["금액_원문"]) and ai is None:
            counts["금액 없음"] += 1
            continue
        if pd.isna(row["금액_원문"]):  # 근거 없이 금액만 있음
            counts["다름"] += 1
            print(f"  {row['공시번호']} 원문 표기 없음"
                  f" / AI {as_won(ai)} 다름")
            continue
        if row["금액_원문"] not in original["본문"]:
            counts["원문에 없는 표기"] += 1
            print(f"  {row['공시번호']} 원문에 없는 표기: "
                  f"{row['금액_원문']!r}")
            continue
        won = to_won(row["금액_원문"], original["단위"])
        kind = "같음" if won is not None and won == ai else "다름"
        counts[kind] += 1
        print(f"  {row['공시번호']} {row['금액_원문']!r}"
              f"({original['단위']}) → {as_won(won)}"
              f" / AI {as_won(ai)} {kind}")
    return counts


def latest_folder():
    """raw/의 거래일 폴더 가운데 가장 최근 것(이름순이 날짜순)."""
    return max(RAW_DIR.glob("????-??-??"))


def main():
    log = json.loads(LOG_PATH.read_text(encoding="utf-8"))
    print("요청 로그(ai_disclosures.py):",
          " · ".join(f"{code} {n}번" for code, n in log.items()))
    base = pd.read_csv(BASE_PATH, encoding="utf-8-sig")
    css = pd.read_csv(CSS_PATH, encoding="utf-8-sig", dtype=str)
    print(f"기준값: quotes.csv {len(base)}행 / "
          f"quotes_css.csv {len(css)}행")
    counts, problems = compare(css, base)
    llm = None
    errors = "세지 않음(disclosures.csv 없음)"
    if LLM_PATH.exists():
        llm = pd.read_csv(LLM_PATH, encoding="utf-8-sig",
                          dtype={"금액_원": "Int64"})
        errors = f"{llm['오류'].notna().sum()}건"
    print(f"일치 {counts['일치']} · 불일치 {counts['불일치']} · "
          f"빈칸 {counts['빈칸']} · LLM 오류 {errors}")
    for line in problems:
        print(" ", line)
    if llm is not None:
        print("금액 대조(원문 표기 → 원 / AI가 옮긴 원):")
        amounts = check_amounts(llm)
        print(" · ".join(f"{name} {n}" for name, n in amounts.items()))


if __name__ == "__main__":
    main()
