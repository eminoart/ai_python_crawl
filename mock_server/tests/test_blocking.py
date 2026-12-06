"""HTTP로 차단 신호의 단계(200 → 429 + Retry-After → 403)를 확인한다."""


def get_many(session, url, count):
    return [session.get(url, timeout=10) for _ in range(count)]


def test_burst_over_http(base, session):
    responses = get_many(session, base + "/stock/quotes", 26)
    codes = [r.status_code for r in responses]
    assert codes == [200] * 20 + [429] * 5 + [403]


def test_429_carries_retry_after_header_and_body(base, session):
    responses = get_many(session, base + "/stock/", 21)
    last = responses[-1]
    assert last.status_code == 429
    assert last.headers["Retry-After"] == "10"
    assert "10초 뒤에 다시" in last.text
    assert "/stock/openapi/" in last.text


def test_403_has_no_retry_after(base, session):
    last = get_many(session, base + "/stock/", 26)[-1]
    assert last.status_code == 403
    assert "Retry-After" not in last.headers


def test_every_stock_page_counts(base, session):
    paths = ["/stock/", "/stock/quotes?page=2", "/stock/item/VS001",
             "/stock/disclosures", "/stock/disclosures/d001",
             "/stock/item/NOPE"]
    for path in paths * 3 + paths[:2]:  # 20번
        session.get(base + path, timeout=10)
    assert session.get(base + "/stock/", timeout=10).status_code == 429


def test_robots_and_openapi_are_not_counted(base, session):
    for _ in range(20):
        assert session.get(base + "/robots.txt",
                           timeout=10).status_code == 200
        assert session.get(base + "/stock/openapi/",
                           timeout=10).status_code == 200
    assert session.get(base + "/stock/", timeout=10).status_code == 200


def test_openapi_still_works_while_blocked(base, session):
    get_many(session, base + "/stock/", 26)
    params = {"api_key": "demo-key"}
    response = session.get(base + "/stock/openapi/v1/quotes",
                           params=params, timeout=10)
    assert response.status_code == 200


def test_waiting_unblocks(base, session, clock):
    get_many(session, base + "/stock/", 26)
    clock.advance(60)
    assert session.get(base + "/stock/", timeout=10).status_code == 200


def test_reset_endpoint(base, session):
    get_many(session, base + "/stock/", 26)
    assert session.get(base + "/_admin/reset",
                       timeout=10).status_code == 405
    response = session.post(base + "/_admin/reset", timeout=10)
    assert response.json()["reset"] is True
    assert session.get(base + "/stock/", timeout=10).status_code == 200
