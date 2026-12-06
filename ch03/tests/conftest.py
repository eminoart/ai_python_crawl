"""테스트 공용 설정: 연습 사이트를 내 PC에서 서빙, 네트워크 테스트 스위치.

원고 코드의 주소는 배포 주소 그대로다. 테스트는 code/practice-site를
127.0.0.1에 띄우고 주소 상수만 바꿔 실행한다(robots.txt도 로컬 서빙본).
"""
import functools
import io
import os
import threading
from contextlib import contextmanager, redirect_stdout
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

import collect_all

CH03 = Path(__file__).parent.parent
SITE_DIR = CH03.parent / "practice-site"


def pytest_collection_modifyitems(config, items):
    switched_on = os.environ.get("RUN_NETWORK") == "1"
    for item in items:
        if "network" in item.keywords and not switched_on:
            reason = "RUN_NETWORK=1 일 때만 실행"
            item.add_marker(pytest.mark.skip(reason=reason))


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@contextmanager
def serve(directory):
    """폴더를 http://127.0.0.1:<포트>로 서빙한다."""
    handler = functools.partial(QuietHandler, directory=str(directory))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()


@pytest.fixture(scope="session")
def site():
    """code/practice-site 전체(robots.txt 포함)를 서빙한 주소."""
    with serve(SITE_DIR) as base:
        yield base


def point_to(monkeypatch, base, raw_dir, start_path="/03/"):
    """collect_all의 주소·폴더 상수를 테스트용으로 바꾼다."""
    monkeypatch.setattr(collect_all, "START_URL", base + start_path)
    monkeypatch.setattr(collect_all, "ROBOTS_URL", base + "/robots.txt")
    monkeypatch.setattr(collect_all, "RAW_DIR", raw_dir)
    monkeypatch.setattr(collect_all, "PAUSE", 0)


@pytest.fixture(scope="session")
def collected(site, tmp_path_factory):
    """연습 사이트 /03/을 한 번 수집해 (raw 폴더, 출력)을 돌려준다."""
    raw_dir = tmp_path_factory.mktemp("ch03") / "raw"
    with pytest.MonkeyPatch.context() as monkeypatch:
        point_to(monkeypatch, site, raw_dir)
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            collect_all.main()
    return raw_dir, buffer.getvalue()
