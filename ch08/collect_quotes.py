"""거래량 상위 10종목의 상세·공시를 받는다(간격·재시도·멈춤·캐시)."""
import random
import time
from collections import Counter
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

import pandas as pd
import requests
from bs4 import BeautifulSoup

BASE_URL = "http://localhost:8800/stock/"
USER_AGENT = "my-crawler/1.0 (+https://example.com/contact)"
TIMEOUT = 10  # 초
PAUSE = 1  # 요청 사이에 쉬는 초
MAX_RETRIES = 3  # 다시 보내는 최대 횟수(1→2→4초)
MAX_429 = 3  # 429가 이만큼 이어지면 멈춤
MAX_WAIT = 60  # 이보다 오래 기다리라고 하면 멈춤(초)
RETRY_CODES = {429, 500, 502, 503, 504}  # 기다렸다 다시 볼 코드
QUOTE_PAGES = 5  # 시세표 쪽수
TOP_N = 10  # 거래량 상위 몇 종목
HERE = Path(__file__).parent
RAW_DIR = HERE / "raw"  # 받은 원본(캐시). 거래일 폴더로 나눔
CSV_PATH = HERE / "quotes.csv"


def retry_after_seconds(value):
    """Retry-After를 초로 바꾼다. 초(10)와 날짜 두 형식이 있다."""
    try:
        return max(0, int(value))
    except ValueError:
        pass
    try:
        when = parsedate_to_datetime(value)  # HTTP 날짜 형식
    except ValueError:
        return None  # 읽을 수 없는 값
    if when.tzinfo is None:  # '-0000'으로 적힌 날짜
        when = when.replace(tzinfo=timezone.utc)
    now = datetime.now(timezone.utc)
    return max(0, (when - now).total_seconds())


def wait_seconds(response, attempt):
    """다시 보내기 전에 쉴 초. 서버가 알려 준 값이 먼저다."""
    value = response.headers.get("Retry-After")
    seconds = retry_after_seconds(value) if value else None
    if seconds is None:  # 안 알려 주면 1→2→4초 + 무작위 0~1초
        seconds = 2 ** attempt + random.uniform(0, 1)
    return seconds


def fetch(session, url, log):
    """url을 받는다. 429·5xx면 쉬었다가 다시 보낸다."""
    streak = 0  # 이어서 받은 429 수
    for attempt in range(MAX_RETRIES + 1):  # 첫 요청 + 재시도
        time.sleep(PAUSE)
        response = session.get(url, timeout=TIMEOUT)
        status = response.status_code
        log[status] += 1
        streak = streak + 1 if status == 429 else 0
        if status not in RETRY_CODES or streak == MAX_429:
            return response
        wait = wait_seconds(response, attempt)
        if attempt == MAX_RETRIES or wait > MAX_WAIT:
            return response  # 더 기다려도 안 됨: 멈출 차례
        print(f"  {status}: {wait:.1f}초 쉬고 다시 보냄")
        time.sleep(wait)


def report_stop(stage, done, total, response):
    when = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"멈춤: {stage} {done}/{total} 받음 (다시 돌리면 그다음부터)")
    print(f"이유: {response.status_code} {response.reason} · {when} · "
          f"{response.url}")


def download(session, stage, jobs, log):
    """(저장할 경로, 주소)를 차례로 받아 둔다. 멈추면 False."""
    fresh = 0  # 이번에 새로 받은 수
    for done, (path, url) in enumerate(jobs):
        if path.exists():  # 전에 받은 원본: 다시 요청하지 않음
            continue
        response = fetch(session, url, log)
        status = response.status_code
        if status == 200:
            path.write_bytes(response.content)
            fresh += 1
        elif status == 403 or status in RETRY_CODES:
            report_stop(stage, done, len(jobs), response)
            return False
        else:
            print("건너뜀:", status, url)
    print(f"{stage}: {len(jobs)}개 중 새로 받음 {fresh}")
    return True


def read_html(path):
    return BeautifulSoup(path.read_bytes(), "lxml")


