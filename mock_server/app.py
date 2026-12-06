"""모의 서버의 뼈대: 주소를 보고 알맞은 무대(/stock/ 등)에 넘긴다.

무대는 prefix(예: "/stock/"), title, handle(request), reset()을 가진
객체다. 8장 /stock/, 9장 /jobs/, 10·11장 /news/가 한 서버에 있다.
"""
import argparse
import errno
import os
import socket
import sys
import threading
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qsl, unquote, urlsplit

from mock_server.jobs import JobsSite
from mock_server.jobs.sessions import DEFAULT_TTL
from mock_server.news import LAYOUTS, NewsSite
from mock_server.stock import StockSite
from mock_server.web import (Request, html_response, json_response,
                             not_found, page, redirect, text_response)

HOST = "127.0.0.1"  # 내 PC 안에서만 열린다
HOST6 = "::1"       # 같은 PC의 IPv6 주소
DEFAULT_PORT = 8800
MAX_BODY = 10_000   # POST 본문 최대 바이트(이 서버는 본문을 쓰지 않음)
MAX_SLOW = 10       # --slow 최대 초(예제의 TIMEOUT 10초를 넘지 않게)
MIN_SESSION = 5     # --session-ttl 범위(초)
MAX_SESSION = 86_400
ROBOTS = Path(__file__).parent / "robots.txt"
SITE_NAME = "모의 서버"
LOG_LOCK = threading.Lock()  # 동시에 온 요청의 로그 줄이 섞이지 않게


class MockApp:
    def __init__(self, sites):
        self.sites = sites

    def reset(self):
        for site in self.sites:
            site.reset()

    def handle(self, request):
        path = request.path
        if path == "/robots.txt":
            return text_response(200, ROBOTS.read_text(encoding="utf-8"))
        if path == "/":
            return self.home()
        if path == "/_admin/reset":
            return self.reset_page(request)
        for site in self.sites:
            if path.startswith(site.prefix):
                return site.handle(request)
            if path == site.prefix.rstrip("/"):
                return redirect(site.prefix)
        return not_found()

    def home(self):
        items = "".join(
            f'<li><a href="{site.prefix}">{site.prefix}</a> '
            f"{site.title}</li>" for site in self.sites)
        body = (f"<h1>{SITE_NAME}</h1><p>책 실습용 무대 목록</p>"
                f'<ul class="sites">{items}</ul>')
        return html_response(200, page("첫 화면", body, SITE_NAME))

    def reset_page(self, request):
        if request.method != "POST":
            body = "<p>POST로만 부를 수 있습니다.</p>"
            return html_response(405, page("405", body, SITE_NAME),
                                 {"Allow": "POST"})
        self.reset()
        return json_response(200, {"reset": True,
                                   "message": "요청 기록을 지웠습니다."})


def build_app(slow=0.0, layout="v1", session_ttl=DEFAULT_TTL):
    return MockApp([StockSite(slow=slow),
                    JobsSite(ttl=session_ttl),
                    NewsSite(layout=layout)])


def make_handler(app, quiet=False):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"  # 연결을 이어 쓸 수 있게
        disable_nagle_algorithm = True  # 작은 응답이 늦게 가지 않게
        server_version = "mock-server/1.0"

        def version_string(self):  # Server 헤더에 파이썬 판은 뺀다
            return self.server_version

        def do_GET(self):
            self.body = b""
            self.answer()

        def do_POST(self):
            length = self.headers.get("Content-Length", "0")
            if not length.isdecimal() or int(length) > MAX_BODY:
                self.send_error(400)
                return
            self.body = self.rfile.read(int(length))  # 9장 로그인 폼
            self.answer()

        def answer(self):
            parts = urlsplit(self.path)
            query = dict(parse_qsl(parts.query))
            client = self.client_address[0]
            if client == HOST6:
                client = HOST  # 같은 PC는 IPv4·IPv6 상관없이 한 곳으로
            headers = {name.lower(): value
                       for name, value in self.headers.items()}
            request = Request(self.command, unquote(parts.path),
                              query, client, headers, self.body)
            response = app.handle(request)
            self.send_response(response.status)
            self.send_header("Content-Type", response.content_type)
            self.send_header("Content-Length", str(len(response.body)))
            for name, value in response.headers.items():
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(response.body)

        def log_request(self, code="-", size="-"):
            if not quiet:
                now = datetime.now().strftime("%H:%M:%S")
                with LOG_LOCK:
                    print(f"{now}  {code}  {self.command} {self.path}")

        def log_message(self, format, *args):
            if not quiet:
                with LOG_LOCK:
                    print("서버 메시지:", format % args)

    return Handler


