"""테스트 공용 설정: 연습 사이트를 내 PC에서 서빙, 창 띄우기, 네트워크 스위치.

원고 코드의 주소는 배포 주소 그대로다. 테스트는 code/practice-site를
127.0.0.1에 띄우고 주소 상수만 바꿔 실행한다.
화면(DISPLAY)이 없으면 launch()를 창 없이(headless) 돌린다. 창을 띄운
채로 확인하려면 `xvfb-run -a python -m pytest -q`.
"""
import functools
import os
import threading
from contextlib import contextmanager
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from playwright.sync_api import BrowserType

CH05 = Path(__file__).parent.parent
SITE_DIR = CH05.parent / "practice-site"
PAGE_DIR = SITE_DIR / "06"


def pytest_collection_modifyitems(config, items):
    switched_on = os.environ.get("RUN_NETWORK") == "1"
    for item in items:
        if "network" in item.keywords and not switched_on:
            reason = "RUN_NETWORK=1 일 때만 실행"
            item.add_marker(pytest.mark.skip(reason=reason))


if not os.environ.get("DISPLAY"):
    _launch = BrowserType.launch

    def _launch_headless(self, *args, **kwargs):
        kwargs["headless"] = True  # 화면이 없는 환경
        return _launch(self, *args, **kwargs)

    BrowserType.launch = _launch_headless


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


@pytest.fixture(scope="session")
def auth_file(site, tmp_path_factory):
    """save_login.py로 로컬 /06/에 로그인해 만든 auth.json 경로."""
    import save_login

    path = tmp_path_factory.mktemp("auth") / "auth.json"
    with pytest.MonkeyPatch.context() as monkeypatch:
        monkeypatch.setattr(save_login, "LOGIN_URL",
                            site + "/06/login.html")
        monkeypatch.setattr(save_login, "LIST_URL", site + "/06/")
        monkeypatch.setattr(save_login, "AUTH_FILE", path)
        save_login.main()
    return path
