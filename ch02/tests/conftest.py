"""테스트 공용 설정: 연습 사이트를 내 PC에서 띄우는 서버, 네트워크 스위치."""
import functools
import os
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

CH02 = Path(__file__).resolve().parents[1]
SITE = CH02.parent / "practice-site"  # Firebase 공개 폴더의 원본
OUTPUT = CH02 / "_output"


SWITCHES = {"network": "RUN_NETWORK", "deployed": "RUN_DEPLOYED"}


def pytest_collection_modifyitems(config, items):
    for marker, env_name in SWITCHES.items():
        if os.environ.get(env_name) == "1":
            continue
        skip = pytest.mark.skip(reason=f"{env_name}=1 일 때만 실행")
        for item in items:
            if marker in item.keywords:
                item.add_marker(skip)


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@pytest.fixture(scope="session")
def site_url():
    """practice-site 폴더를 http://127.0.0.1:<포트>/ 로 띄운다.

    python -m http.server와 같이 Content-Type에 charset이 없다.
    """
    handler = functools.partial(QuietHandler, directory=str(SITE))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


@pytest.fixture
def page_url(site_url):
    return site_url + "/02/"


def recorded_output(name):
    """_output/<name>의 2행부터(첫 행은 실행 명령)."""
    text = (OUTPUT / name).read_text(encoding="utf-8")
    return text.splitlines()[1:]
