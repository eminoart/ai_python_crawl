"""독자 명령으로 켜기·끄기, 포트 충돌 안내, robots.txt."""
import http.client
import os
import re
import signal
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

import pytest
import requests

SERVER_DIR = Path(__file__).parent.parent
RUN = SERVER_DIR / "run.py"
UA = "my-crawler/1.0 (+https://example.com/contact)"


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def ipv6_works():
    try:
        with socket.socket(socket.AF_INET6) as s:
            s.bind(("::1", 0))
        return True
    except OSError:
        return False


NO_IPV6 = pytest.mark.skipif(not ipv6_works(), reason="IPv6 없음")


def start(args, cwd):
    return subprocess.Popen(
        [sys.executable, *args], cwd=cwd, text=True, encoding="utf-8",
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT)


def wait_until_up(port):
    for _ in range(50):
        try:
            return requests.get(f"http://127.0.0.1:{port}/stock/",
                                timeout=1)
        except requests.ConnectionError:
            time.sleep(0.1)
    raise AssertionError("서버가 켜지지 않음")


def stop(process):
    if os.name == "nt":
        process.terminate()
    else:
        process.send_signal(signal.SIGINT)  # Ctrl+C와 같다
    out, _ = process.communicate(timeout=10)
    return out


@pytest.mark.parametrize("how", ["run.py", "-m"])
def test_start_and_stop(tmp_path, how):
    port = free_port()
    if how == "run.py":  # 다른 폴더에서 켜도 된다
        process = start([str(RUN), "--port", str(port)], tmp_path)
    else:
        args = ["-m", "mock_server", "--port", str(port)]
        process = start(args, SERVER_DIR.parent)
    try:
        assert wait_until_up(port).status_code == 200
    finally:
        out = stop(process)
    assert f"모의 서버를 켰습니다: http://localhost:{port}/" in out
    assert "GET /stock/" in out
    if os.name != "nt":
        assert "모의 서버를 껐습니다." in out
        assert process.returncode == 0


@NO_IPV6
def test_both_loopback_addresses_answer(tmp_path):
    port = free_port()
    process = start([str(RUN), "--port", str(port)], tmp_path)
    try:
        wait_until_up(port)
        url = f"http://[::1]:{port}/robots.txt"
        assert requests.get(url, timeout=5).status_code == 200
    finally:
        stop(process)


@NO_IPV6
def test_port_in_use_on_ipv6_explains(tmp_path):
    port = free_port()
    with socket.socket(socket.AF_INET6) as busy:
        busy.bind(("::1", port))
        busy.listen()
        process = start([str(RUN), "--port", str(port)], tmp_path)
        out, _ = process.communicate(timeout=10)
    assert process.returncode == 1
    assert "켜지 못했습니다" in out


def test_port_in_use_explains(tmp_path):
    with socket.socket() as busy:
        busy.bind(("127.0.0.1", 0))
        busy.listen()
        port = busy.getsockname()[1]
        process = start([str(RUN), "--port", str(port)], tmp_path)
        out, _ = process.communicate(timeout=10)
    assert process.returncode == 1
    assert f"{port}번 포트로 모의 서버를 켜지 못했습니다." in out
    assert f"--port {port + 1}" in out
    assert f"http://localhost:{port + 1}/" in out


def test_robots_txt(base, session):
    response = session.get(base + "/robots.txt", timeout=10)
    assert response.headers["Content-Type"] == "text/plain; charset=utf-8"
    robots = RobotFileParser()
    robots.parse(response.content.decode("utf-8").splitlines())
    for path in ["/stock/", "/stock/quotes?page=2", "/stock/openapi/"]:
        assert robots.can_fetch(UA, base + path)
    for path in ["/_admin/reset", "/stock/search?q=a"]:
        assert not robots.can_fetch(UA, base + path)
    assert robots.crawl_delay(UA) is None  # 간격은 주석으로만


def test_home_lists_stages(base, session):
    response = session.get(base + "/", timeout=10)
    assert '<a href="/stock/">/stock/</a>' in response.text
    assert session.get(base + "/nope", timeout=10).status_code == 404


def test_bad_post_length_is_400(base):
    parts = urlsplit(base)
    conn = http.client.HTTPConnection(parts.hostname, parts.port,
                                      timeout=10)
    conn.putrequest("POST", "/_admin/reset")
    conn.putheader("Content-Length", "abc")
    conn.endheaders()
    assert conn.getresponse().status == 400
    conn.close()


def test_log_lines_do_not_mix_under_concurrent_requests(tmp_path):
    # 동시에 받은 요청(8장 동시 수집)도 서버 창에 한 줄씩 찍힌다
    port = free_port()
    process = start([str(RUN), "--port", str(port)], tmp_path)
    try:
        wait_until_up(port)
        url = f"http://127.0.0.1:{port}/stock/item/VS001"
        threads = [threading.Thread(target=requests.get, args=(url,),
                                    kwargs={"timeout": 10})
                   for _ in range(30)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
    finally:
        out = stop(process)
    lines = [line for line in out.splitlines() if "GET /stock/item" in line]
    assert len(lines) == 30
    pattern = re.compile(r"\d\d:\d\d:\d\d  (200|429|403)  "
                         r"GET /stock/item/VS001")
    assert all(pattern.fullmatch(line) for line in lines)
