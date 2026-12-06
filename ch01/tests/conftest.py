"""테스트 공용 설정: 내 PC에 띄우는 가짜 서버, 네트워크 테스트 스위치."""
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

REDIRECTS = {"/moved": "/ok", "/twice": "/moved", "/loop": "/loop"}
STATUS_PAGES = {"/403": 403, "/404": 404, "/429": 429, "/500": 500}
PRICE_PAGE = "<p>£51.77</p><p>£12.00</p>"


def pytest_collection_modifyitems(config, items):
    switched_on = os.environ.get("RUN_NETWORK") == "1"
    for item in items:
        if "network" in item.keywords and not switched_on:
            reason = "RUN_NETWORK=1 일 때만 실행"
            item.add_marker(pytest.mark.skip(reason=reason))


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path in REDIRECTS:
            self.send_response(301)
            self.send_header("Location", REDIRECTS[self.path])
            self.end_headers()
            return
        if self.path == "/drip":
            self.send_drip()
            return
        if self.path == "/slow":
            time.sleep(2)
        content_type = "text/plain; charset=utf-8"
        if self.path == "/headers":
            body = self.headers.get("User-Agent", "")
        elif self.path == "/price":
            body = PRICE_PAGE
            content_type = "text/html"  # charset 없음
        else:
            body = "ok"
        self.send_response(STATUS_PAGES.get(self.path, 200))
        self.send_header("Content-Type", content_type)
        self.end_headers()
        self.wfile.write(body.encode("utf-8"))

    def send_drip(self):
        """0.4초마다 1바이트씩 5바이트(약 2초)를 보낸다."""
        self.send_response(200)
        self.send_header("Content-Length", "5")
        self.end_headers()
        for _ in range(5):
            self.wfile.write(b"*")
            self.wfile.flush()
            time.sleep(0.4)

    def log_message(self, *args):
        pass


@pytest.fixture
def local_server():
    """http://127.0.0.1:<포트> 주소를 돌려준다."""
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()
