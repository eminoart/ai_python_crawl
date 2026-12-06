"""3단계 더: async로 동시에, 한도 아래로(collect_async.py).

시간 간격(PAUSE·GAP)과 서버 규칙(10초에 20번)을 같은 비율로 줄여
실제 시계로 확인한다. 간격 없이 보내는 장면만 가짜 시계 서버(base)를
쓴다(시간이 가지 않으니 한도 규칙이 정확히 그대로 드러난다).
실제 시계 단언은 흔들림(SLACK)을 허용하고, Pacer의 정확한 간격은
가짜 시계(LoopClock)로 따로 본다.
"""
import asyncio
import socket
import subprocess
import sys
import threading
import time
from collections import Counter
from contextlib import contextmanager

import pandas as pd
import pytest

import collect_async
from conftest import CH08, running
from mock_server.app import MockApp
from mock_server.limiter import RateLimiter, Rules
from mock_server.stock import StockSite

SCALE = 0.1  # 1초 → 0.1초, 10초 → 1초
SLACK = 0.95  # 실제 시계로 잰 '최소 시간'은 5%까지 흔들려도 통과
FEW = [f"VS{n:03d}" for n in range(1, 11)]  # 느린 서버 비교용 10종목
REAL_ASYNC_SLEEP = asyncio.sleep


class Arrivals:
    """서버가 요청을 센 시각(실제 시계)을 모은다."""

    def __init__(self):
        self.times = []

    def __call__(self):
        now = time.monotonic()
        self.times.append(now)
        return now


class InFlight:
    """느린 서버가 동시에 붙잡고 있는 요청 수의 최댓값."""

    def __init__(self):
        self.now = 0
        self.most = 0
        self.lock = threading.Lock()

    def __call__(self, seconds):
        with self.lock:
            self.now += 1
            self.most = max(self.most, self.now)
        time.sleep(seconds)
        with self.lock:
            self.now -= 1


class SlowOnce:
    """nth번째 상세 요청 하나만 늦게 답한다(나머지는 바로)."""

    def __init__(self, nth):
        self.nth = nth
        self.calls = 0
        self.lock = threading.Lock()

    def __call__(self, seconds):
        with self.lock:
            self.calls += 1
            mine = self.calls
        if mine == self.nth:
            time.sleep(seconds)


class LoopClock:
    """가짜 시계: asyncio.sleep이 기다리지 않고 시계만 앞으로 돌린다."""

    def __init__(self):
        self.now = 0.0

    def monotonic(self):
        return self.now

    async def sleep(self, seconds):
        self.now += seconds
        await REAL_ASYNC_SLEEP(0)  # 다른 작업에 차례만 넘긴다


def closed_port():
    """방금 비운 포트 번호(아무 서버도 듣지 않는다)."""
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def scaled_rules():
    return Rules(window=10 * SCALE, limit=20, cooldown=1, ban=6)


@pytest.fixture
def mod(tmp_path, monkeypatch):
    monkeypatch.setattr(collect_async, "CSV_PATH",
                        tmp_path / "quotes_async.csv")
    monkeypatch.setattr(collect_async, "PAUSE", 1 * SCALE)
    monkeypatch.setattr(collect_async, "GAP", 1 * SCALE)
    return collect_async


@contextmanager
def serving(mod, monkeypatch, site):
    with running(MockApp([site])) as url:
        monkeypatch.setattr(mod, "BASE_URL", url + "/stock/")
        yield


@pytest.fixture
def scaled(mod, monkeypatch):
    """줄인 규칙(1초에 20번)을 실제 시계로 세는 서버."""
    arrivals = Arrivals()
    site = StockSite(limiter=RateLimiter(scaled_rules(), clock=arrivals))
    with serving(mod, monkeypatch, site):
        yield arrivals


def run(mod, mode):
    started = time.monotonic()
    try:
        mod.main(mode)
        code = 0
    except SystemExit as stopped:
        code = stopped.code
    return code, time.monotonic() - started


def test_nogap_mixes_429_and_saves_nothing(mod, base, monkeypatch,
                                           capsys):
    monkeypatch.setattr(mod, "BASE_URL", base + "/stock/")
    code, _ = run(mod, "nogap")
    lines = capsys.readouterr().out.splitlines()
    assert code == 1
    assert lines[0] == "요청 로그: 200 20번 · 429 5번 · 403 5번"
    assert lines[1].startswith("받지 못한 종목 10개: 저장하지 않습니다. (")
    assert not mod.CSV_PATH.exists()  # 막힌 응답은 행이 되지 않는다


def test_429_is_not_a_row(mod, base, monkeypatch):
    # 한 종목이라도 429면 그 응답은 None: 빈 행을 만들지 않는다
    monkeypatch.setattr(mod, "BASE_URL", base + "/stock/")
    log = Counter()
    pages = asyncio.run(mod.collect("nogap", log))
    got = [page for page in pages if page is not None]
    assert len(pages) == 30 and len(got) == 20 == log[200]
    assert all('<h1 class="name">' in page for page in got)


def test_semaphore_alone_is_not_a_speed_limit(mod, scaled, capsys):
    code, seconds = run(mod, "nogap")
    assert code == 1
    assert "429" in capsys.readouterr().out
    assert seconds < 10 * SCALE  # 1초 안에 30번: 동시 개수만으로는 빠르다


