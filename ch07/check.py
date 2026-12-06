"""AI가 뽑은 표를 검수한다: 목록은 손 수집과, 리뷰는 별점·원문과 대조."""
import json
import re
from pathlib import Path

import pandas as pd

from collect_products import parse_won  # 손 수집과 같은 가격 규칙

HERE = Path(__file__).parent
BASE_PATHS = [HERE / "products.csv",  # collect_products.py 결과
              HERE / "data" / "products.csv"]  # 없으면 예제 사본
REVIEW_PATHS = [HERE / "reviews_raw.json",  # collect_reviews.py 결과
                HERE / "data" / "reviews_sample.json"]
CSS_PATH = HERE / "css.csv"
CSS_INFO = HERE / "css_info.json"
REVIEWS_PATH = HERE / "reviews.csv"
ALLOWED = {"감정": ["긍정", "부정", "섞임"],  # 스키마에 적은 값
           "사이즈": ["작다", "크다", "맞다", "없음"]}
COMPLAINTS = ["사이즈", "소재·두께", "보풀·털 빠짐", "세탁 후 변형",
              "색상", "배송·포장", "마감·박음질", "기타"]  # 단점 값
SAMPLE = 5  # 눈으로 볼 표본 수


def parse_score(text):
    """'★ 4.3' → 4.3"""
    return float(text.removeprefix("★ "))


def parse_count(text):
    """'리뷰 48' → 48"""
    return int(text.removeprefix("리뷰 "))


FIELDS = {  # css.csv 열: 기준값 모양으로 바꾸는 함수(열 이름은 같음)
    "상품명": str,
    "판매가": parse_won,
    "평점": parse_score,
    "리뷰수": parse_count,
}


def first_existing(paths):
    return next(path for path in paths if path.exists())


def value_of(value, parse=None):
    if pd.isna(value) or value == "":
        return None  # 빈칸
    return parse(str(value)) if parse else value


def check_list(info, css):
    """멈춘 이유·쪽 수, 모은 개수(중복 포함)와 페이지가 밝힌 총 개수"""
    found = re.search(r"총 ([\d,]+)개", info["총개수"] or "")
    total = int(found.group(1).replace(",", "")) if found else None
    unique = css["상품번호"].nunique()
    print(f"목록: 멈춘 이유 {info['멈춘이유']} / {info['쪽']}쪽, "
          f"모은 행 {len(css)}개, 중복을 빼면 {unique}개 "
          f"(페이지 총 {total}개) → 같은가: {unique == total}")


def compare(css, base):
    """칸마다 일치·불일치·빈칸을 세고, 맞지 않은 칸을 모은다(6장)."""
    counts = {"일치": 0, "불일치": 0, "빈칸": 0}
    problems = []
    css = css.drop_duplicates("상품번호").set_index("상품번호")
    for _, row in base.iterrows():
        code = row["상품번호"]
        for name, parse in FIELDS.items():
            got = None
            if code in css.index:
                got = value_of(css.at[code, name], parse)
            expected = value_of(row[name])
            kind = ("일치" if got == expected
                    else "빈칸" if got is None else "불일치")
            counts[kind] += 1
            if kind != "일치":
                problems.append(f"{code} {name} {kind}: "
                                f"기준 {expected!r} / AI {got!r}")
    return counts, problems


def mismatches(llm):
    """별점과 AI 감정이 어긋난 리뷰: 3점 이하인데 긍정, 4점 이상인데 부정"""
    low = (llm["별점"] <= 3) & (llm["감정"] == "긍정")
    high = (llm["별점"] >= 4) & (llm["감정"] == "부정")
    return llm[low | high]


def odd_complaints(llm):
    """단점을 하나씩 펼쳐 목록에 없는 값만. 색인은 원래 행 번호."""
    complaints = llm["단점"].dropna().str.split(", ").explode()
    return complaints[~complaints.isin(COMPLAINTS)]


