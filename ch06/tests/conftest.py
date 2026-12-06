"""테스트 공용 설정: 연습 사이트를 내 PC에서 서빙, 네트워크·LLM 스위치.

원고 코드의 주소는 배포 주소 그대로다. 테스트는 code/practice-site를
127.0.0.1에 띄우고 주소·경로 상수만 바꿔 실행한다(3~5장과 같은 방식).
- RUN_NETWORK=1: 실전 상자(books.toscrape.com)까지
- RUN_LLM=1: 실제 Gemini 호출(GEMINI_API_KEY 필요, 2쪽만 부름).
  이 검증 환경처럼 프록시가 키를 헤더로 넣어 주는 곳에서는
  GEMINI_STRIP_QUERY_KEY=1을 함께 준다(_output/route_to_local.py 참고).
"""
import functools
import importlib.util
import os
import threading
import time
from contextlib import contextmanager
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

CH06 = Path(__file__).parent.parent
SITE_DIR = CH06.parent / "practice-site"
OUTPUT_DIR = CH06 / "_output"
STEPS_DIR = CH06 / "_steps"
DEPLOYED = "https://crawlingstudy-dd3c9.web.app"

os.environ.setdefault("CRAWL4AI_NO_CLOUD_NOTICE", "1")  # 안내 배너 끔

SWITCHES = {"network": "RUN_NETWORK", "llm": "RUN_LLM"}


def pytest_collection_modifyitems(config, items):
    for item in items:
        for marker, env in SWITCHES.items():
            if marker in item.keywords and os.environ.get(env) != "1":
                reason = f"{env}=1 일 때만 실행"
                item.add_marker(pytest.mark.skip(reason=reason))


def pytest_configure(config):
    if os.environ.get("GEMINI_STRIP_QUERY_KEY") == "1":
        route = load_module(OUTPUT_DIR / "route_to_local.py", "route")
        route.patch_httpx()


def load_module(path, name):
    """_steps/·_output/의 파일을 모듈로 불러온다."""
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def make_handler(delay):
    class Handler(SimpleHTTPRequestHandler):
        def do_GET(self):
            if self.path.endswith("remaining.json"):
                time.sleep(delay)  # 실제 인터넷처럼 늦게 도착
            return super().do_GET()

        def log_message(self, *args):
            pass

    return functools.partial(Handler, directory=str(SITE_DIR))


@contextmanager
def serve(delay=0.0):
    """연습 사이트를 http://127.0.0.1:<포트>로 서빙한다."""
    server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(delay))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()


@pytest.fixture(scope="session")
def site():
    with serve() as base:
        yield base


@pytest.fixture(scope="session")
def slow_site():
    """remaining.json이 0.3초 늦게 오는 서빙(배포 사이트의 지연 흉내)."""
    with serve(delay=0.3) as base:
        yield base
