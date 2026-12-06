"""/03/ 분양 단지 24곳을 CSS 스키마로 먼저, 소개 글은 LLM으로 뽑는다."""
import asyncio
import json
import os
import time
from pathlib import Path
from urllib.parse import urljoin

import pandas as pd
from crawl4ai import (AsyncWebCrawler, BrowserConfig, CrawlerRunConfig,
                      JsonCssExtractionStrategy, LLMConfig,
                      LLMExtractionStrategy)
from dotenv import load_dotenv
from pydantic import BaseModel, Field

BASE_URL = "https://crawlingstudy-dd3c9.web.app/03/"
LIST_PAGES = ["index.html", "page2.html", "page3.html"]  # 목록 3쪽
USER_AGENT = "my-crawler/1.0 (+https://example.com/contact)"
PAUSE = 1  # 요청 사이에 쉬는 초
LLM_PAUSE = 4  # LLM 단계 간격(초): 1초면 무료 등급 한도에 걸렸음
MODEL = "gemini/gemini-3.5-flash-lite"  # 모델 이름은 여기 한 곳
WAIT_FOR = "css:.remaining:not(:empty)"  # 잔여 세대가 채워질 때까지
HERE = Path(__file__).parent  # 이 파일이 있는 폴더(ch06)
ENV_FILE = HERE / ".env"  # GEMINI_API_KEY=… 한 줄. 저장소에 올리지 않음
CSS_PATH = HERE / "css.csv"
LLM_PATH = HERE / "llm.csv"

LINK_SCHEMA = {
    "name": "단지 링크",
    "baseSelector": ".apt-list li.apt",
    "fields": [
        {"name": "링크", "selector": "a", "type": "attribute",
         "attribute": "href"},
    ],
}
DETAIL_SCHEMA = {
    "name": "분양 단지",
    "baseSelector": "article.apt-detail",
    "fields": [
        {"name": "단지명", "selector": ".name", "type": "text"},
        {"name": "분양가", "selector": ".price", "type": "text"},
        {"name": "세대수", "selector": ".households", "type": "text"},
        {"name": "입주", "selector": ".move-in", "type": "text"},
        {"name": "잔여세대", "selector": ".remaining", "type": "text"},
        {"name": "소개", "selector": ".intro p", "type": "text"},
    ],
}


class Intro(BaseModel):
    역: str = Field(
        default="",
        description="소개 글에 나온 가장 가까운 역 이름. 없으면 빈칸")
    교통: str = Field(
        default="",
        description="역까지 가는 방법. 글에 적힌 말 그대로"
                    "(예: 걸어서, 버스). 없으면 빈칸")
    분: int | None = Field(
        default=None,
        description="역까지 걸리는 시간(분). 없으면 null")
    학교: str = Field(
        default="",
        description="소개 글에 이름이 나온 학교. 여럿이면 쉼표로. 없으면 빈칸")
    시설: str = Field(
        default="",
        description="단지 안에 있는 시설. 여럿이면 쉼표로. 없으면 빈칸")


INSTRUCTION = ("분양 단지 소개 글에서 아래 항목을 뽑아 주세요. "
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


async def crawl_each(crawler, urls, config, pause):
    """주소를 하나씩, pause초씩 쉬며 받아 페이지마다 한 행을 만든다."""
    rows = []
    for url in urls:
        await asyncio.sleep(pause)
        result = await crawler.arun(url=url, config=config)
        code = url.split("/")[-1].removesuffix(".html")  # 예: a01
        rows.append({"단지코드": code, **first_item(result)})
    return rows


async def find_detail_urls(crawler):
    """목록 3쪽에서 상세 페이지 주소를 모은다."""
    config = run_config(JsonCssExtractionStrategy(LINK_SCHEMA))
    links = []
    for page in LIST_PAGES:
        await asyncio.sleep(PAUSE)
        result = await crawler.arun(url=BASE_URL + page, config=config)
        if not result.success:
            raise SystemExit(f"목록을 못 받음: {result.error_message}")
        items = json.loads(result.extracted_content)
        links += [urljoin(result.url, item["링크"]) for item in items]
    urls = list(dict.fromkeys(links))  # 순서를 지키며 중복 빼기(3장)
    print(f"상세 링크 {len(links)}개, 중복을 빼면 {len(urls)}곳")
    return urls


def save(rows, path, name, started, calls):
    pd.DataFrame(rows).to_csv(path, index=False, encoding="utf-8-sig")
    errors = sum(1 for row in rows if row["오류"])
    seconds = time.time() - started
    print(f"{name}: {len(rows)}행 → {path.name} (오류 {errors}건)"
          f" / 호출 {calls}번, 약 {seconds:.0f}초")


async def run_llm(crawler, urls):
    load_dotenv(ENV_FILE)  # .env의 값을 환경 변수로 읽어 들임
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        print("GEMINI_API_KEY가 없어 LLM 단계를 건너뜁니다.")
        print("예제의 실행 결과 파일(_output/llm/)로 검수만 따라 하세요.")
        return
    started = time.time()
    strategy = LLMExtractionStrategy(
        llm_config=LLMConfig(provider=MODEL, api_token=key),
        schema=Intro.model_json_schema(),
        instruction=INSTRUCTION,
    )
    print(f"LLM: {LLM_PAUSE}초 간격이라 2~3분 걸립니다.")
    config = run_config(strategy)
    rows = await crawl_each(crawler, urls, config, LLM_PAUSE)
    save(rows, LLM_PATH, "LLM", started, len(urls))
    usage = strategy.total_usage
    print(f"토큰(응답 {len(strategy.usages)}번): 입력 {usage.prompt_tokens:,}"
          f" / 출력 {usage.completion_tokens:,} ({MODEL})")


async def main():
    started = time.time()
    browser = BrowserConfig(user_agent=USER_AGENT, verbose=False)
    async with AsyncWebCrawler(config=browser) as crawler:
        urls = await find_detail_urls(crawler)
        print("1초 간격이라 30초쯤 걸립니다. 멈춘 것이 아닙니다.")
        strategy = JsonCssExtractionStrategy(DETAIL_SCHEMA)
        config = run_config(strategy, wait_for=WAIT_FOR)
        rows = await crawl_each(crawler, urls, config, PAUSE)
        calls = len(LIST_PAGES) + len(urls)  # 페이지 요청 수
        save(rows, CSS_PATH, "CSS 스키마", started, calls)
        await run_llm(crawler, urls)


if __name__ == "__main__":
    asyncio.run(main())
