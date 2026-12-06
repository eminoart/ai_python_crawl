"""/shop/ 목록 1쪽의 번호 링크를 따라 돌며 products.csv로 저장한다."""
import re
import time
from pathlib import Path
from urllib.parse import urljoin

import pandas as pd
import requests
from bs4 import BeautifulSoup

START_URL = "https://crawlingstudy-dd3c9.web.app/shop/list/1.html"
USER_AGENT = "my-crawler/1.0 (+https://example.com/contact)"
TIMEOUT = 10  # 초
PAUSE = 1  # 요청 사이에 쉬는 초
CARD = "li.product"  # 상품 카드 하나
HERE = Path(__file__).parent
CSV_PATH = HERE / "products.csv"


def get_soup(session, url):
    time.sleep(PAUSE)
    response = session.get(url, timeout=TIMEOUT)
    response.raise_for_status()  # 목록을 못 받으면 멈춤
    return BeautifulSoup(response.content, "lxml")


def text_of(tag, selector):
    found = tag.select_one(selector)
    if found is None:
        return ""  # 못 찾으면 빈 값
    return found.get_text(strip=True)


def parse_won(text):
    """'39,000원' → 39000"""
    if re.fullmatch(r"[\d,]+원", text) is None:
        raise ValueError(f"가격 규칙 밖: {text!r}")
    return int(text[:-1].replace(",", ""))


def read_card(card):
    now = parse_won(text_of(card, ".price .now"))  # 판매가만
    original = text_of(card, ".price .original")  # 할인일 때만 있음
    score = text_of(card, ".score")  # '★ 4.3', 리뷰 0개면 없음
    reviews = text_of(card, ".review-count")  # '리뷰 48'
    return {
        "상품번호": card["data-product-id"],
        "상품명": text_of(card, ".name"),
        "판매가": now,
        "정가": parse_won(original) if original else now,
        "할인": original != "",
        "품절": card.select_one(".soldout") is not None,
        "평점": float(score.removeprefix("★ ")) if score else None,
        "리뷰수": int(reviews.removeprefix("리뷰 ")),
    }


def main():
    rows = []
    with requests.Session() as session:
        session.headers["User-Agent"] = USER_AGENT
        first = get_soup(session, START_URL)
        links = first.select("nav.pager a.page")  # 아래 번호 링크
        urls = [urljoin(START_URL, a["href"]) for a in links]
        soups = [first]
        for url in urls:
            soups.append(get_soup(session, url))
    for number, soup in enumerate(soups, start=1):
        cards = soup.select(CARD)
        print(f"목록 {number}쪽: 상품 {len(cards)}개")
        rows += [read_card(card) for card in cards]
    df = pd.DataFrame(rows)
    df.to_csv(CSV_PATH, index=False, encoding="utf-8-sig")
    print(f"저장: {CSV_PATH.name} ({len(df)}개)")


if __name__ == "__main__":
    main()
