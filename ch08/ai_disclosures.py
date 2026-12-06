"""시세표는 CSS 스키마로(속도 제한 설정), 공시 본문은 LLM으로 뽑는다."""
import asyncio
import json
import os
import time
from collections import Counter
from pathlib import Path

import pandas as pd
from crawl4ai import (AsyncWebCrawler, BrowserConfig, CrawlerRunConfig,
                      JsonCssExtractionStrategy, LLMConfig,
                      LLMExtractionStrategy, MemoryAdaptiveDispatcher,
                      RateLimiter)
from dotenv import load_dotenv
from pydantic import BaseModel, Field

BASE_URL = "http://localhost:8800/stock/"
QUOTE_PAGES = 5  # 시세표 쪽수
USER_AGENT = "my-crawler/1.0 (+https://example.com/contact)"
PAUSE = 1  # 요청 사이에 쉬는 초
LLM_PAUSE = 4  # LLM 단계 간격(초): 1초면 무료 등급 한도에 걸렸음
MODEL = "gemini/gemini-3.5-flash-lite"  # 모델 이름은 여기 한 곳
HERE = Path(__file__).parent  # 이 파일이 있는 폴더(ch08)
ENV_FILE = HERE / ".env"  # GEMINI_API_KEY=… 한 줄. 저장소에 올리지 않음
RAW_DIR = HERE / "raw"  # collect_quotes.py가 거래일별로 저장한 원본
CSS_PATH = HERE / "quotes_css.csv"
LOG_PATH = HERE / "css_log.json"  # CSS 단계 요청 로그(상태 코드별)
LLM_PATH = HERE / "disclosures.csv"

QUOTE_SCHEMA = {
    "name": "시세표",
    "baseSelector": "table.quotes tbody tr",
    "fields": [
        {"name": "종목코드", "selector": "td.code", "type": "text"},
        {"name": "종목명", "selector": "td.name", "type": "text"},
        {"name": "종가", "selector": "td.price", "type": "text"},
        {"name": "등락률", "selector": "td.rate", "type": "text"},
        {"name": "거래량", "selector": "td.volume", "type": "text"},
    ],
}


class Disclosure(BaseModel):
    회사: str = Field(description="공시한 회사 이름")
    공시종류: str = Field(description="공시 제목(예: 단일판매·공급계약체결)")
    금액_원: int | None = Field(
        default=None,
        description="이 공시가 정한 금액(계약금액·발행 총액·투자금액 등)을 "
                    "원 단위 정수로. 금액이 없으면 null")
    금액_원문: str = Field(
        default="",
        description="그 금액이 원문에 적힌 글자 그대로. 없으면 빈칸")
    공시일: str = Field(description="공시를 제출한 날(YYYY-MM-DD)")


INSTRUCTION = ("공시 본문에서 아래 항목을 뽑아 주세요. "
               "글에 없는 내용은 채우지 말고 빈칸(숫자는 null)으로 두세요.")


def first_item(result):
    """추출 결과의 첫 항목. 실패·오류는 '오류' 칸에 적는다."""
    if not result.success:  # 페이지를 못 받음
        return {"오류": f"{result.status_code} {result.error_message}"}
    items = json.loads(result.extracted_content)
    errors = [item for item in items if item.get("error")]
    if errors:  # success가 True여도 LLM 오류가 숨어 있을 수 있다
        return {"오류": str(errors[0].get("content"))[:200]}
    if not items:
        return {"오류": "뽑은 항목 없음"}
    item = items[0]
    item.pop("error", None)  # LLM이 붙이는 표시(False)는 버림
    return {**item, "오류": None}


def run_config(strategy, **options):
    """이 장 공통 설정: robots.txt 먼저 확인, 페이지마다 찍는 로그는 끔"""
    return CrawlerRunConfig(extraction_strategy=strategy,
                            check_robots_txt=True, verbose=False,
                            **options)


