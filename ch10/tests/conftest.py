"""테스트 공용: 모의 서버 /news/(v1·v2)를 테스트 안에서 빈 포트에 띄운다.

예제의 time.sleep(요청 간격 1초)은 기다리지 않게 바꾸고 횟수만 센다.
서버 주소는 원고 코드와 같은 --base-url 인자로, 저장 경로는 테스트에서만
바꾼다.
- RUN_NETWORK=1: 실전 상자(고용노동부 RSS)에 실제로 한 번 요청
- RUN_LLM=1: 실제 Gemini 호출(GEMINI_API_KEY 필요). 이 검증 환경처럼
  프록시가 키를 헤더로 넣어 주는 곳에서는 GEMINI_STRIP_QUERY_KEY=1
  (_output/llm/route_gemini.py)
- KOREAN_FONT_FILE=<글꼴 파일>: 리눅스에서 차트 한글(7·8장과 같음)
"""
import importlib.util
import os
import sys
import threading
import time
from contextlib import contextmanager
from pathlib import Path

import pytest

from mock_server.app import MockApp, create_server
from mock_server.news import NewsSite

CH10 = Path(__file__).parent.parent
STEP_V1 = CH10 / "_steps" / "01-v1" / "collect_news.py"
STEP_SELECTORS = CH10 / "_steps" / "05-selectors-only" / "collect_news.py"
ROUTE = CH10 / "_output" / "llm" / "route_gemini.py"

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
    if os.environ.get("GEMINI_STRIP_QUERY_KEY") == "1":
        load(ROUTE, "route_gemini").patch_httpx()
    if os.environ.get("KOREAN_FONT_FILE"):
        load(ROUTE, "route_gemini").patch_fonts()


def load(path, name):
    """같은 이름(collect_news.py)의 단계 파일을 따로 불러온다."""
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@contextmanager
def running(layout):
    app = MockApp([NewsSite(layout=layout)])
    server = create_server(app, 0, quiet=True)  # 0: 빈 포트 아무거나
    thread = threading.Thread(target=server.serve_forever,
                              kwargs={"poll_interval": 0.05}, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"  # --base-url 값
    finally:
        server.shutdown()
        server.server_close()


@pytest.fixture
def v1():
    with running("v1") as url:
        yield url


@pytest.fixture
def v2():
    with running("v2") as url:
        yield url


@pytest.fixture
def sleeps(monkeypatch):
    """time.sleep을 기다리지 않는 기록으로 바꾼다."""
    record = []
    monkeypatch.setattr(time, "sleep", record.append)
    return record


def point(module, folder, monkeypatch):
    """collect_news(또는 단계 파일)의 저장 경로를 바꾼다."""
    for name in ["RAW_DIR", "NEWS_PATH", "COMMENTS_PATH", "LOG_PATH"]:
        path = getattr(module, name)
        monkeypatch.setattr(module, name, folder / path.name)
    return module


def point_check(check, folder, monkeypatch):
    for name in ["NEWS_PATH", "COMMENTS_PATH", "BASELINE_PATH",
                 "HISTORY_PATH"]:
        path = getattr(check, name)
        monkeypatch.setattr(check, name, folder / path.name)
    monkeypatch.setattr(check, "SAMPLE_PATH", folder / "raw" / "list-1.html")
    return check


@pytest.fixture
def folder(tmp_path):
    return tmp_path


@pytest.fixture
def collectors(folder, monkeypatch, sleeps):
    """(이름 → 모듈). 같은 폴더에 쓰도록 바꾼 세 판의 collect_news."""
    import collect_news
    return {"v1": load(STEP_V1, "step_v1"),
            "selectors": load(STEP_SELECTORS, "step_selectors"),
            "final": collect_news}


@pytest.fixture
def run(collectors, folder, monkeypatch):
    """run('v1', 서버 주소): 그 판의 collect_news.main()을 돌린다."""
    def go(name, base):
        with monkeypatch.context() as patch:
            module = point(collectors[name], folder, patch)
            patch.setattr(sys, "argv",
                          ["collect_news.py", "--base-url", base])
            module.main()
    return go


@pytest.fixture
def check(folder, monkeypatch):
    import check as module
    return point_check(module, folder, monkeypatch)
