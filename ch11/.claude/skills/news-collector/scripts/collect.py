"""'새록'이 나온 기사와 그 댓글을 모은다(10장 collect_news.py를 Skill로).

    python .claude/skills/news-collector/scripts/collect.py
    python .claude/skills/news-collector/scripts/collect.py \\
        --selectors proposals/2026-12-06/selectors.json \\
        --out proposals/2026-12-06
셀렉터는 selectors.json에서 읽는다. 결과는 data/(또는 --out 폴더)에.
경로는 명령을 실행한 폴더(프로젝트) 기준이다. 고친 안(--selectors)은
proposals/ 아래 파일만, 그 결과(--out)도 proposals/ 아래로만 받는다.
"""
import argparse
import json
import os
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

BASE_URL = "http://localhost:8800"  # 모의 서버(인자로 바꾸지 않음)
USER_AGENT = "my-crawler/1.0 (+https://example.com/contact)"
TIMEOUT = 10  # 초
PAUSE = 1  # 요청 사이에 쉬는 초
MAX_PAGES = 10  # 안전장치: 목록을 넘길 최대 쪽수
BRAND = "새록"
HERE = Path(__file__).parent  # 이 파일이 있는 폴더(scripts)
SELECTORS_PATH = HERE / "selectors.json"  # 승인된 셀렉터
DATA_DIR = Path("data")  # 명령을 실행한 폴더(프로젝트) 아래
PROPOSALS_DIR = Path("proposals")  # 승인 전 고친 안은 여기 아래만
KEYS = ["기사", "제목", "날짜", "전체건수", "다음", "본문"]
NEWS_COLUMNS = ["기사id", "제목", "날짜", "주소", "브랜드"]
COMMENT_COLUMNS = ["기사id", "댓글id", "작성시각", "글"]
SAMPLE = 5  # 사람이 원문과 대조할 표본 수
SEED = 10  # 표본을 늘 같게 뽑으려고
DATE_FORMATS = ["%Y.%m.%d %H:%M",  # 2026.12.04 17:55
                "%Y-%m-%dT%H:%M:%S%z"]  # 2026-12-04T17:55:00+09:00
KST = ZoneInfo("Asia/Seoul")  # 시간대가 붙은 시각은 한국 시각으로


def load_selectors(path):
    """칸 이름: 셀렉터. 사이트가 바뀌면 이 파일만 바꾼다."""
    selectors = json.loads(path.read_text(encoding="utf-8"))
    missing = [key for key in KEYS if key not in selectors]
    if missing:
        raise SystemExit(f"{shown(path)}에 없는 칸: {missing}")
    return selectors


def shown(path):
    """화면에 찍을 경로: 지금 폴더 기준 상대 경로."""
    return Path(os.path.relpath(path)).as_posix()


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


def card_row(card, page_url, selectors):
    article_id = card.get("data-article-id", "")
    url = urljoin(page_url, f"article/{article_id}")
    return {
        "기사id": article_id,
        "제목": read(card, selectors["제목"]),
        "날짜": clean_date(read(card, selectors["날짜"])),
        "주소": url if article_id else "",
    }


def list_pages(session, url, log, selectors, raw_dir):
    """'다음'을 따라 목록을 끝까지. (기사 행, 목록 머리 글자)."""
    rows, total = [], ""
    for page in range(1, MAX_PAGES + 1):
        response = fetch(session, url, log)
        (raw_dir / f"list-{page}.html").write_bytes(response.content)
        soup = BeautifulSoup(response.content, "lxml")
        total = total or read(soup, selectors["전체건수"])
        rows += [card_row(card, url, selectors)
                 for card in soup.select(selectors["기사"])]
        next_link = soup.select_one(selectors["다음"])
        if next_link is None:
            break
        url = urljoin(url, next_link["href"])
    print(f"목록 {page}쪽: 기사 {len(rows)}건")
    return rows, total