class MockHTTPServer(ThreadingHTTPServer):
    # Windows에서는 이 옵션이 같은 포트를 두 번 여는 것을 허락해
    # 포트 충돌을 알아차리지 못하므로 끈다
    allow_reuse_address = os.name != "nt"


class MockHTTPServer6(MockHTTPServer):
    address_family = socket.AF_INET6


def create_server(app, port, quiet=False):
    return MockHTTPServer((HOST, port), make_handler(app, quiet))


def create_servers(app, port):
    """127.0.0.1과 ::1에 같은 포트로 연다.

    localhost를 ::1로 먼저 찾는 PC에서도 바로 연결되게 한다.
    IPv6를 쓸 수 없는 PC면 127.0.0.1에만 연다.
    """
    first = create_server(app, port)
    servers = [first]
    address = (HOST6, first.server_port)
    try:
        servers.append(MockHTTPServer6(address, make_handler(app)))
    except OSError as error:
        if error.errno == errno.EADDRINUSE:
            first.server_close()
            raise
    return servers


def seconds(text):
    """--slow 값: 0 이상 MAX_SLOW 이하의 초."""
    try:
        value = float(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"초가 아닙니다: {text!r}")
    if not 0 <= value <= MAX_SLOW:
        raise argparse.ArgumentTypeError(f"0~{MAX_SLOW}초로 주세요")
    return value


def login_seconds(text):
    """--session-ttl 값: MIN_SESSION~MAX_SESSION 정수 초."""
    if not text.isdecimal():
        raise argparse.ArgumentTypeError(f"초(정수)가 아닙니다: {text!r}")
    value = int(text)
    if not MIN_SESSION <= value <= MAX_SESSION:
        raise argparse.ArgumentTypeError(
            f"{MIN_SESSION}~{MAX_SESSION:,}초로 주세요")
    return value


def parse_args(argv):
    parser = argparse.ArgumentParser(description="책 실습용 모의 서버")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT,
                        help=f"포트 번호(기본 {DEFAULT_PORT})")
    parser.add_argument("--slow", type=seconds, default=0.0,
                        help="종목 상세 응답을 이 초만큼 늦게 보냄"
                             "(느린 서버 흉내, 기본 0)")
    parser.add_argument("--layout", choices=sorted(LAYOUTS),
                        default="v1",
                        help="/news/ 화면 레이아웃(기본 v1, 개편 뒤 v2)")
    parser.add_argument("--session-ttl", type=login_seconds,
                        default=DEFAULT_TTL,
                        help="/jobs/ 로그인 유지 시간(초, 기본 "
                             f"{DEFAULT_TTL} = 30분)")
    return parser.parse_args(argv)


def print_port_help(port, error):
    print(f"{port}번 포트로 모의 서버를 켜지 못했습니다.", file=sys.stderr)
    print(f"이유: {error}", file=sys.stderr)
    print("- 다른 창에서 모의 서버가 이미 켜져 있다면 그 창을 쓰세요.",
          file=sys.stderr)
    print("- 다른 포트로 켜려면: "
          f"python mock_server/run.py --port {port + 1}", file=sys.stderr)
    print(f"  (그때는 코드의 주소도 http://localhost:{port + 1}/ 로 "
          "바꿉니다)", file=sys.stderr)


def main(argv=None):
    sys.stdout.reconfigure(line_buffering=True)  # 로그를 바로 보이게
    args = parse_args(argv)
    app = build_app(slow=args.slow, layout=args.layout,
                    session_ttl=args.session_ttl)
    try:
        server, *others = create_servers(app, args.port)
    except OSError as error:
        print_port_help(args.port, error)
        return 1
    for other in others:
        threading.Thread(target=other.serve_forever, daemon=True).start()
    base = f"http://localhost:{args.port}"
    print(f"모의 서버를 켰습니다: {base}/")
    for site in app.sites:
        print(f"  {site.title}: {base}{site.prefix}")
    print(f"  robots.txt: {base}/robots.txt")
    if args.slow:
        print(f"  느린 서버 흉내: 종목 상세 응답을 {args.slow:g}초 늦게 보냄")
    if args.session_ttl != DEFAULT_TTL:
        print(f"  로그인 유지 시간(/jobs/): {args.session_ttl}초")
    print("끄려면 이 창에서 Ctrl+C를 누르세요.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("모의 서버를 껐습니다.")
    finally:
        for other in others:
            other.shutdown()
            other.server_close()
        server.server_close()
    return 0
