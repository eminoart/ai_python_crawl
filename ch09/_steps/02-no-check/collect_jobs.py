"""일터숲 공고 목록과 상세를 받아 jobs_hand.csv로 저장한다."""
import json
import time
from pathlib import Path

import pandas as pd
import requests
from bs4 import BeautifulSoup

BASE_URL = "http://localhost:8800/jobs/"
USER_AGENT = "my-crawler/1.0 (+https://example.com/contact)"
TIMEOUT = 10  # 초
PAUSE = 1  # 요청 사이에 쉬는 초(약관 제5조: 1초 이상)
LIST_PAGES = 2  # 목록 쪽수
HERE = Path(__file__).parent
AUTH_FILE = HERE / "auth.json"  # login_once.py가 저장한 로그인 상태
CSV_PATH = HERE / "jobs_hand.csv"


def load_cookies(session):
    """auth.json의 쿠키를 requests 세션에 옮겨 담는다."""
    state = json.loads(AUTH_FILE.read_text(encoding="utf-8"))
    for cookie in state["cookies"]:
        # 연습 서버(localhost)용. 실제 사이트는 domain·path도 넣는다
        session.cookies.set(cookie["name"], cookie["value"])


def fetch(session, url):
    time.sleep(PAUSE)
    response = session.get(url, timeout=TIMEOUT)
    response.raise_for_status()  # 429·403 등은 여기서 멈춤
    return response


def text_of(tag, selector):
    found = tag.select_one(selector)
    if found is None:
        return ""  # 못 찾으면 빈 값
    return found.get_text(strip=True)


def read_list(session):
    """공개 목록에서 공고 번호·제목·회사·경력·마감."""
    rows = []
    for page in range(1, LIST_PAGES + 1):
        response = fetch(session, f"{BASE_URL}?page={page}")
        soup = BeautifulSoup(response.content, "lxml")
        for job in soup.select("li.job[data-job-id]"):
            rows.append({
                "공고번호": job["data-job-id"],
                "제목": text_of(job, "a.title"),
                "회사": text_of(job, ".company"),
                "경력": text_of(job, ".career"),
                "마감": text_of(job, ".deadline"),
            })
    print(f"목록: {LIST_PAGES}쪽, 공고 {len(rows)}건")
    return rows


def read_detail(soup):
    """상세에서 업종·고용 형태·본문. 못 찾은 칸은 빈 값."""
    body = soup.select_one("section.description")
    return {
        "업종": text_of(soup, "p.industry"),
        "고용형태": text_of(soup, "dd.employment"),
        "본문": body.get_text(" ", strip=True) if body else "",
    }


def main():
    started = time.time()
    rows = []
    with requests.Session() as session:
        session.headers["User-Agent"] = USER_AGENT
        load_cookies(session)
        jobs = read_list(session)
        for job in jobs:
            response = fetch(session, f"{BASE_URL}posting/{job['공고번호']}")
            soup = BeautifulSoup(response.content, "lxml")
            rows.append({**job, **read_detail(soup)})
    pd.DataFrame(rows).to_csv(CSV_PATH, index=False, encoding="utf-8-sig")
    seconds = time.time() - started
    print(f"{CSV_PATH.name}에 {len(rows)}행 저장 (약 {seconds:.0f}초)")


if __name__ == "__main__":
    main()
