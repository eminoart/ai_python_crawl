"""가상 OpenAPI: 인증키를 확인하고 시세·공시 목록을 JSON으로 준다.

화면 주소의 요청 제한(429·403)은 걸지 않는다. 대신 인증키가
필요하고 하루 호출 수를 센다(서버를 다시 켜면 처음부터 센다).
"""
import threading
from datetime import date

from mock_server.stock import pages
from mock_server.web import json_response

PRACTICE_KEY = "demo-key"  # 안내 화면에 공개한 실습용 키
DAILY_LIMIT = 1000         # 키 하나의 하루 호출 수
DEFAULT_PER_PAGE = 20
MAX_PER_PAGE = 100
DISCLOSURE_FIELDS = ["id", "code", "name", "title",
                     "submitted_at", "submitter"]


def api_error(status, code, message, headers=None):
    data = {"error": {"code": code, "message": message}}
    return json_response(status, data, headers)


def read_paging(query):
    """(page, per_page) 또는 잘못된 값이면 None."""
    try:
        number = int(query.get("page", "1"))
        size = int(query.get("per_page", str(DEFAULT_PER_PAGE)))
    except ValueError:
        return None
    if number < 1 or not 1 <= size <= MAX_PER_PAGE:
        return None
    return number, size


class OpenApi:
    def __init__(self, site, daily_limit=DAILY_LIMIT, today=date.today):
        self.site = site
        self.daily_limit = daily_limit
        self.today = today
        self._calls = {}  # (날짜, 키) → 호출 수
        self._lock = threading.Lock()

    def reset(self):
        with self._lock:
            self._calls.clear()

    def handle(self, request):
        path = request.path
        if path == "/stock/openapi/":
            return pages.openapi_docs(self.site, PRACTICE_KEY,
                                      self.daily_limit)
        if path == "/stock/openapi/v1/quotes":
            items = self.site.stocks
        elif path == "/stock/openapi/v1/disclosures":
            items = [{name: d[name] for name in DISCLOSURE_FIELDS}
                     | {"url": f"/stock/disclosures/{d['id']}"}
                     for d in self.site.disclosures]
        else:
            return api_error(404, "NOT_FOUND", "없는 API 주소입니다.")
        error = self.check_key(request.query.get("api_key"))
        if error:
            return error
        return self.one_page(items, request.query)

    def check_key(self, key):
        challenge = {"WWW-Authenticate": 'ApiKey realm="stock-openapi"'}
        if not key:
            return api_error(
                401, "MISSING_KEY",
                "api_key 파라미터가 필요합니다. "
                "실습용 키는 /stock/openapi/ 에 있습니다.", challenge)
        if key != PRACTICE_KEY:
            return api_error(401, "INVALID_KEY",
                             "등록되지 않은 인증키입니다.", challenge)
        with self._lock:
            slot = (self.today(), key)
            used = self._calls.get(slot, 0)
            if used >= self.daily_limit:
                return api_error(
                    429, "DAILY_LIMIT",
                    f"오늘 호출 한도({self.daily_limit:,}회)를 다 "
                    "썼습니다. 내일 다시 이용해 주세요.")
            self._calls[slot] = used + 1
        return None

    def one_page(self, items, query):
        paging = read_paging(query)
        if paging is None:
            return api_error(
                400, "BAD_PARAMETER",
                f"page는 1 이상, per_page는 1~{MAX_PER_PAGE} "
                "정수여야 합니다.")
        number, size = paging
        start = (number - 1) * size
        return json_response(200, {
            "date": self.site.date,
            "page": number,
            "per_page": size,
            "total": len(items),
            "has_more": start + size < len(items),
            "items": items[start:start + size],
        })
