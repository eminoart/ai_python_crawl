"""테스트 공용: 연습 사이트를 내 PC에서 서빙한다(7장 테스트와 같은 방식).

원고 코드의 주소는 배포 주소 그대로다. 테스트는 code/practice-site를
(또는 그 사본을 고친 '깨진 날' 사이트를) 127.0.0.1에 띄우고 주소·파일
상수만 바꿔 실행한다. 서버는 받은 요청 경로를 리스트에 남긴다.
- RUN_NETWORK=1: 배포된 /shop/에 실제로 요청(배포 뒤에만 통과)
"""
import functools
import os
import shutil
import threading
from contextlib import contextmanager
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

APPENDIX = Path(__file__).parent.parent
SITE_DIR = APPENDIX.parent / "practice-site"
CH07 = APPENDIX.parent / "ch07"

SWITCHES = {"network": "RUN_NETWORK"}


def pytest_collection_modifyitems(config, items):
    for item in items:
        for marker, env in SWITCHES.items():
            if marker in item.keywords and os.environ.get(env) != "1":
                reason = f"{env}=1 일 때만 실행"
                item.add_marker(pytest.mark.skip(reason=reason))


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


def copy_site(folder):
    """연습 사이트의 /shop/과 robots.txt만 사본으로 만든다(고쳐 쓰기용)."""
    shutil.copytree(SITE_DIR / "shop", folder / "shop")
    shutil.copy(SITE_DIR / "robots.txt", folder / "robots.txt")
    return folder


def break_names(site_folder, page):
    """그 쪽 카드의 상품명 클래스를 바꾼다('가끔 깨지는 날' 흉내)."""
    path = site_folder / "shop" / "list" / f"{page}.html"
    html = path.read_text(encoding="utf-8")
    path.write_text(html.replace('class="name"', 'class="title"'),
                    encoding="utf-8")
