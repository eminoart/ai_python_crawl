"""테스트 공용: 시계를 바꿔 끼운 모의 서버를 빈 포트에 띄운다.

FakeClock은 advance()를 불러야만 시간이 간다. 그래서 '5초 기다림'
같은 규칙을 실제로 기다리지 않고 확인한다.
"""
import threading
from contextlib import contextmanager

import pytest
import requests

from mock_server.app import MockApp, create_server
from mock_server.limiter import RateLimiter
from mock_server.stock import StockSite

USER_AGENT = "my-crawler/1.0 (+https://example.com/contact)"


class FakeClock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


@contextmanager
def running(app):
    server = create_server(app, 0, quiet=True)  # 0: 빈 포트 아무거나
    thread = threading.Thread(target=server.serve_forever,
                              kwargs={"poll_interval": 0.05}, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()


@pytest.fixture
def clock():
    return FakeClock()


@pytest.fixture
def site(clock):
    return StockSite(limiter=RateLimiter(clock=clock))


@pytest.fixture
def base(site):
    with running(MockApp([site])) as url:
        yield url


@pytest.fixture
def session():
    with requests.Session() as s:
        s.headers["User-Agent"] = USER_AGENT
        yield s
