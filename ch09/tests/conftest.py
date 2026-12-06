"""테스트 공용: 모의 서버 /jobs/를 테스트 안에서 띄운다(8장과 같은 방식).

모의 서버의 시계를 가짜 시계(FakeClock)로 바꿔 끼우고, 예제의
time.sleep도 그 시계를 앞으로 돌리게 바꾼다. 그래서 '로그인 30초 뒤
만료'를 실제로 기다리지 않고 서버 규칙 그대로 확인한다.
원고 코드의 주소(localhost:8800)·저장 경로는 테스트에서만 바꾼다.
실습 계정은 모의 서버 코드(pages.DEMO_USER 등)에서 읽는다.
- RUN_NETWORK=1: 실전 상자(공공데이터포털에 틀린 키로 한 번)
- RUN_LLM=1: 실제 Gemini 호출(GEMINI_API_KEY 필요, 공고 2건만).
  이 검증 환경처럼 프록시가 키를 헤더로 넣어 주는 곳에서는
  GEMINI_STRIP_QUERY_KEY=1을 함께 준다(_output/llm/route_gemini.py).
- KOREAN_FONT_FILE=<글꼴 파일>: 리눅스에서 차트 한글이 네모로 나오지
  않게(없어도 테스트는 통과, 글꼴 경고만 나옴)
"""
import importlib.util
import json
import os
import threading
import time
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pandas as pd
import pytest
import requests

from mock_server.app import MockApp, create_server
from mock_server.jobs import COOKIE_NAME, JobsSite, pages
from mock_server.jobs.data import POSTINGS
from mock_server.jobs.sessions import DEFAULT_TTL, SessionStore
from mock_server.limiter import RateLimiter, Rules

CH09 = Path(__file__).parent.parent
STEP2 = CH09 / "_steps" / "02-no-check" / "collect_jobs.py"
USER_AGENT = "my-crawler/1.0 (+https://example.com/contact)"
LOGIN = {"user-id": pages.DEMO_USER, "password": pages.DEMO_PASSWORD}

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
    route_file = CH09 / "_output" / "llm" / "route_gemini.py"
    if os.environ.get("GEMINI_STRIP_QUERY_KEY") == "1":
        load(route_file, "route_gemini").patch_httpx()
    if os.environ.get("KOREAN_FONT_FILE"):  # 리눅스에서 차트 한글
        load(route_file, "route_gemini").patch_fonts()


def load(path, name):
    """같은 이름(collect_jobs.py)의 단계 파일을 따로 불러온다."""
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


class TickingJobs(JobsSite):
    """상세 요청이 올 때마다 가짜 시계를 tick초 앞으로 돌리는 /jobs/.

    Crawl4AI(asyncio.sleep)는 time.sleep을 바꿔 끼워도 시계가 가지
    않으므로, 서버 쪽에서 '상세 하나에 1초'를 흉내 낸다.
    """

    def __init__(self, clock, tick=0.0, **options):
        super().__init__(**options)
        self.clock = clock
        self.tick = tick

    def handle(self, request):
        if request.path.startswith("/jobs/posting/"):
            self.clock.advance(self.tick)
        return super().handle(request)


@pytest.fixture
def clock():
    return FakeClock()


@pytest.fixture
def ttl():
    return DEFAULT_TTL  # 테스트마다 @pytest.mark.parametrize로 바꿈


@pytest.fixture
def site(clock, ttl):
    return TickingJobs(clock, sessions=SessionStore(ttl=ttl, clock=clock),
                       limiter=RateLimiter(clock=clock))


@pytest.fixture
def base(site):
    """가짜 시계를 단 모의 서버 주소(끝에 / 없음)."""
    with running(MockApp([site])) as url:
        yield url


@pytest.fixture
def roomy_base(clock, ttl):
    """요청 제한을 넉넉히 둔 서버(Crawl4AI 테스트: 시계가 가지 않아서).

    상세 요청 하나에 시계가 1초 간다. 로그인 유지 시간은 ttl.
    """
    site = TickingJobs(clock, tick=1.0,
                       sessions=SessionStore(ttl=ttl, clock=clock),
                       limiter=RateLimiter(rules=Rules(limit=10_000),
                                           clock=clock))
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


def log_in(base, auth_file):
    """실습 계정으로 로그인해 Playwright storage_state 모양으로 저장."""
    with requests.Session() as s:
        s.post(base + "/jobs/login", data=LOGIN, timeout=10)
        token = s.cookies[COOKIE_NAME]
    state = {"cookies": [{
        "name": COOKIE_NAME, "value": token, "domain": "127.0.0.1",
        "path": "/jobs/", "expires": -1, "httpOnly": True,
        "secure": False, "sameSite": "Lax"}], "origins": []}
    auth_file.write_text(json.dumps(state), encoding="utf-8")
    return token


def save_raw(base, session, raw_dir):
    """로그인한 세션으로 상세 30건을 raw/에 둔다(ai_jobs.py가 하는 일)."""
    raw_dir.mkdir(exist_ok=True)
    for job in POSTINGS:
        response = session.get(f"{base}/jobs/posting/{job['id']}",
                               timeout=10)
        path = raw_dir / f"posting-{job['id']}.html"
        path.write_text(response.text, encoding="utf-8")


PERIODS = {"annual": "연", "monthly": "월", "none": "없음"}


def truth_rows():
    """모의 서버의 정답으로 만든 'AI가 다 맞혔을 때'의 jobs.csv 행."""
    rows = []
    for job in sorted(POSTINGS, key=lambda job: job["id"]):
        kind, low, high = job["truth"]["salary"]
        career_low, career_high = job["truth"]["career"]
        rows.append({
            "공고번호": job["id"],
            "필수_기술": job["skills"], "우대_기술": job["preferred"],
            "경력_최소": career_low, "경력_최대": career_high,
            "연봉_원문": job["salary"], "연봉_기간": PERIODS[kind],
            "연봉_최소": low, "연봉_최대": high})
    return rows


def write_jobs_csv(path, rows):
    table = pd.DataFrame(rows)
    for name in ["필수_기술", "우대_기술"]:
        table[name] = table[name].map(", ".join)
    table["오류"] = None
    table.to_csv(path, index=False, encoding="utf-8-sig")


@contextmanager
def stub_server(status, body, content_type="application/xml"):
    """정해 둔 응답 하나만 주는 작은 서버(공공데이터포털 대신)."""
    seen = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            seen.append(self.path)
            data = body.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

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
