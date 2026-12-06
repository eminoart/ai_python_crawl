"""검수를 통과한 행으로 가격대별 상품 수와 불만 상위 5를 한 그림에."""
import platform

import matplotlib.pyplot as plt
import pandas as pd

from check import HERE, load, passed_products, passed_reviews

CHART_PATH = HERE / "chart.png"
BINS = [10_000, 20_000, 30_000, 40_000, 50_000, 60_000, 70_000]
LABELS = ["1만", "2만", "3만", "4만", "5만", "6만"]  # 원대
# 한글 글꼴: Windows는 맑은 고딕, macOS는 AppleGothic(없으면 네모 글자)
WINDOWS = platform.system() == "Windows"
FONT = "Malgun Gothic" if WINDOWS else "AppleGothic"
plt.rcParams["font.family"] = FONT


def price_bands(products):
    """만 원대별 상품 수. right=False라야 30,000원이 3만 원대에 든다."""
    bands = pd.cut(products["판매가"], bins=BINS, labels=LABELS,
                   right=False)
    return bands.value_counts(sort=False)  # 가격대 순서 그대로


def top_complaints(reviews, n=5):
    """'사이즈, 색상'처럼 쉼표로 이은 단점을 하나씩 펼쳐 센다."""
    complaints = reviews["단점"].dropna().str.split(", ").explode()
    return complaints.value_counts().head(n)  # 같은 횟수는 먼저 나온 순


def joined(counts):
    """'1만 1 · 2만 15 …'처럼 한 줄로"""
    return " · ".join(f"{name} {n}" for name, n in counts.items())


def draw(bands, complaints, review_count):
    fig, (left, right) = plt.subplots(1, 2, figsize=(10, 4))
    bands.plot.bar(ax=left, color="#4c72b0", rot=0)
    left.set_title(f"가격대별 상품 수({bands.sum()}개)")
    left.set_xlabel("판매가(원대)")
    complaints.sort_values().plot.barh(ax=right, color="#dd8452")
    right.set_title(f"불만 상위 5(리뷰 표본 {review_count}건)")
    right.set_xlabel("리뷰 수")
    right.set_ylabel("")
    fig.tight_layout()
    fig.savefig(CHART_PATH, dpi=150)


def main():
    base, css, _, llm = load()
    if llm is None:
        raise SystemExit("reviews.csv가 없습니다. "
                         "ai_reviews.py를 먼저 실행하세요.")
    products = passed_products(css, base)
    reviews = passed_reviews(llm)
    bands = price_bands(products)
    complaints = top_complaints(reviews)
    print(f"검수 통과: 상품 {len(products)}개, 리뷰 {len(reviews)}건")
    print("가격대별 상품 수:", joined(bands))
    print(f"불만 상위 5(리뷰 표본 {len(reviews)}건 기준, 상품 5개):",
          joined(complaints))
    draw(bands, complaints, len(reviews))
    print("저장:", CHART_PATH.name)


if __name__ == "__main__":
    main()
