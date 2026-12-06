"""일터숲 공고 목록과 상세를 받는다(로그인 확인·멈춤·이어 받기)."""
import json
import time
from collections import Counter
from datetime import datetime
from pathlib import Path

import pandas as pd
import requests
from bs4 import BeautifulSoup

BASE_URL = "http://localhost:8800/jobs/"
USER_AGENT = "my-crawler/1.0 (+https://example.com/contact)"
TIMEOUT = 10  # 초
PAUSE = 1  # 요청 사이에 쉬는 초(약관 제5조: 1초 이상)
LIST_PAGES = 2  # 목록 쪽수
LOGGED_IN = "form.login-state span.user"  # 로그인한 사람에게만 보임
HERE = Path(__file__).parent
AUTH_FILE = HERE / "auth.json"  # login_once.py가 저장한 로그인 상태
PROGRESS_FILE = HERE / "progress.json"  # 이어 받기 기록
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


def load_progress():
    """지난번에 받아 둔 상세 행. 기록이 없으면 빈 목록."""
    if not PROGRESS_FILE.exists():
        return []
    return json.loads(PROGRESS_FILE.read_text(encoding="utf-8"))


def save_progress(rows):
    temp = PROGRESS_FILE.with_suffix(".tmp")  # 임시 파일에 먼저 쓰고
    temp.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
    temp.replace(PROGRESS_FILE)  # 한 번에 바꿔 끼운다(7장과 같음)


def report_stop(done, total, response):
    when = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"멈춤: 상세 {done}/{total} 받음 "
          "(login_once.py로 다시 로그인한 뒤 돌리면 그다음부터)")
    print(f"이유: 로그인이 풀림 · {when} · {response.url}")


def collect_details(session, jobs, rows, log):
    """상세를 차례로 받는다. 로그인이 풀렸으면 멈추고 False."""
    done = {row["공고번호"] for row in rows}
    for job in jobs:
        if job["공고번호"] in done:  # 지난번에 받은 공고
            continue
        response = fetch(session, f"{BASE_URL}posting/{job['공고번호']}")
        soup = BeautifulSoup(response.content, "lxml")
        log["로그인 확인"] += 1
        if soup.select_one(LOGGED_IN) is None:  # 로그인 화면이 왔다
            log["풀림"] += 1
            report_stop(len(rows), len(jobs), response)
            return False
        rows.append({**job, **read_detail(soup)})
        save_progress(rows)  # 한 건 받을 때마다 기록
    return True


def main():
    if not AUTH_FILE.exists():  # 로그인 상태 파일이 없으면 시작하지 않음
        raise SystemExit("auth.json이 없습니다. login_once.py를 먼저 실행하세요.")
    started = time.time()
    rows = load_progress()
    if rows:
        print(f"이어 받기: 상세 {len(rows)}건을 받은 기록이 있어 그다음부터")
    log = Counter({"로그인 확인": 0, "풀림": 0})
    with requests.Session() as session:
        session.headers["User-Agent"] = USER_AGENT
        load_cookies(session)
        jobs = read_list(session)
        finished = collect_details(session, jobs, rows, log)
    print(f"로그인 확인 {log['로그인 확인']}번 · 풀림 {log['풀림']}번")
    if not finished:
        raise SystemExit(1)  # 멈춤을 실패(종료 코드 1)로 알림
    PROGRESS_FILE.unlink(missing_ok=True)  # 다 받았으니 기록 지우기
    pd.DataFrame(rows).to_csv(CSV_PATH, index=False, encoding="utf-8-sig")
    seconds = time.time() - started
    print(f"{CSV_PATH.name}에 {len(rows)}행 저장 (약 {seconds:.0f}초)")


if __name__ == "__main__":
    main()
