"""테스트 공용 설정: 연습 사이트를 내 PC에서 서빙, 네트워크·LLM 스위치.

원고 코드의 주소는 배포 주소 그대로다. 테스트는 code/practice-site를
127.0.0.1에 띄우고 주소·파일 상수만 바꿔 실행한다. 서버는 받은 요청
경로를 `requests` 리스트에 남겨 "어느 쪽을 몇 번 받았나"를 셀 수 있다.
- RUN_NETWORK=1: 실전 상자(books.toscrape.com)까지
- RUN_LLM=1: 실제 Gemini 호출(GEMINI_API_KEY 필요, 리뷰 5건 한 묶음).
  이 검증 환경처럼 프록시가 키를 헤더로 넣어 주는 곳에서는
  GEMINI_STRIP_QUERY_KEY=1을 함께 준다(6장과 같음).
"""
import functools
import importlib.util
import os
import threading
from contextlib import contextmanager
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

CH07 = Path(__file__).parent.parent
SITE_DIR = CH07.parent / "practice-site"
OUTPUT_DIR = CH07 / "_output"
STEP01 = CH07 / "_steps" / "01-page-links" / "collect_products.py"
STEP_RANGE = CH07 / "_steps" / "box-range" / "collect_products.py"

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
        route = load(OUTPUT_DIR / "route_to_local.py", "route")
        route.patch_httpx()


class RecordingHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        self.server.requests.append(self.path)
        super().do_GET()


@contextmanager
def serve(directory):
    """폴더를 서빙하고 (주소, 받은 요청 경로 리스트)를 돌려준다."""
    handler = functools.partial(RecordingHandler,
                                directory=str(directory))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    server.requests = []
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{server.server_port}", server.requests
    finally:
        server.shutdown()
        server.server_close()


@pytest.fixture(scope="session")
def site():
    """code/practice-site 전체(robots.txt 포함)를 서빙한다."""
    with serve(SITE_DIR) as served:
        yield served


def load(path, name):
    """파일 경로로 모듈을 새로 읽는다(단계 파일·같은 이름 파일용)."""
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def point_products(monkeypatch, module, base, folder):
    """collect_products(또는 같은 틀)의 주소·파일 상수를 바꾼다."""
    monkeypatch.setattr(module, "START_URL",
                        base + "/shop/list/1.html")
    if hasattr(module, "ROBOTS_URL"):
        monkeypatch.setattr(module, "ROBOTS_URL", base + "/robots.txt")
    monkeypatch.setattr(module, "PAUSE", 0)
    monkeypatch.setattr(module, "HERE", folder)
    monkeypatch.setattr(module, "CSV_PATH", folder / "products.csv")
    if hasattr(module, "RAW_DIR"):
        monkeypatch.setattr(module, "RAW_DIR", folder / "raw")
        monkeypatch.setattr(module, "PROGRESS_FILE",
                            folder / "progress.json")
