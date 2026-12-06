"""검증용: 같은 입력으로 돌린 LLM 실행들의 reviews.csv를 나란히 비교한다.

  python compare_runs.py > compare.txt

독자가 쓰는 파일이 아니다. 판정 기준은 ch07/check.py와 같은 함수를 쓴다.
"조건부" 문장 목록은 연습 사이트 생성기(practice-site-src/make_shop.py).
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

import pandas as pd

HERE = Path(__file__).parent
CH07 = HERE.parents[1]
sys.path[:0] = [str(CH07), str(CH07.parent / "practice-site-src")]

import check  # noqa: E402  ch07/check.py
import chart  # noqa: E402  ch07/chart.py
from make_shop import CONDITIONAL  # noqa: E402

BEFORE = "before-defaults/"  # 장점·단점에 기본값을 넣기 전 코드로 돌린 것
RUNS = [BEFORE + "run1", BEFORE + "run2", BEFORE + "run3", BEFORE + "final",
        "run1", "run2", "run3"]
KEYS = ["리뷰id", "감정", "장점", "단점", "사이즈"]


def load_runs():
    return {name: pd.read_csv(HERE / name / "reviews.csv",
                              encoding="utf-8-sig") for name in RUNS}


def key_counts(name):
    """Gemini 원래 응답에 나온 JSON 키 이름과 횟수"""
    keys = Counter()
    log = (HERE / name / "gemini-log.jsonl").read_text("utf-8")
    for line in log.splitlines():
        text = json.loads(line)["text"] or ""
        keys.update(re.findall(r'"([^"]+)"\s*:', text))
    return dict(keys)


def summary(runs):
    print("## 실행별 요약(오류 없는 행 기준)")
    for name, df in runs.items():
        ok = df[df["오류"].isna()]
        blanks = ok[["감정", "장점", "사이즈"]].isna().sum().to_dict()
        odd = {col: dict(Counter(value for value in ok[col].dropna()
                                 if value not in allowed))
               for col, allowed in check.ALLOWED.items()}
        print(f"{name}: 행 {len(df)}, 오류 행 {df['오류'].notna().sum()}, "
              f"빈칸 {blanks}, 스키마 밖 값 {odd}")
        print(f"  응답 속 키: {key_counts(name)}")


def sentiment(df, rid):
    row = df[df["리뷰id"] == rid]
    if row.empty or pd.notna(row["오류"].iloc[0]):
        return "오류"
    value = row["감정"].iloc[0]
    return value if isinstance(value, str) else "빈칸"


def mismatch_table(runs, source):
    print("\n## 별점과 감정이 어긋난 리뷰(한 번이라도)")
    print("리뷰 | 별점 | " + " / ".join(RUNS) + " | 조건부 | 원문")
    ids = set()
    for df in runs.values():
        ok = df[df["오류"].isna()]
        ids |= set(check.mismatches(ok)["리뷰id"])
    for rid in sorted(ids):
        review = source[rid]
        values = " / ".join(sentiment(df, rid) for df in runs.values())
        cond = "예" if any(c in review["body"] for c in CONDITIONAL) else ""
        print(f"{rid} | {review['rating']} | {values} | {cond} | "
              f"{review['body']}")


def conditional(runs, source):
    ids = [rid for rid, review in source.items()
           if any(c in review["body"] for c in CONDITIONAL)]
    print(f"\n## 조건부·반어 문장이 든 리뷰 {len(ids)}건의 감정")
    for name, df in runs.items():
        counts = Counter(sentiment(df, rid) for rid in ids)
        print(f"{name}: {dict(counts)}")
    print("별점 분포:", dict(Counter(source[rid]["rating"] for rid in ids)))


def praise_as_complaint(runs, source):
    """칭찬한 바느질을 '마감·박음질' 불만으로 넣은 리뷰"""
    print("\n## 칭찬('꼼꼼')을 마감·박음질 불만으로 넣은 리뷰")
    for name, df in runs.items():
        has = df["단점"].fillna("").str.contains("마감·박음질")
        hits = [rid for rid in df[has]["리뷰id"]
                if "꼼꼼" in source[rid]["body"]
                and not re.search("실밥|박음질|풀려|지퍼|터졌",
                                  source[rid]["body"])]
        print(f"{name}: {hits}")
        for rid in hits:
            row = df[df["리뷰id"] == rid].iloc[0]
            print(f"  {rid} 별점 {row['별점']} / 장점 {row['장점']!r} / "
                  f"단점 {row['단점']!r} / 원문: {source[rid]['body']}")


def chart_numbers(runs):
    print("\n## 실행별 차트 숫자(chart.py와 같은 함수)")
    for name, df in runs.items():
        reviews = check.passed_reviews(df)
        top = chart.joined(chart.top_complaints(reviews))
        print(f"{name}: 검수 통과 리뷰 {len(reviews)}건 / 불만 상위 5: {top}")


def main():
    sample = CH07 / "data" / "reviews_sample.json"
    source = {review["id"]: review
              for review in json.loads(sample.read_text("utf-8"))}
    runs = load_runs()
    summary(runs)
    mismatch_table(runs, source)
    conditional(runs, source)
    praise_as_complaint(runs, source)
    chart_numbers(runs)


if __name__ == "__main__":
    main()
