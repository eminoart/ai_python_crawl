"""8장 무대 /stock/: 가상 시세표·종목 상세·공시, 가상 OpenAPI.

화면(HTML) 주소에는 요청 제한 규칙(limiter.py)을 걸고,
공식 경로인 /stock/openapi/는 인증키로 따로 관리한다.
slow를 주면 종목 상세 응답을 그만큼 늦게 보낸다(느린 서버 흉내, 8장
동시 수집 절). 요청은 도착한 시각에 세므로 요청 제한 규칙은 그대로다.
"""
import json
import time
from pathlib import Path

from mock_server.limiter import RateLimiter
from mock_server.stock import pages
from mock_server.stock.openapi import OpenApi
from mock_server.web import redirect

DATA_DIR = Path(__file__).parent / "data"
QUOTES_PER_PAGE = 30       # 시세표 한 쪽 종목 수
DISCLOSURES_PER_PAGE = 20  # 공시 목록 한 쪽 건수


def load_json(name):
    return json.loads((DATA_DIR / name).read_text(encoding="utf-8"))


def page_number(query, last):
    """?page= 값을 1~last 정수로. 아니면 None."""
    try:
        number = int(query.get("page", "1"))
    except ValueError:
        return None
    return number if 1 <= number <= last else None


def chunk(items, number, size):
    start = (number - 1) * size
    return items[start:start + size]


class StockSite:
    prefix = "/stock/"
    title = "8장 /stock/ 가상 시세·공시"

    def __init__(self, limiter=None, api=None, slow=0.0,
                 sleep=time.sleep):
        data = load_json("stocks.json")
        self.date = data["date"]
        self.stocks = data["stocks"]  # 종목코드순
        self.by_code = {stock["code"]: stock for stock in self.stocks}
        disclosures = load_json("disclosures.json")["disclosures"]
        self.disclosures = sorted(  # 최근 것부터
            disclosures, key=lambda d: d["submitted_at"], reverse=True)
        self.by_id = {d["id"]: d for d in disclosures}
        self.limiter = limiter or RateLimiter()
        self.api = api or OpenApi(self)
        self.slow = slow    # 종목 상세를 늦게 보낼 초(0이면 바로)
        self.sleep = sleep  # 테스트는 기다리지 않게 바꿔 끼운다

    def reset(self):
        self.limiter.reset()
        self.api.reset()

    def handle(self, request):
        if request.path.startswith("/stock/openapi/"):
            return self.api.handle(request)  # 요청 제한 규칙 밖
        if request.path == "/stock/openapi":
            return redirect("/stock/openapi/")
        decision = self.limiter.check(request.client)
        if decision.status == 429:
            return pages.too_many(decision.retry_after)
        if decision.status == 403:
            return pages.forbidden()
        return self.route(request)

    def route(self, request):
        path = request.path
        if path == "/stock/":
            return pages.home(self)
        if path == "/stock/quotes":
            return self.quotes(request.query)
        if path.startswith("/stock/item/"):
            stock = self.by_code.get(path.removeprefix("/stock/item/"))
            if stock is None:
                return pages.missing()
            if self.slow > 0:  # 느린 서버 흉내: 이 요청만 늦게 답함
                self.sleep(self.slow)
            return pages.item(self, stock)
        if path == "/stock/disclosures":
            return self.disclosure_list(request.query)
        if path.startswith("/stock/disclosures/"):
            key = path.removeprefix("/stock/disclosures/")
            found = self.by_id.get(key)
            return pages.disclosure(found) if found else pages.missing()
        return pages.missing()

    @property
    def quote_pages(self):
        return -(-len(self.stocks) // QUOTES_PER_PAGE)

    @property
    def disclosure_pages(self):
        return -(-len(self.disclosures) // DISCLOSURES_PER_PAGE)

    def quotes(self, query):
        number = page_number(query, self.quote_pages)
        if number is None:
            return pages.missing()
        rows = chunk(self.stocks, number, QUOTES_PER_PAGE)
        return pages.quotes(self, rows, number)

    def disclosure_list(self, query):
        number = page_number(query, self.disclosure_pages)
        if number is None:
            return pages.missing()
        rows = chunk(self.disclosures, number, DISCLOSURES_PER_PAGE)
        return pages.disclosure_list(self, rows, number)

    def disclosures_of(self, code):
        return [d for d in self.disclosures if d["code"] == code]
