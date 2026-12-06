"""'새록'이 나온 기사와 그 댓글을 모은다(손 수집, requests).

    python collect_news.py                 모의 서버(localhost:8800)
    python collect_news.py --base-url URL  다른 주소의 서버
"""
import argparse
import json
import shutil
import time
from collections import Counter
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin
from zoneinfo import ZoneInfo

import pandas as pd
import requests
from bs4 import BeautifulSoup

BASE_URL = "http://localhost:8800"  # 모의 서버(--base-url로 바꿈)
USER_AGENT = "my-crawler/1.0 (+https://example.com/contact)"
TIMEOUT = 10  # 초
PAUSE = 1  # 요청 사이에 쉬는 초
MAX_PAGES = 10  # 안전장치: 목록을 넘길 최대 쪽수
BRAND = "새록"
HERE = Path(__file__).parent  # 이 파일이 있는 폴더(ch10)
RAW_DIR = HERE / "raw"  # 오늘 받은 HTML(실행할 때마다 새로)
NEWS_PATH = HERE / "news.csv"
COMMENTS_PATH = HERE / "comments.csv"
LOG_PATH = HERE / "news_log.json"  # 요청 로그와 목록 머리 글자
NEWS_COLUMNS = ["기사id", "제목", "날짜", "주소", "브랜드"]
COMMENT_COLUMNS = ["기사id", "댓글id", "작성시각", "글"]

# 칸 이름: 셀렉터. 사이트가 바뀌면 여기만 고친다
SELECTORS = {
    "기사": "[data-article-id]",  # 목록의 기사 하나
    "제목": '[data-field="title"] a',
    "날짜": "time.time",
    "전체건수": "p.count-info",  # 목록 머리의 '전체 기사 20건'
    "다음": "a.btn-next",
    "본문": "#article-body p",
}
DATE_FORMATS = ["%Y.%m.%d %H:%M",  # 2026.12.04 17:55
                "%Y-%m-%dT%H:%M:%S%z"]  # 2026-12-04T17:55:00+09:00
KST = ZoneInfo("Asia/Seoul")  # 시간대가 붙은 시각은 한국 시각으로


def fetch(session, url, log):
    """1초 쉬고 받는다. 못 받았거나 200이 아니면 멈춘다."""
    time.sleep(PAUSE)
    try:
        response = session.get(url, timeout=TIMEOUT)
        status = response.status_code
    except requests.RequestException:  # 서버 꺼짐·시간 초과
        status = "연결 실패"
    log[status] += 1
    if status != 200:
        print("요청 로그:", log_text(log))
        raise SystemExit(f"멈춤: {status} {url}")
    return response


def read(tag, selector):
    """셀렉터로 찾은 첫 요소의 값. 없으면 빈 값."""
    found = tag.select_one(selector)
    if found is None:
        return ""
    # <time>은 datetime 속성에 기계가 읽는 시각을 둔다
    return found.get("datetime") or found.get_text(" ", strip=True)


def clean_date(text):
    """날짜 표기를 '2026-12-04 17:55'(한국 시각)로. 모르는 표기는 그대로."""
    for form in DATE_FORMATS:
        try:
            moment = datetime.strptime(text, form)
        except ValueError:
            continue
        if moment.tzinfo:  # 'Z'(UTC) 등이 붙었으면 한국 시각으로 바꿈
            moment = moment.astimezone(KST)
        return moment.strftime("%Y-%m-%d %H:%M")
    return text


def card_row(card, page_url):
    article_id = card.get("data-article-id", "")
    url = urljoin(page_url, f"article/{article_id}")
    return {
        "기사id": article_id,
        "제목": read(card, SELECTORS["제목"]),
        "날짜": clean_date(read(card, SELECTORS["날짜"])),
        "주소": url if article_id else "",
    }