def mark_brand(session, rows, log, selectors, raw_dir):
    """기사 쪽을 열어 제목·본문에 브랜드가 나오는지 표시한다."""
    for row in rows:
        row["브랜드"] = False
        if not row["주소"]:
            continue
        response = fetch(session, row["주소"], log)
        name = f"article-{row['기사id']}.html"
        (raw_dir / name).write_bytes(response.content)
        soup = BeautifulSoup(response.content, "lxml")
        body = " ".join(p.get_text() for p in
                        soup.select(selectors["본문"]))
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


def save_log(log, total, path):
    record = {"실행시각": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
              "상태코드": {str(code): n for code, n in log.items()},
              "전체건수": total}
    path.write_text(json.dumps(record, ensure_ascii=False),
                    encoding="utf-8")


def save_sample(news, path):
    """사람이 원문과 대조할 표본(같은 결과면 같은 행)."""
    size = min(SAMPLE, len(news))
    sample = news.sample(size, random_state=SEED).sort_index()
    sample.to_csv(path, index=False, encoding="utf-8-sig")
    return size


def inside(path, folder):
    """path가 folder 아래(folder 자신은 아님)에 있는가."""
    path, folder = path.resolve(), folder.resolve()
    return path != folder and path.is_relative_to(folder)


def parse_args():
    parser = argparse.ArgumentParser(description="'새록' 기사·댓글 수집")
    parser.add_argument(
        "--selectors", type=Path,
        help="고친 안(proposals/<폴더>/selectors.json). 없으면 승인된 셀렉터")
    parser.add_argument(
        "--out", type=Path,
        help="결과 폴더(기본 data). --selectors를 주면 proposals/<폴더>")
    args = parser.parse_args()
    if args.selectors is None:  # 승인된 셀렉터로 매일 수집
        args.selectors = SELECTORS_PATH
        args.out = args.out or DATA_DIR
        if (args.out.resolve() != DATA_DIR.resolve()
                and not inside(args.out, PROPOSALS_DIR)):
            parser.error("--out은 data나 proposals/<폴더>만 받습니다")
    elif not inside(args.selectors, PROPOSALS_DIR):
        parser.error("--selectors는 proposals/ 아래 파일만 받습니다")
    elif args.out is None or not inside(args.out, PROPOSALS_DIR):
        parser.error("--selectors를 쓰면 --out도 proposals/<폴더>여야 "
                     "합니다")
    return args


def main():
    args = parse_args()
    selectors = load_selectors(args.selectors)
    news_url = urljoin(BASE_URL, "/news/")
    print(f"셀렉터: {shown(args.selectors)}")
    started = time.time()
    out, raw_dir = args.out, args.out / "raw"
    shutil.rmtree(raw_dir, ignore_errors=True)  # 지난 실행의 원본
    raw_dir.mkdir(parents=True)
    for name in ("news.csv", "comments.csv", "news_log.json",
                 "sample.csv"):
        (out / name).unlink(missing_ok=True)  # 멈춘 날 어제 파일 방지
    log = Counter()  # 상태 코드별 횟수
    with requests.Session() as session:
        session.headers["User-Agent"] = USER_AGENT
        rows, total = list_pages(session, news_url, log, selectors,
                                 raw_dir)
        mark_brand(session, rows, log, selectors, raw_dir)
        comments = []
        for row in rows:
            if row["브랜드"]:
                comments += comments_of(session, news_url,
                                        row["기사id"], log)
    print(f"댓글 {len(comments)}개('{BRAND}' 기사만, 닉네임은 받지 않음)")
    print("요청 로그:", log_text(log))
    save_log(log, total, out / "news_log.json")
    news = pd.DataFrame(rows, columns=NEWS_COLUMNS)
    news.to_csv(out / "news.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(comments, columns=COMMENT_COLUMNS).to_csv(
        out / "comments.csv", index=False, encoding="utf-8-sig")
    size = save_sample(news, out / "sample.csv")
    seconds = time.time() - started
    print(f"저장: {shown(out)}/ news.csv {len(rows)}행 · "
          f"comments.csv {len(comments)}행 · sample.csv {size}행 "
          f"(약 {seconds:.0f}초)")


if __name__ == "__main__":
    main()
