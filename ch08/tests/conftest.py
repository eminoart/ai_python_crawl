"""테스트 공용: 모의 서버(code/mock_server)를 테스트 안에서 띄운다.

모의 서버의 시계를 가짜 시계(FakeClock)로 바꿔 끼우고, 예제의
time.sleep도 그 시계를 앞으로 돌리게 바꾼다. 그래서 '1초 간격',
'Retry-After 10초'를 실제로 기다리지 않고 서버 규칙 그대로 확인한다.
원고 코드의 주소(localhost:8800)·저장 경로는 테스트에서만 바꾼다.
- RUN_NETWORK=1: 실전 상자(OpenDART에 틀린 키로 한 번)
- RUN_LLM=1: 실제 Gemini 호출(GEMINI_API_KEY 필요, 공시 2건만).
  이 검증 환경처럼 프록시가 키를 헤더로 넣어 주는 곳에서는
  GEMINI_STRIP_QUERY_KEY=1을 함께 준다(_output/llm/route_gemini.py).
- KOREAN_FONT_FILE=<글꼴 파일>: 리눅스에서 차트 한글이 네모로 나오지
  않게(없어도 테스트는 통과, 글꼴 경고만 나옴)
"""
import importlib.util
import os
import threading
import time
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
import requests

from mock_server.app import MockApp, create_server
from mock_server.limiter import RateLimiter
from mock_server.stock import StockSite

CH08 = Path(__file__).parent.parent
STEP1 = CH08 / "_steps" / "01-no-delay" / "first_try.py"
STEP2 = CH08 / "first_try.py"  # 2단계 = 완성된 first_try.py
STEP3 = CH08 / "_steps" / "03-pause" / "first_try.py"  # 고를 수 있는 단계
USER_AGENT = "my-crawler/1.0 (+https://example.com/contact)"
REAL_SLEEP = time.sleep


os.environ.setdefault("CRAWL4AI_NO_CLOUD_NOTICE", "1")  # 안내 배너 끔
os.environ.setdefault("MPLBACKEND", "Agg")  # 창 없이 그림 저장

SWITCHES = {"network": "RUN_NETWORK", "llm": "RUN_LLM"}


def pytest_collection_modifyitems(config, items):
    for item in items:
        for marker, env in SWITCHES.items():
            if marker in item.keywords and os.environ.get(env) != "1":
                reason = f"{env}=1 일 때만 실행"
                item.add_marker(pytest.mark.skip(reason=reason))


def pytest_configure(config):
    # 이 검증 환경(프록시가 Gemini 키를 헤더로 넣음)에서만: 6장과 같다
    if os.environ.get("GEMINI_STRIP_QUERY_KEY") == "1":
        route = load(CH08 / "_output" / "llm" / "route_gemini.py",
                     "route_gemini")
        route.patch_httpx()
    if os.environ.get("KOREAN_FONT_FILE"):  # 리눅스에서 차트 한글(7장과 같음)
        route = load(CH08 / "_output" / "llm" / "route_gemini.py",
                     "route_gemini")
        route.patch_fonts()


def load(path, name):
    """같은 이름(first_try.py)의 단계 파일을 따로 불러온다."""
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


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
def base(clock):
    """가짜 시계를 단 모의 서버 주소(끝에 / 없음)."""
    site = StockSite(limiter=RateLimiter(clock=clock))
    with running(MockApp([site])) as url:
        yield url


@pytest.fixture
def session():
    with requests.Session() as s:
        s.headers["User-Agent"] = USER_AGENT
        yield s


@pytest.fixture
def sleeps(clock, monkeypatch):
    """time.sleep을 '가짜 시계를 앞으로 돌리기'로 바꾸고 기록한다."""
    record = []

    def fake_sleep(seconds):
        record.append(seconds)
        clock.advance(seconds)

    monkeypatch.setattr(time, "sleep", fake_sleep)
    return record


@pytest.fixture
def frozen_sleeps(monkeypatch):
    """기다려도 시간이 가지 않는 sleep(서버가 계속 429를 주게)."""
    record = []
    monkeypatch.setattr(time, "sleep", record.append)
    return record


@pytest.fixture
def quotes(base, tmp_path, monkeypatch):
    """주소·저장 경로를 테스트용으로 바꾼 완성본 collect_quotes."""
    import collect_quotes

    monkeypatch.setattr(collect_quotes, "BASE_URL", base + "/stock/")
    monkeypatch.setattr(collect_quotes, "RAW_DIR", tmp_path / "raw")
    monkeypatch.setattr(collect_quotes, "CSV_PATH",
                        tmp_path / "quotes.csv")
    return collect_quotes


def step(path, name, base, tmp_path, monkeypatch):
    module = load(path, name)
    monkeypatch.setattr(module, "BASE_URL", base + "/stock/")
    monkeypatch.setattr(module, "CSV_PATH", tmp_path / "quotes_all.csv")
    return module


@pytest.fixture
def step1(base, tmp_path, monkeypatch):
    return step(STEP1, "step1_collect", base, tmp_path, monkeypatch)


@pytest.fixture
def step2(base, tmp_path, monkeypatch):
    return step(STEP2, "step2_collect", base, tmp_path, monkeypatch)


@pytest.fixture
def step3(base, tmp_path, monkeypatch):
    return step(STEP3, "step3_collect", base, tmp_path, monkeypatch)


def burst(session, base, count):
    """간격 없이 count번 보내 서버의 요청 기록을 채운다."""
    url = base + "/stock/"
    return [session.get(url, timeout=10).status_code
            for _ in range(count)]


@contextmanager
def stub_server(replies):
    """정해 둔 (상태 코드, 헤더) 차례대로 답하는 작은 서버.

    모의 서버가 보내지 않는 응답(503, 날짜형 Retry-After)을 만든다.
    """
    replies = list(replies)
    seen = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            seen.append(self.path)
            status, headers = replies.pop(0) if replies else (200, {})
            body = b"<html><body>ok</body></html>"
            self.send_response(status)
            for name, value in headers.items():
                self.send_header(name, value)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever,
                              kwargs={"poll_interval": 0.05}, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}", seen
    finally:
        server.shutdown()
        server.server_close()
