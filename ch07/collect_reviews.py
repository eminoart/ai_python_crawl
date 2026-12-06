"""리뷰가 많은 상품 5개의 리뷰를 '더 보기' API로 끝까지 받는다."""
import json
import time
from pathlib import Path
from urllib.robotparser import RobotFileParser

import pandas as pd
import requests

API_URL = "https://crawlingstudy-dd3c9.web.app/shop/api/reviews/"
ROBOTS_URL = "https://crawlingstudy-dd3c9.web.app/robots.txt"
USER_AGENT = "my-crawler/1.0 (+https://example.com/contact)"
TIMEOUT = 10  # 초
PAUSE = 1  # 요청 사이에 쉬는 초
MAX_PAGES = 30  # 안전장치: 상품 하나에서 넘길 최대 쪽수
TOP_N = 5  # 리뷰 수 상위 몇 개 상품
FIELDS = ["id", "rating", "body"]  # 남길 필드(날짜·옵션은 버림)
HERE = Path(__file__).parent
PRODUCTS_CSV = HERE / "products.csv"  # collect_products.py 결과
JSON_PATH = HERE / "reviews_raw.json"


def read_robots(session):
    response = session.get(ROBOTS_URL, timeout=TIMEOUT)
    status = response.status_code
    robots = RobotFileParser()
    if status == 200:
        text = response.content.decode("utf-8")  # 표준이 UTF-8
        robots.parse(text.splitlines())
    elif status in (401, 403) or status >= 500:
        robots.parse(["User-agent: *", "Disallow: /"])  # 모두 막음
    else:
        robots.parse([])  # 404 등 robots.txt 없음: 모두 허용
    return robots


def pick_products():
    """리뷰 수가 많은 순으로 TOP_N개(같으면 목록 순서)."""
    df = pd.read_csv(PRODUCTS_CSV)
    top = df.nlargest(TOP_N, "리뷰수")
    return dict(zip(top["상품번호"], top["리뷰수"]))  # {번호: 리뷰 수}


def fetch_reviews(session, robots, product_id):
    """has_more가 거짓일 때까지 쪽을 넘겨 (리뷰, 멈춘 이유)."""
    reviews = []
    for page in range(1, MAX_PAGES + 1):
        url = f"{API_URL}{product_id}/{page}.json"
        if not robots.can_fetch(USER_AGENT, url):
            return reviews, "robots.txt가 막은 주소"
        time.sleep(PAUSE)
        response = session.get(url, timeout=TIMEOUT)
        response.raise_for_status()  # 4xx·5xx면 멈춤
        data = response.json()
        if not data["reviews"]:
            return reviews, "빈 쪽"
        for review in data["reviews"]:
            row = {key: review[key] for key in FIELDS}
            row["product_id"] = product_id  # 어느 상품 리뷰인지
            reviews.append(row)
        if not data["has_more"]:
            return reviews, f"has_more 거짓({page}쪽)"
    return reviews, f"MAX_PAGES({MAX_PAGES})에 닿음"


def main():
    started = time.time()
    picked = pick_products()
    rows, differ = [], []
    with requests.Session() as session:
        session.headers["User-Agent"] = USER_AGENT
        robots = read_robots(session)
        for product_id, count in picked.items():
            reviews, reason = fetch_reviews(session, robots, product_id)
            print(f"{product_id}: 리뷰 {len(reviews)}개 (목록 {count}개)"
                  f" / 멈춘 이유: {reason}")
            if len(reviews) != count:
                differ.append(product_id)
            rows += reviews
    with open(JSON_PATH, "w", encoding="utf-8") as file:
        json.dump(rows, file, ensure_ascii=False, indent=2)
    print(f"상품 {len(picked)}개, 리뷰 {len(rows)}개, "
          f"약 {time.time() - started:.0f}초")
    print("리뷰 수가 목록과 다른 상품:", differ)
    print(f"저장: {JSON_PATH.name}")


if __name__ == "__main__":
    main()
