"""가상 OpenAPI: 인증키, 쪽 나눔, 오류 JSON, 하루 한도."""
from datetime import date

import pytest

from mock_server.stock.openapi import OpenApi

KEY = "demo-key"
QUOTES = "/stock/openapi/v1/quotes"


def call(session, base, path=QUOTES, **params):
    return session.get(base + path, params=params, timeout=10)


def test_missing_key_is_401_json(base, session):
    response = call(session, base)
    assert response.status_code == 401
    assert response.headers["Content-Type"].startswith("application/json")
    assert response.json()["error"]["code"] == "MISSING_KEY"
    assert "WWW-Authenticate" in response.headers


def test_wrong_key_is_401(base, session):
    response = call(session, base, api_key="demo-key-2025")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "INVALID_KEY"


def test_quotes_first_page(base, session, site):
    data = call(session, base, api_key=KEY).json()
    assert (data["date"], data["page"], data["per_page"]) == (
        "2026-12-04", 1, 20)
    assert (data["total"], data["has_more"]) == (150, True)
    assert data["items"][0] == site.stocks[0]
    assert isinstance(data["items"][0]["volume"], int)


def test_quotes_in_two_calls(base, session, site):
    first = call(session, base, api_key=KEY, per_page=100).json()
    second = call(session, base, api_key=KEY, per_page=100,
                  page=2).json()
    assert (len(first["items"]), first["has_more"]) == (100, True)
    assert (len(second["items"]), second["has_more"]) == (50, False)
    assert first["items"] + second["items"] == site.stocks


def test_quotes_last_page_and_beyond(base, session):
    last = call(session, base, api_key=KEY, page=8).json()
    assert (len(last["items"]), last["has_more"]) == (10, False)
    beyond = call(session, base, api_key=KEY, page=9).json()
    assert beyond["items"] == []


def test_disclosures_have_no_body(base, session):
    path = "/stock/openapi/v1/disclosures"
    data = call(session, base, path, api_key=KEY, per_page=100).json()
    assert data["total"] == 40
    first = data["items"][0]
    assert first["id"] == "d040"  # 최근 것부터
    assert first["url"] == "/stock/disclosures/d040"
    assert "blocks" not in first and "amount" not in first


@pytest.mark.parametrize("params", [
    {"page": "0"}, {"page": "a"}, {"per_page": "101"},
    {"per_page": "0"},
])
def test_bad_paging_is_400(base, session, params):
    response = call(session, base, api_key=KEY, **params)
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "BAD_PARAMETER"


def test_unknown_api_path_is_404_json(base, session):
    response = call(session, base, "/stock/openapi/v2/quotes",
                    api_key=KEY)
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


def test_docs_page_shows_practice_key(base, session):
    response = session.get(base + "/stock/openapi/", timeout=10)
    assert response.status_code == 200
    assert f'<code class="api-key">{KEY}</code>' in response.text


def test_daily_limit(base, session, site):
    today = [date(2026, 12, 4)]
    site.api = OpenApi(site, daily_limit=3, today=lambda: today[0])
    codes = [call(session, base, api_key=KEY).status_code
             for _ in range(4)]
    assert codes == [200, 200, 200, 429]
    over = call(session, base, api_key=KEY)
    assert over.json()["error"]["code"] == "DAILY_LIMIT"
    assert "Retry-After" not in over.headers
    today[0] = date(2026, 12, 5)  # 날짜가 바뀌면 다시 센다
    assert call(session, base, api_key=KEY).status_code == 200
