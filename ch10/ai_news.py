"""목록을 Crawl4AI CSS 스키마로 끝까지 모은다(키 없이).

    python ai_news.py                  schema.json(사람이 고친 스키마)
    python ai_news.py schema_ai.json   AI가 다시 만든 스키마로
스키마 파일은 ch10 폴더 기준. --base-url은 collect_news.py와 같다.
쪽 넘기기와 목록 머리는 collect_news.py의 셀렉터를 그대로 쓴다.
"""
import argparse
import asyncio
import json
import time
from collections import Counter
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin

import pandas as pd
from bs4 import BeautifulSoup
from crawl4ai import (AsyncWebCrawler, BrowserConfig, CrawlerRunConfig,
                      JsonCssExtractionStrategy)

from collect_news import BASE_URL, SELECTORS, clean_date, log_text, read

USER_AGENT = "my-crawler/1.0 (+https://example.com/contact)"
PAUSE = 1  # 요청 사이에 쉬는 초
MAX_PAGES = 10  # 안전장치: 목록을 넘길 최대 쪽수
HERE = Path(__file__).parent  # 이 파일이 있는 폴더(ch10)
SCHEMA_PATH = HERE / "schema.json"
CSS_PATH = HERE / "news_css.csv"
LOG_PATH = HERE / "news_css_log.json"  # check.py가 읽는 짝 파일
FIRST = ["기사id", "제목", "날짜", "주소"]  # 앞에 둘 칸


def run_config(strategy):
    """이 장 공통 설정: robots.txt 먼저 확인, 페이지마다 찍는 로그는 끔"""
    return CrawlerRunConfig(extraction_strategy=strategy,
                            check_robots_txt=True, verbose=False)


def tidy(item, page_url):
    """주소는 전체 주소로, 날짜는 '2026-12-04 17:55' 모양으로."""
    if item.get("주소"):
        item["주소"] = urljoin(page_url, item["주소"])
    if item.get("날짜"):
        item["날짜"] = clean_date(item["날짜"])
    return item


async def crawl_list(crawler, schema, url, log):
    """'다음'을 따라 목록을 끝까지. (기사 행, 목록 머리 글자)."""
    config = run_config(JsonCssExtractionStrategy(schema))
    rows, total = [], ""
    for page in range(1, MAX_PAGES + 1):
        await asyncio.sleep(PAUSE)
        result = await crawler.arun(url=url, config=config)
        status = result.status_code or "연결 실패"  # 응답이 없으면 None
        log[status] += 1
        if not result.success or status != 200:  # 저장하지 않고 멈춤
            print("요청 로그:", log_text(log))
            raise SystemExit(f"멈춤: {status} {url}")
        items = json.loads(result.extracted_content)
        rows += [tidy(item, result.url) for item in items]
        print(f"목록 {page}쪽: {len(items)}건")
        soup = BeautifulSoup(result.html, "lxml")
        total = total or read(soup, SELECTORS["전체건수"])
        next_link = soup.select_one(SELECTORS["다음"])
        if next_link is None:
            break
        url = urljoin(result.url, next_link["href"])
    return rows, total


def save(rows, log, total):
    df = pd.DataFrame(rows)
    order = [name for name in FIRST if name in df]
    df = df[order + [name for name in df if name not in order]]
    df.to_csv(CSS_PATH, index=False, encoding="utf-8-sig")
    record = {"실행시각": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
              "상태코드": {str(code): n for code, n in log.items()},
              "전체건수": total}
    LOG_PATH.write_text(json.dumps(record, ensure_ascii=False),
                        encoding="utf-8")


async def main():
    parser = argparse.ArgumentParser(description="목록을 CSS 스키마로")
    parser.add_argument("schema", nargs="?", default=SCHEMA_PATH.name,
                        help="스키마 파일(ch10 폴더 기준)")
    parser.add_argument("--base-url", default=BASE_URL, help="서버 주소")
    args = parser.parse_args()
    for old in (CSS_PATH, LOG_PATH):  # 어디서 멈추든 지난 결과가
        old.unlink(missing_ok=True)  # 다시 검사되지 않게 먼저 지움
    path = HERE / args.schema  # 절대 경로면 그대로
    if not path.exists():
        parser.error(f"{args.schema} 파일이 없습니다(ch10 폴더 기준).")
    started = time.time()
    schema = json.loads(path.read_text(encoding="utf-8"))
    print(f"스키마: {path.name} (기준 셀렉터 {schema['baseSelector']})")
    log = Counter()  # 상태 코드별 횟수
    browser = BrowserConfig(user_agent=USER_AGENT, verbose=False)
    async with AsyncWebCrawler(config=browser) as crawler:
        start = urljoin(args.base_url, "/news/")
        rows, total = await crawl_list(crawler, schema, start, log)
    print("요청 로그:", log_text(log))
    save(rows, log, total)
    seconds = time.time() - started
    print(f"{CSS_PATH.name} {len(rows)}행 저장 (약 {seconds:.0f}초)")


if __name__ == "__main__":
    asyncio.run(main())
