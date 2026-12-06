"""시세표 1쪽 30종목의 상세를 동시에 받는다(동시 개수 + 속도 상한).

python ch08/collect_async.py          ③ 동시에, 한도 아래로
python ch08/collect_async.py order    ① 순서대로(1초 간격)
python ch08/collect_async.py nogap    ② 동시에, 간격 없이
"""
import asyncio
import sys
import time
from collections import Counter
from pathlib import Path

import httpx
import pandas as pd
from bs4 import BeautifulSoup

from collect_quotes import log_text, text_of, to_number

BASE_URL = "http://localhost:8800/stock/"
USER_AGENT = "my-crawler/1.0 (+https://example.com/contact)"
TIMEOUT = 10  # 초
PAUSE = 1  # ① 순서대로: 요청 사이에 쉬는 초(3단계 속도 조절과 같음)
GAP = 1  # ③ 동시에: 요청을 시작하는 최소 간격(초)
WORKERS = 3  # 동시에 기다리는 요청 수
CODES = [f"VS{n:03d}" for n in range(1, 31)]  # 시세표 1쪽 30종목
MODES = ["paced", "order", "nogap"]  # ③ ① ②
CSV_PATH = Path(__file__).parent / "quotes_async.csv"


class Pacer:
    """모든 작업이 나눠 쓰는 속도 상한: 시작을 gap초씩 띄운다."""

    def __init__(self, gap):
        self.gap = gap
        self.lock = asyncio.Lock()
        self.next_start = 0.0  # 다음 요청이 시작해도 되는 시각

    async def wait(self):
        async with self.lock:  # 한 번에 한 작업만 차례를 받는다
            delay = self.next_start - time.monotonic()
            if delay > 0:
                await asyncio.sleep(delay)
            self.next_start = time.monotonic() + self.gap


async def fetch(client, code, log):
    """상세 한 쪽. 200이 아니거나 못 받으면 None(데이터가 아니다)."""
    try:
        response = await client.get(f"{BASE_URL}item/{code}")
    except httpx.HTTPError as error:  # 시간 초과·연결 실패 등
        log[type(error).__name__] += 1  # 예: ReadTimeout
        return None
    log[response.status_code] += 1
    if response.status_code != 200:
        return None
    return response.text


async def in_order(client, log):
    """① 순서대로: 쉬고, 받고, 다음(3단계 속도 조절과 같은 방식)."""
    pages = []
    for code in CODES:
        await asyncio.sleep(PAUSE)
        pages.append(await fetch(client, code, log))
    return pages


async def fetch_in_turn(client, code, log, workers, pacer):
    async with workers:  # 빈자리가 날 때까지 기다림
        await pacer.wait()  # 내 시작 차례를 기다림
        return await fetch(client, code, log)


async def together(client, log, gap):
    """②③ 동시에: WORKERS개까지 함께 기다리고, gap초마다 시작."""
    workers = asyncio.Semaphore(WORKERS)
    pacer = Pacer(gap)
    jobs = [fetch_in_turn(client, code, log, workers, pacer)
            for code in CODES]
    return await asyncio.gather(*jobs)  # 결과는 CODES 순서대로


def read_item(code, html):
    soup = BeautifulSoup(html, "lxml")
    return {
        "종목코드": code,
        "종목명": text_of(soup, "h1.name"),
        "종가": to_number(text_of(soup, "strong.now")),
        "거래량": to_number(text_of(soup, "dd.volume")),
    }


async def collect(mode, log):
    headers = {"User-Agent": USER_AGENT}
    async with httpx.AsyncClient(headers=headers,
                                 timeout=TIMEOUT) as client:
        if mode == "order":
            return await in_order(client, log)
        gap = 0 if mode == "nogap" else GAP
        return await together(client, log, gap)


def main(mode="paced"):
    started = time.time()
    log = Counter()  # 상태 코드(못 받으면 오류 이름)별 횟수
    pages = asyncio.run(collect(mode, log))
    seconds = time.time() - started
    print("요청 로그:", log_text(log))
    missing = [code for code, html in zip(CODES, pages) if html is None]
    if missing:  # 막힌 응답을 빈 행으로 남기지 않는다
        print(f"받지 못한 종목 {len(missing)}개: 저장하지 않습니다. "
              f"({seconds:.1f}초)")
        raise SystemExit(1)
    rows = [read_item(code, html) for code, html in zip(CODES, pages)]
    df = pd.DataFrame(rows)
    df.to_csv(CSV_PATH, index=False, encoding="utf-8-sig")
    print(f"{CSV_PATH.name}에 {len(rows)}행 저장 ({seconds:.1f}초)")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "paced"
    if mode not in MODES:
        raise SystemExit(f"모드는 {', '.join(MODES)} 중 하나입니다.")
    main(mode)
