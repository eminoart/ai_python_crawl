"""테스트 공용 설정: 네트워크·브라우저 테스트는 환경 변수로만 켠다."""
import os

import pytest


def pytest_collection_modifyitems(config, items):
    switches = {"network": "RUN_NETWORK", "browser": "RUN_BROWSER"}
    for item in items:
        for marker, env_name in switches.items():
            switched_on = os.environ.get(env_name) == "1"
            if marker in item.keywords and not switched_on:
                reason = f"{env_name}=1 일 때만 실행"
                item.add_marker(pytest.mark.skip(reason=reason))


@pytest.fixture
def local_site():
    """내 PC(127.0.0.1)에 연습용 페이지 하나를 띄운다."""
    import threading
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    body = "<title>로컬 연습</title><p>안녕하세요</p>".encode("utf-8")

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}/01/"
    server.shutdown()
