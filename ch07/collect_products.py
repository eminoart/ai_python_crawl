"""/shop/ 목록을 '다음' 링크로 끝까지 넘겨 products.csv로 저장한다.

쪽마다 원본을 raw/에, 받은 쪽을 progress.json에 적는다. 중간에
끊겨도 다시 실행하면 그다음 쪽부터 이어 받는다.
"""
import json
import re
import time
from pathlib import Path
from urllib.parse import urljoin
from urllib.robotparser import RobotFileParser

import pandas as pd
import requests
from bs4 import BeautifulSoup

START_URL = "https://crawlingstudy-dd3c9.web.app/shop/list/1.html"
ROBOTS_URL = "https://crawlingstudy-dd3c9.web.app/robots.txt"
USER_AGENT = "my-crawler/1.0 (+https://example.com/contact)"
TIMEOUT = 10  # 초
PAUSE = 1  # 요청 사이에 쉬는 초
MAX_PAGES = 30  # 안전장치: 목록을 넘길 최대 쪽수
CARD = "li.product"  # 상품 카드 하나
NEXT_LINK = "a.next"  # '다음' 링크
HERE = Path(__file__).parent
RAW_DIR = HERE / "raw"  # 받은 목록 HTML 원본
PROGRESS_FILE = HERE / "progress.json"  # 이어 받기 기록
CSV_PATH = HERE / "products.csv"


def read_robots(session):
    response = session.get(ROBOTS_URL, timeout=TIMEOUT)
    status = response.status_code
    robots = RobotFileParser()
    if status == 200:
        text = response.content.decode("utf-8")  # 표준이 UTF-8
        robots.parse(text.splitlines())
    elif status in (401, 403) or status >= 500:
        robots.parse(["User-agent: *", "Disallow: /"])  # 모두 막음
    else:
        robots.parse([])  # 404 등 robots.txt 없음: 모두 허용
    return robots


def load_progress():
    """기록이 있으면 (받은 쪽 수, 다음 주소), 없으면 (0, 첫 주소)."""
    if not PROGRESS_FILE.exists():
        return 0, START_URL
    progress = json.loads(PROGRESS_FILE.read_text(encoding="utf-8"))
    return progress["last_page"], progress["next_url"]


def save_progress(page, next_url):
    progress = {"last_page": page, "next_url": next_url}
    temp = PROGRESS_FILE.with_suffix(".tmp")  # 임시 파일에 먼저 쓰고
    temp.write_text(json.dumps(progress), encoding="utf-8")
    temp.replace(PROGRESS_FILE)  # 한 번에 바꿔 끼운다(반쪽 기록 없음)


def crawl(session, robots, page, url):
    """'다음' 링크를 따라 쪽을 받고 (멈춘 이유, 마지막 쪽)을 돌려준다."""
    while page < MAX_PAGES:
        if not robots.can_fetch(USER_AGENT, url):
            return "robots.txt가 막은 주소", page
        time.sleep(PAUSE)
        response = session.get(url, timeout=TIMEOUT)
        response.raise_for_status()  # 목록을 못 받으면 멈춤
        soup = BeautifulSoup(response.content, "lxml")
        cards = soup.select(CARD)
        if not cards:
            return "빈 쪽", page
        page += 1  # 받은 쪽 수
        raw_file = RAW_DIR / f"list-{page:02d}.html"
        raw_file.write_bytes(response.content)  # 받은 그대로 저장
        print(f"목록 {page}쪽: 상품 {len(cards)}개")
        next_link = soup.select_one(NEXT_LINK)
        if next_link is None:
            return "다음 링크 없음", page
        url = urljoin(response.url, next_link["href"])
        save_progress(page, url)  # 이 쪽까지 저장한 뒤에 적는다
    return f"MAX_PAGES({MAX_PAGES})에 닿음", page


def text_of(tag, selector):
    found = tag.select_one(selector)
    if found is None:
        return ""  # 못 찾으면 빈 값
    return found.get_text(strip=True)


def parse_won(text):
    """'39,000원' → 39000"""
    if re.fullmatch(r"[\d,]+원", text) is None:
        raise ValueError(f"가격 규칙 밖: {text!r}")
    return int(text[:-1].replace(",", ""))


def read_card(card):
    now = parse_won(text_of(card, ".price .now"))  # 판매가만
    original = text_of(card, ".price .original")  # 할인일 때만 있음
    score = text_of(card, ".score")  # '★ 4.3', 리뷰 0개면 없음
    reviews = text_of(card, ".review-count")  # '리뷰 48'
    return {
        "상품번호": card["data-product-id"],
        "상품명": text_of(card, ".name"),
        "판매가": now,
        "정가": parse_won(original) if original else now,
        "할인": original != "",
        "품절": card.select_one(".soldout") is not None,
        "평점": float(score.removeprefix("★ ")) if score else None,
        "리뷰수": int(reviews.removeprefix("리뷰 ")),
    }


def read_total(soup):
    """'총 115개 상품 · 등록순' → 115"""
    found = re.search(r"총 ([\d,]+)개", text_of(soup, ".total"))
    if found is None:
        return None  # 총 개수 문구가 없는 쪽
    return int(found.group(1).replace(",", ""))


def read_raw():
    """raw/의 목록 원본을 읽어 (상품 표, 페이지가 밝힌 총 개수)."""
    rows, total = [], None
    for path in sorted(RAW_DIR.glob("list-*.html")):
        soup = BeautifulSoup(path.read_bytes(), "lxml")
        if total is None:
            total = read_total(soup)
        rows += [read_card(card) for card in soup.select(CARD)]
    return pd.DataFrame(rows), total


def report(df, total, reason, page):
    print(f"멈춘 이유: {reason} / {page}쪽")
    duplicates = df.duplicated(subset=["상품번호"]).sum()
    unique = len(df) - duplicates
    prices = df["판매가"]
    print(f"모은 행 {len(df)}개, 중복 {duplicates}개, "
          f"중복을 빼면 {unique}개 (페이지 총 {total}개)")
    print("총 개수와 같은가:", unique == total)
    print(f"판매가: 최솟값 {prices.min():,}원, 최댓값 {prices.max():,}원")


def main():
    started = time.time()
    done, url = load_progress()
    RAW_DIR.mkdir(exist_ok=True)
    if done:
        print(f"이어 받기: {done}쪽까지 받은 기록이 있어 {done + 1}쪽부터")
    else:
        for old in RAW_DIR.glob("list-*.html"):  # 지난 실행의 원본
            old.unlink()
    try:
        with requests.Session() as session:
            session.headers["User-Agent"] = USER_AGENT
            robots = read_robots(session)
            reason, page = crawl(session, robots, done, url)
    except KeyboardInterrupt:  # Ctrl+C
        done, _ = load_progress()
        raise SystemExit(f"\n끊김: {done}쪽까지 저장함. "
                         "다시 실행하면 이어 받습니다")
    PROGRESS_FILE.unlink(missing_ok=True)  # 다 돌았으니 기록 지우기
    df, total = read_raw()
    if df.empty:  # 빈 CSV로 지난 결과를 덮어쓰지 않는다
        raise SystemExit(f"멈춘 이유: {reason} / 받은 상품 없음")
    report(df, total, reason, page)  # 중복은 빼기 전에 센다
    df = df.drop_duplicates(subset=["상품번호"])
    df.to_csv(CSV_PATH, index=False, encoding="utf-8-sig")
    print(f"걸린 시간: 약 {time.time() - started:.0f}초")
    print("저장:", CSV_PATH.name)


if __name__ == "__main__":
    main()