def list_pages(session, url, log):
    """'다음'을 따라 목록을 끝까지. (기사 행, 목록 머리 글자)."""
    rows, total = [], ""
    for page in range(1, MAX_PAGES + 1):
        response = fetch(session, url, log)
        (RAW_DIR / f"list-{page}.html").write_bytes(response.content)
        soup = BeautifulSoup(response.content, "lxml")
        total = total or read(soup, SELECTORS["전체건수"])
        rows += [card_row(card, url)
                 for card in soup.select(SELECTORS["기사"])]
        next_link = soup.select_one(SELECTORS["다음"])
        if next_link is None:
            break
        url = urljoin(url, next_link["href"])
    print(f"목록 {page}쪽: 기사 {len(rows)}건")
    return rows, total


def mark_brand(session, rows, log):
    """기사 쪽을 열어 제목·본문에 브랜드가 나오는지 표시한다."""
    for row in rows:
        row["브랜드"] = False
        if not row["주소"]:
            continue
        response = fetch(session, row["주소"], log)
        name = f"article-{row['기사id']}.html"
        (RAW_DIR / name).write_bytes(response.content)
        soup = BeautifulSoup(response.content, "lxml")
        body = " ".join(p.get_text() for p in
                        soup.select(SELECTORS["본문"]))
        row["브랜드"] = BRAND in row["제목"] or BRAND in body
    found = sum(row["브랜드"] for row in rows)
    print(f"기사 쪽 {len(rows)}건 중 '{BRAND}' 언급 {found}건")


def comments_of(session, news_url, article_id, log):
    """댓글 API를 쪽마다 부른다. 닉네임은 받지 않는다."""
    rows = []
    for page in range(1, MAX_PAGES + 1):
        url = urljoin(news_url, f"api/comments/{article_id}/{page}.json")
        data = fetch(session, url, log).json()
        rows += [{"기사id": article_id, "댓글id": c["id"],
                  "작성시각": c["written_at"], "글": c["text"]}
                 for c in data["comments"]]
        if not data["has_more"]:
            break
    return rows


def log_text(log):
    """상태 코드별 횟수를 '200 37번'처럼 적는다."""
    return " · ".join(f"{status} {count}번"
                      for status, count in log.items())


def save_log(log, total):
    record = {"실행시각": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
              "상태코드": {str(code): n for code, n in log.items()},
              "전체건수": total}
    LOG_PATH.write_text(json.dumps(record, ensure_ascii=False),
                        encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description="'새록' 기사·댓글 수집")
    parser.add_argument("--base-url", default=BASE_URL, help="서버 주소")
    news_url = urljoin(parser.parse_args().base_url, "/news/")
    started = time.time()
    shutil.rmtree(RAW_DIR, ignore_errors=True)  # 지난 실행의 원본
    RAW_DIR.mkdir()
    for path in (NEWS_PATH, COMMENTS_PATH, LOG_PATH):
        path.unlink(missing_ok=True)  # 멈춘 날 어제 파일이 검사되지 않게
    log = Counter()  # 상태 코드별 횟수
    with requests.Session() as session:
        session.headers["User-Agent"] = USER_AGENT
        rows, total = list_pages(session, news_url, log)
        mark_brand(session, rows, log)
        comments = []
        for row in rows:
            if row["브랜드"]:
                comments += comments_of(session, news_url,
                                        row["기사id"], log)
    print(f"댓글 {len(comments)}개('{BRAND}' 기사만, 닉네임은 받지 않음)")
    print("요청 로그:", log_text(log))
    save_log(log, total)
    pd.DataFrame(rows, columns=NEWS_COLUMNS).to_csv(
        NEWS_PATH, index=False, encoding="utf-8-sig")
    pd.DataFrame(comments, columns=COMMENT_COLUMNS).to_csv(
        COMMENTS_PATH, index=False, encoding="utf-8-sig")
    seconds = time.time() - started
    print(f"{NEWS_PATH.name} {len(rows)}행 · {COMMENTS_PATH.name} "
          f"{len(comments)}행 저장 (약 {seconds:.0f}초)")


if __name__ == "__main__":
    main()
