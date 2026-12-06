"""AI가 뽑은 표를 검수한다: CSS는 기준값과, LLM은 소개 글 원문과 대조."""
from pathlib import Path

import pandas as pd

from clean import parse_households, parse_move_in, parse_price

HERE = Path(__file__).parent
BASE_PATHS = [HERE.parent / "ch04" / "listings_filled.csv",  # 4장 결과
              HERE / "data" / "listings_filled.csv"]  # 없으면 예제 사본
CSS_PATH = HERE / "css.csv"
LLM_PATH = HERE / "llm.csv"
FIELDS = {  # css.csv 열: (기준값 열, 기준값 모양으로 바꾸는 함수)
    "단지명": ("단지명", str),
    "분양가": ("분양가_원", parse_price),
    "세대수": ("세대수", parse_households),
    "입주": ("입주", parse_move_in),
    "잔여세대": ("잔여세대", parse_households),  # '37세대' → 37
}
LLM_FIELDS = ["역", "교통", "분", "학교", "시설"]
SAMPLE = 3  # 눈으로 볼 표본 수


def value_of(value, parse=None):
    if pd.isna(value) or value == "":
        return None  # 빈칸
    return parse(str(value)) if parse else value


def compare(css, base):
    """칸마다 일치·불일치·빈칸을 세고, 맞지 않은 칸을 모은다."""
    counts = {"일치": 0, "불일치": 0, "빈칸": 0}
    problems = []
    css = css.set_index("단지코드")
    for _, row in base.iterrows():
        code = row["단지코드"]
        for name, (base_name, parse) in FIELDS.items():
            got = None
            if code in css.index:
                got = value_of(css.at[code, name], parse)
            expected = value_of(row[base_name])
            kind = ("일치" if got == expected
                    else "빈칸" if got is None else "불일치")
            counts[kind] += 1
            if kind != "일치":
                problems.append(f"{code} {name} {kind}: "
                                f"기준 {expected!r} / AI {got!r}")
    return counts, problems


def pieces(name, value):
    """원문에서 찾을 조각: 분은 '7분' 모양, 글자는 쉼표로 나눈 조각"""
    if name == "분":
        return [f"{value}분"]
    return str(value).split(", ")


def check_llm(llm, css):
    """원문에 없는 AI 값을 찾고, 표본 몇 건을 원문과 나란히 찍는다."""
    ok = llm[llm["오류"].isna()]  # 오류 행은 값이 없으니 빼고 본다
    merged = ok.merge(css[["단지코드", "단지명", "소개"]], on="단지코드")
    print("원문에 글자 그대로 없는 AI 값:")
    for _, row in merged.iterrows():
        for name in LLM_FIELDS:
            value = value_of(row[name])
            if value is None:
                continue  # 빈칸은 원문과 견줄 것이 없다
            if not all(p in row["소개"] for p in pieces(name, value)):
                print(f"  {row['단지명']} {name}={value!r}")
                print(f"    원문: {row['소개']}")
    print(f"표본 {SAMPLE}건(원문과 AI 값):")
    for _, row in merged.sample(SAMPLE, random_state=1).iterrows():
        values = {name: value_of(row[name]) for name in LLM_FIELDS}
        print(f"  {row['단지명']} {values}")
        print(f"    원문: {row['소개']}")


def main():
    base_path = next(path for path in BASE_PATHS if path.exists())
    base = pd.read_csv(base_path, encoding="utf-8-sig",
                       dtype={"분양가_원": "Int64", "잔여세대": "Int64"})
    css = pd.read_csv(CSS_PATH, encoding="utf-8-sig")
    print(f"기준값: {base_path.parent.name}/{base_path.name} "
          f"{len(base)}행 / css.csv {len(css)}행")
    counts, problems = compare(css, base)
    llm = None
    errors = "세지 않음(llm.csv 없음)"
    if LLM_PATH.exists():
        llm = pd.read_csv(LLM_PATH, encoding="utf-8-sig",
                          dtype={"분": "Int64"})
        errors = f"{llm['오류'].notna().sum()}건"
    print(f"일치 {counts['일치']} · 불일치 {counts['불일치']} · "
          f"빈칸 {counts['빈칸']} · LLM 오류 {errors}")
    for line in problems:
        print(" ", line)
    if llm is not None:
        check_llm(llm, css)


if __name__ == "__main__":
    main()