async def crawl_quotes(crawler):
    """시세표 5쪽을 한 번에 하나씩, 1초 넘게 쉬며 받는다."""
    urls = [f"{BASE_URL}quotes?page={n}"
            for n in range(1, QUOTE_PAGES + 1)]
    dispatcher = MemoryAdaptiveDispatcher(
        max_session_permit=1,  # 동시에 여는 페이지 수
        rate_limiter=RateLimiter(base_delay=(PAUSE, PAUSE + 1)),
    )
    config = run_config(JsonCssExtractionStrategy(QUOTE_SCHEMA))
    results = await crawler.arun_many(urls, config=config,
                                      dispatcher=dispatcher)
    log = Counter(result.status_code for result in results)
    rows = []
    for result in results:
        if result.success and result.status_code == 200:
            rows += json.loads(result.extracted_content)
    return rows, log


def save(rows, path, name, started, calls):
    pd.DataFrame(rows).to_csv(path, index=False, encoding="utf-8-sig")
    errors = sum(1 for row in rows if row.get("오류"))
    seconds = time.time() - started
    print(f"{name}: {len(rows)}행 → {path.name} (오류 {errors}건)"
          f" / 호출 {calls}번, 약 {seconds:.0f}초")


async def crawl_each(crawler, files, config, pause):
    """raw/의 공시 원본을 하나씩, pause초씩 쉬며 LLM에 넘긴다."""
    rows = []
    for path in files:
        await asyncio.sleep(pause)
        html = path.read_text(encoding="utf-8")
        result = await crawler.arun(url="raw:" + html, config=config)
        doc_id = path.stem.removeprefix("disclosure-")  # 예: d022
        rows.append({"공시번호": doc_id, **first_item(result)})
    return rows


async def run_llm(crawler):
    folder = max(RAW_DIR.glob("????-??-??"), default=RAW_DIR)  # 최근 거래일
    files = sorted(folder.glob("disclosure-*.html"))
    if not files:
        print("raw/에 공시 원본이 없습니다. collect_quotes.py부터.")
        return
    load_dotenv(ENV_FILE)  # .env의 값을 환경 변수로 읽어 들임
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        print("GEMINI_API_KEY가 없어 LLM 단계를 건너뜁니다.")
        print("예제의 실행 결과 파일(_output/llm/)로 검수만 따라 하세요.")
        return
    started = time.time()
    strategy = LLMExtractionStrategy(
        llm_config=LLMConfig(provider=MODEL, api_token=key),
        schema=Disclosure.model_json_schema(),
        instruction=INSTRUCTION,
        apply_chunking=False,  # 나누면 조각을 동시에 불러 쉼이 무시됨
    )
    print(f"LLM: 공시 {len(files)}건, {LLM_PAUSE}초 간격이라 1~2분 걸립니다.")
    config = run_config(strategy)
    rows = await crawl_each(crawler, files, config, LLM_PAUSE)
    save(rows, LLM_PATH, "LLM", started, len(files))
    usage = strategy.total_usage
    print(f"토큰(응답 {len(strategy.usages)}번): 입력 {usage.prompt_tokens:,}"
          f" / 출력 {usage.completion_tokens:,} ({MODEL})")


async def main():
    started = time.time()
    browser = BrowserConfig(user_agent=USER_AGENT, verbose=False)
    async with AsyncWebCrawler(config=browser) as crawler:
        rows, log = await crawl_quotes(crawler)
        LOG_PATH.write_text(json.dumps(log), encoding="utf-8")
        print("요청 로그:", " · ".join(f"{status} {count}번"
                                    for status, count in log.items()))
        if set(log) != {200}:  # 막힌 쪽이 있으면 여기서 멈춤
            raise SystemExit("시세표를 다 받지 못했습니다. 1분 뒤 다시.")
        save(rows, CSS_PATH, "CSS 스키마", started, QUOTE_PAGES)
        await run_llm(crawler)


if __name__ == "__main__":
    asyncio.run(main())