def check_values(llm):
    """AI 칸마다 빈칸과 스키마에 없는 값을 센다."""
    for name, allowed in ALLOWED.items():
        values = llm[name].dropna()
        odd = values[~values.isin(allowed)]
        print(f"  {name}: 빈칸 {llm[name].isna().sum()}, "
              f"스키마에 없는 값 {len(odd)} {sorted(set(odd))}")
    odd = odd_complaints(llm)
    print(f"  단점: 빈칸(불만 없음) {llm['단점'].isna().sum()}, "
          f"스키마에 없는 값이 든 행 {odd.index.nunique()}"
          f" {sorted(set(odd))}")
    print(f"  장점: 빈칸 {llm['장점'].isna().sum()}")


def cell(value):
    return value_of(value) or "빈칸"


def show(rows, bodies):
    """리뷰를 별점·AI 판정·원문과 나란히 찍는다."""
    for _, row in rows.iterrows():
        print(f"  {row['리뷰id']} 별점 {row['별점']}"
              f" / AI {cell(row['감정'])} · 단점 {cell(row['단점'])}"
              f" · 사이즈 {cell(row['사이즈'])}")
        print(f"    원문: {bodies[row['리뷰id']]}")


def check_llm(llm, bodies):
    ok = llm[llm["오류"].isna()]  # 오류 행은 값이 없으니 빼고 본다
    print(f"리뷰 {len(llm)}행 중 오류 없는 행 {len(ok)}:")
    check_values(ok)
    wrong = mismatches(ok)
    print(f"별점과 AI 감정이 어긋난 리뷰 {len(wrong)}건:")
    show(wrong, bodies)
    print(f"표본 {SAMPLE}건:")
    show(ok.sample(SAMPLE, random_state=1), bodies)


def passed_products(css, base):
    """기준값과 모든 칸이 맞은 상품만(판매가는 숫자로)."""
    _, problems = compare(css, base)
    bad = {line.split()[0] for line in problems}
    good = css.drop_duplicates("상품번호")
    good = good[~good["상품번호"].isin(bad)].copy()
    good["판매가"] = good["판매가"].map(parse_won)
    return good


def passed_reviews(llm):
    """오류 없고, 감정·단점이 스키마 값이고, 별점과 맞는 리뷰만."""
    ok = llm[llm["오류"].isna() & llm["감정"].isin(ALLOWED["감정"])]
    ok = ok.drop(odd_complaints(ok).index.unique())
    return ok.drop(mismatches(ok).index)


def load():
    base_path = first_existing(BASE_PATHS)
    base = pd.read_csv(base_path, encoding="utf-8-sig")
    css = pd.read_csv(CSS_PATH, encoding="utf-8-sig")
    info = json.loads(CSS_INFO.read_text(encoding="utf-8"))
    llm = None
    if REVIEWS_PATH.exists():
        llm = pd.read_csv(REVIEWS_PATH, encoding="utf-8-sig")
    print(f"기준값: {base_path.parent.name}/{base_path.name} "
          f"{len(base)}행 / css.csv {len(css)}행")
    return base, css, info, llm


def main():
    base, css, info, llm = load()
    check_list(info, css)
    counts, problems = compare(css, base)
    errors = "세지 않음(reviews.csv 없음)"
    if llm is not None:
        errors = f"{llm['오류'].notna().sum()}건"
    print(f"일치 {counts['일치']} · 불일치 {counts['불일치']} · "
          f"빈칸 {counts['빈칸']} · LLM 오류 {errors}")
    for line in problems:
        print(" ", line)
    prices = passed_products(css, base)["판매가"]
    print(f"판매가: 최솟값 {prices.min():,}원, 최댓값 {prices.max():,}원")
    if llm is not None:
        path = first_existing(REVIEW_PATHS)
        reviews = json.loads(path.read_text(encoding="utf-8"))
        bodies = {review["id"]: review["body"] for review in reviews}
        check_llm(llm, bodies)


if __name__ == "__main__":
    main()
