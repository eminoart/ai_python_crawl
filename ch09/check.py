"""AI가 뽑은 표를 검수한다: 목록은 손 수집과, 기술·연봉은 원문과."""
import json
import re
from pathlib import Path

import pandas as pd
from bs4 import BeautifulSoup

HERE = Path(__file__).parent
BASE_PATH = HERE / "jobs_hand.csv"  # collect_jobs.py 결과(기준값)
CSS_PATH = HERE / "jobs_css.csv"
LOG_PATH = HERE / "login_log.json"
LLM_PATH = HERE / "jobs.csv"
RAW_DIR = HERE / "raw"  # ai_jobs.py가 받은 상세 원본
ALIAS_PATH = HERE / "skills_alias.csv"  # 기술 이름 표기 → 통일 이름
FIELDS = ["제목", "회사", "경력", "마감"]  # 목록에서 대조할 칸
PREFER = ("우대", "더 좋아요")  # 이 사이트가 우대 사항에 쓰는 말
SALARY_RANGE = (1_000, 20_000)  # 만 원/년. 밖이면 이상값(저자 기준)
SIDES = {"필수_기술": "필수", "우대_기술": "우대"}  # AI 칸: 원문 쪽


def value_of(value):
    if pd.isna(value) or value == "":
        return None  # 빈칸
    return value


def compare(css, base):
    """칸마다 일치·불일치·빈칸을 세고, 맞지 않은 칸을 모은다(6장)."""
    counts = {"일치": 0, "불일치": 0, "빈칸": 0}
    problems = []
    css = css.set_index("공고번호")
    for _, row in base.iterrows():
        job_id = row["공고번호"]
        for name in FIELDS:
            got = None
            if job_id in css.index:
                got = value_of(css.at[job_id, name])
            expected = row[name]
            kind = ("일치" if got == expected
                    else "빈칸" if got is None else "불일치")
            counts[kind] += 1
            if kind != "일치":
                problems.append(f"{job_id} {name} {kind}: "
                                f"기준 {expected!r} / AI {got!r}")
    return counts, problems


def original(job_id):
    """raw/의 상세 원본에서 본문 칸(section.description)."""
    path = RAW_DIR / f"posting-{job_id}.html"
    soup = BeautifulSoup(path.read_bytes(), "lxml")
    return soup.select_one("section.description")


def parts_of(body):
    """본문을 (소제목, 글 조각)으로. 조각은 문장, '(우대)' 표시 단위."""
    heading, parts = "", []
    for node in body.find_all(string=True):  # 태그 안의 글 하나하나
        text = node.strip()
        if not text:
            continue
        if node.find_parent(["h2", "h3", "th", "strong"]):
            heading = text  # 소제목: 아래 글에 붙는다
            continue
        for sentence in re.split(r"(?<=다\.)\s+", text):
            if "(필수)" in sentence or "(우대)" in sentence:
                parts += [(heading, piece)
                          for piece in sentence.split(", ")]
            else:
                parts.append((heading, sentence))
    return parts


def side_of(parts, name):
    """기술 이름이 원문 어느 쪽에 있나: ('필수'|'우대'|None, 조각)."""
    pattern = re.compile(rf"(?<![A-Za-z]){re.escape(name)}(?![A-Za-z])",
                         re.IGNORECASE)
    found = {}
    for heading, text in parts:
        if pattern.search(text):
            marked = any(word in heading + text for word in PREFER)
            found.setdefault("우대" if marked else "필수", text)
    for side in ["필수", "우대"]:  # 필수 쪽에 한 번이라도 있으면 필수
        if side in found:
            return side, found[side]
    return None, ""


def names_of(value):
    """'SQL, Python' → ['SQL', 'Python']. 빈칸이면 빈 목록."""
    return [] if value_of(value) is None else value.split(", ")


def check_sides(llm, column):
    """AI가 이 칸에 넣은 기술이 원문에서도 같은 쪽에 있는지 센다."""
    wanted = SIDES[column]
    counts = {"맞음": 0, "반대 쪽에 있음": 0, "원문에 없는 이름": 0}
    for _, row in llm.iterrows():
        parts = parts_of(original(row["공고번호"]))
        for name in names_of(row[column]):
            side, text = side_of(parts, name)
            kind = ("맞음" if side == wanted
                    else "원문에 없는 이름" if side is None
                    else "반대 쪽에 있음")
            counts[kind] += 1
            if kind != "맞음":
                print(f"  {row['공고번호']} {name}: {kind} {text!r}")
    return counts


def career_min(text):
    """목록의 경력 글자 → 최소 연수: '경력 3~6년' → 3, '신입' → 0."""
    found = re.search(r"\d+", text)
    return int(found.group()) if found else 0


def salary_kind(row, body):
    """연봉 칸 검사 결과 한 가지: '통과'·'숫자 없음' 또는 문제 이름."""
    text = value_of(row["연봉_원문"]) or ""
    numbers = [n for n in (row["연봉_최소"], row["연봉_최대"])
               if not pd.isna(n)]
    if text and text not in body.get_text(" "):
        return "원문에 없는 표기"
    if not re.search(r"\d", text):  # '면접 후 결정' 같은 표기
        return "숫자 없는데 금액" if numbers else "숫자 없음"
    period = "월" if text.startswith("월") else "연"
    if row["연봉_기간"] != period:
        return "기간 다름"
    low, high = SALARY_RANGE
    if not numbers or not all(low <= n <= high for n in numbers):
        return "이상값"  # 월급을 12배 하지 않은 값 같은 것
    return "통과"


