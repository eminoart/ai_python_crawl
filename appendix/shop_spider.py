"""/shop/ 목록을 Scrapy로 끝까지 넘겨 products.csv로 저장한다.

    scrapy runspider shop_spider.py
7장 collect_products.py와 같은 셀렉터로 같은 칸을 읽는다.
"""
import re
from pathlib import Path

import scrapy

START_URL = "https://crawlingstudy-dd3c9.web.app/shop/list/1.html"
CARD = "li.product"  # 상품 카드 하나
NEXT_LINK = "a.next"  # '다음' 링크
HERE = Path(__file__).parent


def text_of(tag, selector):
    """셀렉터가 가리킨 곳의 글자. 못 찾으면 빈 값."""
    return tag.css(selector + "::text").get(default="").strip()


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
        "상품번호": card.attrib["data-product-id"],
        "상품명": text_of(card, ".name"),
        "판매가": now,
        "정가": parse_won(original) if original else now,
        "할인": original != "",
        "품절": card.css(".soldout") != [],
        "평점": float(score.removeprefix("★ ")) if score else None,
        "리뷰수": int(reviews.removeprefix("리뷰 ")),
    }


def read_total(response):
    """'총 115개 상품 · 등록순' → 115"""
    found = re.search(r"총 ([\d,]+)개", text_of(response, ".total"))
    if found is None:
        return None  # 총 개수 문구가 없는 쪽
    return int(found.group(1).replace(",", ""))


class ShopSpider(scrapy.Spider):
    name = "shop"
    start_urls = [START_URL]
    custom_settings = {
        "ROBOTSTXT_OBEY": True,  # robots.txt가 막은 주소는 받지 않음
        "USER_AGENT": "my-crawler/1.0 (+https://example.com/contact)",
        "CONCURRENT_REQUESTS_PER_DOMAIN": 1,  # 한 사이트에 한 번에 하나
        "DOWNLOAD_DELAY": 1,  # 요청 사이에 쉬는 초(7장 PAUSE)
        "AUTOTHROTTLE_ENABLED": True,  # 응답이 느려지면 더 쉰다
        "CLOSESPIDER_PAGECOUNT": 30,  # 안전장치(7장 MAX_PAGES)
        "LOG_LEVEL": "INFO",  # 요청마다 찍는 DEBUG 줄은 끈다
        "FEEDS": {
            HERE / "products.csv": {
                "format": "csv",
                "encoding": "utf-8-sig",  # 엑셀에서 한글이 안 깨지게
                "mode": "overwrite",  # 지난 결과를 덮어쓴다
                "store_empty": False,  # 0개면 지난 결과를 두고 끝냄
            },
        },
    }
    pages = 0  # 받은 목록 쪽 수
    total = None  # 페이지가 밝힌 총 개수

    def parse(self, response):
        cards = response.css(CARD)
        self.pages += 1
        self.logger.info(f"목록 {self.pages}쪽: 상품 {len(cards)}개")
        if self.total is None:
            self.total = read_total(response)
        for card in cards:
            yield read_card(card)
        next_href = response.css(NEXT_LINK + "::attr(href)").get()
        if cards and next_href:  # 빈 쪽이거나 '다음'이 없으면 멈춤
            yield response.follow(next_href)

    def closed(self, reason):
        stats = self.crawler.stats
        count = stats.get_value("item_scraped_count", 0)
        self.logger.info(f"끝난 이유: {reason} / 상품 {count}개 "
                         f"(페이지 총 {self.total}개)")