def test_paced_stays_under_the_limit(mod, scaled, capsys):
    code, seconds = run(mod, "paced")
    out = capsys.readouterr().out.splitlines()
    assert code == 0
    assert out[0] == "요청 로그: 200 30번"
    assert out[1].startswith("quotes_async.csv에 30행 저장 (")
    times = scaled.times
    gaps = [b - a for a, b in zip(times, times[1:])]
    assert len(times) == 30
    # 서버 도착 간격은 통신에 따라 흔들린다: 한 칸은 넉넉히, 평균은 촘촘히
    assert min(gaps) >= 0.5 * mod.GAP
    assert times[-1] - times[0] >= 29 * mod.GAP * SLACK
    window = 10 * SCALE
    busiest = max(sum(1 for t in scaled.times if s <= t < s + window)
                  for s in scaled.times)
    assert busiest <= 11  # 한도 20의 절반 남짓
    assert seconds >= 29 * mod.GAP * SLACK  # 한도 아래로는 빨라지지 않음


def test_order_and_paced_give_the_same_rows(mod, scaled):
    assert run(mod, "order")[0] == 0
    in_order = pd.read_csv(mod.CSV_PATH, encoding="utf-8-sig")
    mod.CSV_PATH.unlink()
    time.sleep(10 * SCALE)  # 서버의 요청 기록이 비워지게
    assert run(mod, "paced")[0] == 0
    together = pd.read_csv(mod.CSV_PATH, encoding="utf-8-sig")
    pd.testing.assert_frame_equal(in_order, together)
    assert list(together.columns) == ["종목코드", "종목명", "종가", "거래량"]
    assert list(together["종목코드"]) == mod.CODES
    first = together.iloc[0].to_dict()
    assert first == {"종목코드": "VS001", "종목명": "미리솔에너지",
                     "종가": 64100, "거래량": 39694}


def test_slow_server_overlaps_waiting(mod, monkeypatch):
    # 응답 0.3초(간격 0.1초의 3배): 동시에 받으면 기다림이 겹친다
    monkeypatch.setattr(mod, "CODES", FEW)
    held = InFlight()
    site = StockSite(limiter=RateLimiter(scaled_rules()),
                     slow=3 * SCALE, sleep=held)
    with serving(mod, monkeypatch, site):
        code_order, in_order = run(mod, "order")
        time.sleep(10 * SCALE)
        held.most = 0
        code_paced, together = run(mod, "paced")
    assert code_order == code_paced == 0
    assert in_order >= 10 * (mod.PAUSE + 3 * SCALE) * SLACK  # 쉼 + 응답
    assert together < in_order / 2
    assert together >= 9 * mod.GAP * SLACK  # 간격(한도)보다 빠르지 않음
    assert 2 <= held.most <= mod.WORKERS


def test_workers_cap_how_many_wait_together(mod, monkeypatch):
    # 간격이 없어도 동시에 붙잡히는 요청은 WORKERS개까지
    monkeypatch.setattr(mod, "CODES", FEW)
    held = InFlight()
    site = StockSite(limiter=RateLimiter(Rules(limit=100)),
                     slow=2 * SCALE, sleep=held)
    with serving(mod, monkeypatch, site):
        assert run(mod, "nogap")[0] == 0
    assert held.most == mod.WORKERS


def test_pacer_spaces_starts(monkeypatch):
    # 가짜 시계라 실제로 기다리지 않고, 시작 시각이 정확히 나온다
    clock = LoopClock()
    monkeypatch.setattr(collect_async, "time", clock)
    monkeypatch.setattr(asyncio, "sleep", clock.sleep)

    async def starts(gap, count):
        pacer = collect_async.Pacer(gap)
        seen = []

        async def one():
            await pacer.wait()
            seen.append(clock.now)

        await asyncio.gather(*(one() for _ in range(count)))
        return seen

    assert asyncio.run(starts(1, 5)) == [0, 1, 2, 3, 4]
    clock.now = 10.0
    assert asyncio.run(starts(0, 5)) == [10.0] * 5  # 간격 0: 기다리지 않음


def test_timeout_is_a_missing_page(mod, monkeypatch, capsys):
    # 한 종목만 시간 초과: 트레이스백 없이 '받지 못한 종목' 길로 끝남
    monkeypatch.setattr(mod, "CODES", FEW)
    monkeypatch.setattr(mod, "TIMEOUT", 3 * SCALE)
    site = StockSite(limiter=RateLimiter(scaled_rules()),
                     slow=10 * SCALE, sleep=SlowOnce(5))
    with serving(mod, monkeypatch, site):
        code, _ = run(mod, "paced")
    lines = capsys.readouterr().out.splitlines()
    assert code == 1
    assert lines[0] == "요청 로그: 200 9번 · ReadTimeout 1번"
    assert lines[1].startswith("받지 못한 종목 1개: 저장하지 않습니다. (")
    assert not mod.CSV_PATH.exists()  # 받은 9개도 반쪽 표로 남기지 않음


def test_server_off_is_counted_not_a_traceback(mod, monkeypatch, capsys):
    monkeypatch.setattr(mod, "CODES", FEW)
    monkeypatch.setattr(mod, "BASE_URL",
                        f"http://127.0.0.1:{closed_port()}/stock/")
    code, _ = run(mod, "paced")
    lines = capsys.readouterr().out.splitlines()
    assert code == 1
    assert len(lines) == 2
    assert lines[0] == "요청 로그: ConnectError 10번"
    assert lines[1].startswith("받지 못한 종목 10개: 저장하지 않습니다. (")
    assert not mod.CSV_PATH.exists()


def test_unknown_mode_stops(tmp_path):
    result = subprocess.run(
        [sys.executable, str(CH08 / "collect_async.py"), "fast"],
        capture_output=True, text=True, encoding="utf-8", cwd=tmp_path,
        timeout=60)
    assert result.returncode == 1
    assert "모드는 paced, order, nogap 중 하나입니다." in result.stderr