def salary_kinds(llm):
    return pd.Series([salary_kind(row, original(row["공고번호"]))
                      for _, row in llm.iterrows()], index=llm.index)


def check_salaries(llm):
    kinds = salary_kinds(llm)
    for index, kind in kinds.items():
        if kind not in ("통과", "숫자 없음"):
            row = llm.loc[index]
            print(f"  {row['공고번호']} {kind}: {row['연봉_원문']!r} → "
                  f"{row['연봉_기간']} {row['연봉_최소']}~{row['연봉_최대']}")
    return kinds


def career_same(llm, base):
    """AI의 경력_최소가 목록 경력 글자의 최소 연수와 같은가(행마다)."""
    careers = base.set_index("공고번호")["경력"].map(career_min)
    same = llm["경력_최소"].eq(llm["공고번호"].map(careers))
    return same.fillna(False).astype(bool)  # AI가 비운 칸은 다름


def load_alias():
    alias = pd.read_csv(ALIAS_PATH, encoding="utf-8-sig")
    return dict(zip(alias["표기"], alias["통일"]))


def count_names(llm, column, alias=None):
    """기술 이름별 공고 수. alias를 주면 통일한 이름으로 센다."""
    names = llm[column].map(names_of).explode().dropna()
    if alias is not None:
        names = names.map(lambda name: alias.get(name, name))
    counts = names.value_counts().sort_index()
    return counts.sort_values(ascending=False, kind="stable")


def check_alias(llm):
    alias = load_alias()
    before = count_names(llm, "필수_기술")
    after = count_names(llm, "필수_기술", alias)
    print(f"표기 통일({ALIAS_PATH.name}): 필수 기술 이름 "
          f"{len(before)}가지 → {len(after)}가지")
    python = [name for name in before.index if alias.get(name) == "Python"]
    print("  Python:", " · ".join(f"{name} {before[name]}"
                                  for name in python),
          f"→ {after.get('Python', 0)}")
    unknown = sorted({name for column in SIDES
                      for name in count_names(llm, column).index
                      if name not in alias})
    print("  사전에 없는 이름:", ", ".join(unknown) or "없음")


def passed_skills(llm):
    """원문과 같은 쪽에 있는 이름만, 통일한 이름으로 센다(차트용)."""
    alias = load_alias()
    counts = {}
    for column, wanted in SIDES.items():
        names = []
        for _, row in llm.iterrows():
            parts = parts_of(original(row["공고번호"]))
            names += [alias.get(name, name) for name in names_of(row[column])
                      if side_of(parts, name)[0] == wanted]
        counts[wanted] = pd.Series(names).value_counts()
    return counts


def passed_salaries(llm, base):
    """연봉 검사 '통과'이고 경력이 목록과 같은 공고만(차트용).

    뺀 공고 수도 사유별로 돌려준다: 숫자 없음 / 검수에 걸림.
    """
    kinds = salary_kinds(llm)
    keep = (kinds == "통과") & career_same(llm, base)
    blank = (kinds == "숫자 없음").sum()
    dropped = {"숫자 없음": blank,
               "검수에 걸림": len(llm) - keep.sum() - blank}
    return llm[keep], dropped


def load():
    base = pd.read_csv(BASE_PATH, encoding="utf-8-sig",
                       keep_default_na=False)
    css = pd.read_csv(CSS_PATH, encoding="utf-8-sig",
                      keep_default_na=False)
    llm = None
    if LLM_PATH.exists():
        llm = pd.read_csv(LLM_PATH, encoding="utf-8-sig",
                          dtype={"경력_최소": "Int64", "경력_최대": "Int64",
                                 "연봉_최소": "Int64", "연봉_최대": "Int64"})
    return base, css, llm


def main():
    log = json.loads(LOG_PATH.read_text(encoding="utf-8"))
    raws = len(list(RAW_DIR.glob("posting-*.html")))
    print(f"로그인 확인(ai_jobs.py): {log['로그인 확인']}번 · "
          f"풀림 {log['풀림']}번 · raw/ 상세 {raws}건")
    base, css, llm = load()
    blank = (base["본문"] == "").sum()  # 로그인 화면을 받은 행
    print(f"기준값: {BASE_PATH.name} {len(base)}행(본문이 빈 행 {blank}) / "
          f"{CSS_PATH.name} {len(css)}행")
    counts, problems = compare(css, base)
    errors = "세지 않음(jobs.csv 없음)"
    if llm is not None:
        errors = f"{llm['오류'].notna().sum()}건"
    print(f"일치 {counts['일치']} · 불일치 {counts['불일치']} · "
          f"빈칸 {counts['빈칸']} · LLM 오류 {errors}")
    for line in problems:
        print(" ", line)
    if llm is None:
        return
    llm = llm[llm["오류"].isna()]  # 오류 행은 값이 없으니 빼고 본다
    for column in SIDES:
        print(f"{column.replace('_', ' ')} 원문 대조:")
        sides = check_sides(llm, column)
        print("  " + " · ".join(f"{k} {n}" for k, n in sides.items()))
    same = career_same(llm, base)
    print(f"경력 대조(목록 글자 → 최소 연수): 같음 {same.sum()} · "
          f"다름 {(~same).sum()}")
    print("연봉 검사:")
    kinds = check_salaries(llm).value_counts()
    print("  " + " · ".join(f"{k} {n}" for k, n in kinds.items()))
    check_alias(llm)


if __name__ == "__main__":
    main()