def text_of(tag, selector):
    found = tag.select_one(selector)
    if found is None:
        return ""  # 못 찾으면 빈 값
    return found.get_text(strip=True)


def to_number(text):
    """'16,176,540'·'+29.88%' 같은 화면 글자를 숫자로."""
    text = text.replace(",", "").replace("%", "")
    return float(text) if "." in text else int(text)


def top_codes(folder):
    """저장한 시세표에서 거래량이 큰 종목코드 TOP_N개."""
    found = []
    for page in range(1, QUOTE_PAGES + 1):
        soup = read_html(folder / f"quotes-{page}.html")
        for tr in soup.select("table.quotes tbody tr[data-code]"):
            volume = to_number(text_of(tr, "td.volume"))
            found.append((volume, tr["data-code"]))
    print(f"시세표 {len(found)}종목 중 거래량 상위 {TOP_N}")
    found.sort(reverse=True)
    return [code for volume, code in found[:TOP_N]]


def read_item(folder, code):
    soup = read_html(folder / f"item-{code}.html")
    links = soup.select("section.recent-disclosures a")
    return {
        "종목코드": code,
        "종목명": text_of(soup, "h1.name"),
        "종가": to_number(text_of(soup, "strong.now")),
        "등락률(%)": to_number(text_of(soup, "span.rate")),
        "거래량": to_number(text_of(soup, "dd.volume")),
        "거래대금(백만 원)": to_number(text_of(soup, "dd.trade-value")),
        "공시": " ".join(a["href"].split("/")[-1] for a in links),
    }


def trade_folder(session, log):
    """시세표 1쪽에 적힌 거래일로 raw/<거래일>/을 만든다. 막히면 None."""
    response = fetch(session, f"{BASE_URL}quotes?page=1", log)
    if response.status_code != 200:
        report_stop("시세표", 0, QUOTE_PAGES, response)
        return None
    soup = BeautifulSoup(response.content, "lxml")
    day = text_of(soup, "p.date")[:10]  # '2026-12-04 장 마감 기준'
    folder = RAW_DIR / day  # 같은 날 다시 돌리면 같은 폴더
    folder.mkdir(exist_ok=True)
    (folder / "quotes-1.html").write_bytes(response.content)
    print(f"거래일 {day}: raw/{day}/에 저장")
    return folder


def collect(session, log):
    """거래일 → 시세표 → 상위 종목 상세 → 그 종목 공시. 멈추면 None."""
    folder = trade_folder(session, log)
    if folder is None:
        return None
    pages = [(folder / f"quotes-{n}.html", f"{BASE_URL}quotes?page={n}")
             for n in range(1, QUOTE_PAGES + 1)]
    if not download(session, "시세표", pages, log):
        return None
    codes = top_codes(folder)
    items = [(folder / f"item-{code}.html", f"{BASE_URL}item/{code}")
             for code in codes]
    if not download(session, "상세", items, log):
        return None
    rows = [read_item(folder, code) for code in codes]
    ids = [doc_id for row in rows for doc_id in row["공시"].split()]
    docs = [(folder / f"disclosure-{doc_id}.html",
             f"{BASE_URL}disclosures/{doc_id}") for doc_id in ids]
    if not download(session, "공시", docs, log):
        return None
    return rows


def log_text(log):
    """상태 코드별 횟수를 '200 26번 · 429 1번'처럼 적는다."""
    return " · ".join(f"{status} {count}번"
                      for status, count in log.items())


def main():
    started = time.time()
    RAW_DIR.mkdir(exist_ok=True)
    log = Counter()  # 상태 코드별 횟수
    with requests.Session() as session:
        session.headers["User-Agent"] = USER_AGENT
        rows = collect(session, log)
    print("요청 로그:", log_text(log))
    if rows is None:
        raise SystemExit(1)  # 멈춤을 실패(종료 코드 1)로 알림
    df = pd.DataFrame(rows)
    df.to_csv(CSV_PATH, index=False, encoding="utf-8-sig")
    seconds = time.time() - started
    print(f"{CSV_PATH.name}에 {len(rows)}행 저장 (약 {seconds:.0f}초)")


if __name__ == "__main__":
    main()
