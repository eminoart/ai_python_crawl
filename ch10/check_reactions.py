"""AI가 고른 댓글 반응을 검수한다: 오류·빠진 댓글·물음표 대조·표본.

물음표 대조에 걸린 댓글은 틀림이 아니라 '틀림 후보'다. 반어로 묻는
부정 댓글('이게 최선인가요?')도 걸리므로 사람이 읽고 정한다.
틀렸으면 reactions.csv의 반응 칸을 고친다. chart.py는 고친 값을 그린다.
"""
from pathlib import Path

import pandas as pd

HERE = Path(__file__).parent  # 이 파일이 있는 폴더(ch10)
COMMENTS_PATH = HERE / "comments.csv"  # collect_news.py 결과(원문)
REACTIONS_PATH = HERE / "reactions.csv"  # ai_reactions.py 결과
REVIEW_PATH = HERE / "reactions_review.csv"  # 사람이 확인할 댓글
REACTIONS = ["긍정", "부정", "질문"]
SAMPLE = 5  # 눈으로 볼 표본 수
SEED = 10  # 표본을 늘 같게 뽑으려고


def load():
    """원문 댓글에 AI 결과를 붙인다(AI 결과에 없는 댓글도 남김)."""
    if not REACTIONS_PATH.exists():
        raise SystemExit("reactions.csv가 없습니다. ai_reactions.py를 "
                         "돌리거나 예제의 실행 결과 파일을 복사하세요.")
    comments = pd.read_csv(COMMENTS_PATH, encoding="utf-8-sig", dtype=str,
                           keep_default_na=False)  # 'NA'도 글로
    ai = pd.read_csv(REACTIONS_PATH, encoding="utf-8-sig", dtype=str)
    return comments.merge(ai, on=["기사id", "댓글id"], how="left")


def valid_reactions(df):
    """오류가 없고 목록 안의 값인 행(차트에 쓸 행)."""
    return df[df["오류"].isna() & df["반응"].isin(REACTIONS)]


def review_candidates(df):
    """물음표가 있는데 질문이 아니거나, 없는데 질문인 행(틀림 후보)."""
    asks = df["글"].str.contains("?", regex=False)
    return df[asks != (df["반응"] == "질문")]


def main():
    df = load()
    errors = int(df["오류"].notna().sum())
    outside = df[df["오류"].isna() & ~df["반응"].isin(REACTIONS)]
    print(f"댓글 {len(df)}개 · LLM 오류 {errors}건 · "
          f"목록 밖 값 {len(outside)}건")
    counts = df["반응"].value_counts()
    print(" · ".join(f"{name} {counts.get(name, 0)}"
                     for name in REACTIONS))
    valid = valid_reactions(df)
    review = review_candidates(valid)
    print(f"물음표 대조: 틀림 후보 {len(review)}건")
    for _, row in review.iterrows():
        print(f"  {row['댓글id']} {row['반응']}: {row['글'][:30]}")
    print(f"표본 {SAMPLE}건(원문과 눈으로 대조):")
    for _, row in valid.sample(min(SAMPLE, len(valid)),
                               random_state=SEED).iterrows():
        print(f"  {row['댓글id']} {row['반응']}: {row['글'][:30]}")
    review[["기사id", "댓글id", "반응", "글"]].to_csv(
        REVIEW_PATH, index=False, encoding="utf-8-sig")
    print(f"사람 확인 {len(review)}건 → {REVIEW_PATH.name}")
    print(f"차트에 쓸 행 {len(valid)}/{len(df)}개(틀림 후보도 포함)")


if __name__ == "__main__":
    main()
