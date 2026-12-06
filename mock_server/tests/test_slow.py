"""느린 서버 흉내(--slow): 종목 상세만 늦게, 기본은 꺼짐."""
import time

import pytest
import requests

from conftest import running
from mock_server.app import MockApp, parse_args
from mock_server.limiter import RateLimiter
from mock_server.stock import StockSite
from test_run import RUN, free_port, start, stop, wait_until_up


@pytest.fixture
def slept():
    return []


@pytest.fixture
def slow_base(clock, slept):
    site = StockSite(limiter=RateLimiter(clock=clock), slow=0.8,
                     sleep=slept.append)
    with running(MockApp([site])) as url:
        yield url


def test_default_is_not_slow():
    assert StockSite().slow == 0
    assert parse_args([]).slow == 0


def test_default_site_never_sleeps(clock, slept, session):
    site = StockSite(limiter=RateLimiter(clock=clock), sleep=slept.append)
    with running(MockApp([site])) as base:
        assert session.get(base + "/stock/item/VS001",
                           timeout=10).status_code == 200
    assert slept == []


def test_only_item_pages_are_slow(slow_base, slept, session):
    for path in ["/stock/", "/stock/quotes?page=1",
                 "/stock/disclosures/d001", "/stock/item/VS999",
                 "/robots.txt"]:
        session.get(slow_base + path, timeout=10)
    assert slept == []  # 상세가 아니거나 없는 종목은 바로
    response = session.get(slow_base + "/stock/item/VS001", timeout=10)
    assert response.status_code == 200
    assert slept == [0.8]


def test_blocked_answers_are_not_slow(slow_base, slept, session):
    statuses = [session.get(slow_base + "/stock/item/VS001",
                            timeout=10).status_code for _ in range(30)]
    # 요청 제한 규칙은 그대로: 20번 200, 5번 429, 그다음 403
    assert statuses == [200] * 20 + [429] * 5 + [403] * 5
    assert slept == [0.8] * 20  # 막힌 응답은 기다리게 하지 않음


@pytest.mark.parametrize("text, value", [("0.8", 0.8), ("2", 2.0),
                                         ("0", 0.0), ("10", 10.0)])
def test_parse_slow(text, value):
    assert parse_args(["--slow", text]).slow == value


@pytest.mark.parametrize("text", ["-1", "abc", "11", "nan", "inf"])
def test_bad_slow_value_stops(text, capsys):
    with pytest.raises(SystemExit) as stopped:
        parse_args(["--slow", text])
    assert stopped.value.code == 2
    assert "--slow" in capsys.readouterr().err


def test_run_with_slow_option(tmp_path):
    port = free_port()
    process = start([str(RUN), "--port", str(port), "--slow", "0.4"],
                    tmp_path)
    try:
        wait_until_up(port)
        base = f"http://127.0.0.1:{port}/stock/"
        started = time.monotonic()
        requests.get(base + "quotes?page=1", timeout=10)
        quick = time.monotonic() - started
        started = time.monotonic()
        response = requests.get(base + "item/VS001", timeout=10)
        slow = time.monotonic() - started
    finally:
        out = stop(process)
    assert response.status_code == 200
    assert slow >= 0.4 > quick
    assert "느린 서버 흉내: 종목 상세 응답을 0.4초 늦게 보냄" in out


def test_run_without_slow_prints_no_extra_line(tmp_path):
    port = free_port()
    process = start([str(RUN), "--port", str(port)], tmp_path)
    try:
        wait_until_up(port)
    finally:
        out = stop(process)
    assert "느린 서버" not in out
    # 9·10장 무대가 더해져 무대 줄이 둘 늘었다(2026-12-05). 옵션을
    # 주지 않으면 그 밖의 줄은 붙지 않는다
    assert out.splitlines()[:6] == [
        f"모의 서버를 켰습니다: http://localhost:{port}/",
        f"  8장 /stock/ 가상 시세·공시: http://localhost:{port}/stock/",
        f"  9장 /jobs/ 가상 채용 공고: http://localhost:{port}/jobs/",
        f"  10·11장 /news/ 가상 뉴스(v1 레이아웃): "
        f"http://localhost:{port}/news/",
        f"  robots.txt: http://localhost:{port}/robots.txt",
        "끄려면 이 창에서 Ctrl+C를 누르세요."]
