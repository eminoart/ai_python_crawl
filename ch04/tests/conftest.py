"""테스트 공용 설정: 연습 사이트를 내 PC에서 서빙, 네트워크 테스트 스위치.

원고 코드의 주소는 배포 주소 그대로다. 테스트는 code/practice-site를
127.0.0.1에 띄우고 주소·경로 상수만 바꿔 실행한다(3장 conftest와 같은 방식).
"""
import functools
import importlib.util
import io
import os
import threading
from contextlib import contextmanager, redirect_stdout
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

CH04 = Path(__file__).parent.parent
SITE_DIR = CH04.parent / "practice-site"
DATA_DIR = Path(__file__).parent / "data"
OUTPUT_DIR = CH04 / "_output"
FIRST_FILL = CH04 / "_steps" / "02-first-fill" / "fill_remaining.py"
QUESTIONS_ONLY = CH04 / "_steps" / "04-questions-only" / "qna_collect.py"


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
    """code/practice-site 전체를 서빙한 주소."""
    with serve(SITE_DIR) as base:
        yield base


def load(path, name):
    """_steps/의 단계 파일을 모듈로 읽는다(이름이 완성본과 겹치므로)."""
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_main(module):
    """module.main()을 실행하고 표준 출력을 줄 목록으로 돌려준다."""
    buffer = io.StringIO()
    with redirect_stdout(buffer):
        module.main()
    return buffer.getvalue().splitlines()


def output_lines(name):
    """_output/<name>의 출력 줄(첫 줄 `$ 명령`은 뺌)."""
    text = (OUTPUT_DIR / name).read_text(encoding="utf-8")
    lines = text.splitlines()
    assert lines[0].startswith("$ ")
    return lines[1:]
