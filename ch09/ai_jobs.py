"""일터숲 목록은 CSS 스키마로, 상세는 로그인 상태로 받아 LLM으로 뽑는다."""
import asyncio
import json
import os
import time
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Literal

import pandas as pd
from bs4 import BeautifulSoup
from crawl4ai import (AsyncWebCrawler, BrowserConfig, CrawlerRunConfig,
                      JsonCssExtractionStrategy, LLMConfig,
                      LLMExtractionStrategy, MemoryAdaptiveDispatcher,
                      RateLimiter)
from dotenv import load_dotenv
from pydantic import BaseModel, Field

BASE_URL = "http://localhost:8800/jobs/"
LIST_PAGES = 2  # 목록 쪽수
USER_AGENT = "my-crawler/1.0 (+https://example.com/contact)"
PAUSE = 1  # 요청 사이에 쉬는 초(약관 제5조: 1초 이상)
LLM_PAUSE = 4  # LLM 단계 간격(초): 1초면 무료 등급 한도에 걸렸음
MODEL = "gemini/gemini-3.5-flash-lite"  # 모델 이름은 여기 한 곳
LOGGED_IN = "form.login-state span.user"  # 로그인한 사람에게만 보임
HERE = Path(__file__).parent  # 이 파일이 있는 폴더(ch09)
ENV_FILE = HERE / ".env"  # GEMINI_API_KEY=… 한 줄. 저장소에 올리지 않음
AUTH_FILE = HERE / "auth.json"  # login_once.py가 저장한 로그인 상태
RAW_DIR = HERE / "raw"  # 받은 상세 원본(LLM 입력, 검수 때 원문)
CSS_PATH = HERE / "jobs_css.csv"
LOG_PATH = HERE / "login_log.json"  # 로그인 확인 기록
LLM_PATH = HERE / "jobs.csv"

LIST_SCHEMA = {
    "name": "공고 목록",
    "baseSelector": "li.job[data-job-id]",
    "fields": [
        {"name": "공고번호", "type": "attribute",
         "attribute": "data-job-id"},  # 카드 자신의 속성
        {"name": "제목", "selector": "a.title", "type": "text"},
        {"name": "회사", "selector": ".company", "type": "text"},
        {"name": "경력", "selector": ".career", "type": "text"},
        {"name": "마감", "selector": ".deadline", "type": "text"},
    ],
}


class Posting(BaseModel):
    필수_기술: list[str] = Field(
        default_factory=list,
        description="반드시 갖춰야 한다고 적힌 기술 이름(공고 표기 그대로)."
                    " 없으면 빈 목록")
    우대_기술: list[str] = Field(
        default_factory=list,
        description="있으면 우대한다고 적힌 기술 이름(공고 표기 그대로)."
                    " 없으면 빈 목록")
    경력_최소: int | None = Field(
        default=None, description="요구 경력의 최소 연수. 신입이면 0")
    경력_최대: int | None = Field(
        default=None, description="요구 경력의 최대 연수. 상한이 없으면 null")
    연봉_원문: str = Field(
        default="", description="급여가 원문에 적힌 글자 그대로")
    연봉_기간: Literal["연", "월", "없음"] = Field(
        description="급여를 연 단위로 적었으면 연, 월 단위면 월, "
                    "숫자가 없으면 없음")
    연봉_최소: int | None = Field(
        default=None,
        description="1년 기준 최소 급여, 만 원 단위 정수"
                    "(월 단위면 12를 곱함). 숫자가 없으면 null")
    연봉_최대: int | None = Field(
        default=None,
        description="1년 기준 최대 급여, 만 원 단위 정수"
                    "(월 단위면 12를 곱함). 상한이 없으면 null")


INSTRUCTION = ("채용 공고 본문에서 아래 항목을 뽑아 주세요. "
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


def names_text(value):
    """['SQL', 'Python'] → 'SQL, Python'. 목록이 아니면 따옴표째 둔다."""
    if value is None:
        return ""
    if not isinstance(value, list):  # join하면 글자마다 쪼개진다
        return json.dumps(value, ensure_ascii=False)  # check.py가 잡게
    return ", ".join(str(name) for name in value)


def run_config(strategy, **options):
    """이 장 공통 설정: robots.txt 먼저 확인, 페이지마다 찍는 로그는 끔"""
    return CrawlerRunConfig(extraction_strategy=strategy,
                            check_robots_txt=True, verbose=False,
                            **options)


async def crawl_list(crawler):
    """공개 목록 2쪽을 한 번에 하나씩, 1초 넘게 쉬며 받는다."""
    urls = [f"{BASE_URL}?page={n}" for n in range(1, LIST_PAGES + 1)]
    dispatcher = MemoryAdaptiveDispatcher(
        max_session_permit=1,  # 동시에 여는 페이지 수
        rate_limiter=RateLimiter(base_delay=(PAUSE, PAUSE + 1)),
    )
    config = run_config(JsonCssExtractionStrategy(LIST_SCHEMA))
    results = await crawler.arun_many(urls, config=config,
                                      dispatcher=dispatcher)
    rows = []
    for result in results:
        if not result.success:
            raise SystemExit(f"목록을 받지 못했습니다: {result.status_code}")
        rows += json.loads(result.extracted_content)
    return sorted(rows, key=lambda row: row["공고번호"], reverse=True)


def report_stop(done, total, result):
    when = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"멈춤: 상세 {done}/{total} 받음 "
          "(login_once.py로 다시 로그인한 뒤 처음부터)")
    print(f"이유: 로그인이 풀림 · {when} · {result.redirected_url}")


async def fetch_details(crawler, ids, log):
    """상세를 하나씩 받아 raw/에 둔다. 로그인이 풀렸으면 False."""
    RAW_DIR.mkdir(exist_ok=True)
    config = run_config(None)
    for done, job_id in enumerate(ids):
        await asyncio.sleep(PAUSE)
        url = f"{BASE_URL}posting/{job_id}"
        result = await crawler.arun(url=url, config=config)
        if not result.success:  # 429·403 등
            raise SystemExit(f"상세를 받지 못했습니다: {result.status_code}")
        soup = BeautifulSoup(result.html, "lxml")
        log["로그인 확인"] += 1
        if soup.select_one(LOGGED_IN) is None:  # 로그인 화면이 왔다
            log["풀림"] += 1
            report_stop(done, len(ids), result)
            return False
        path = RAW_DIR / f"posting-{job_id}.html"
        path.write_text(result.html, encoding="utf-8")
    return True


def save(rows, path, name, started, calls):
    pd.DataFrame(rows).to_csv(path, index=False, encoding="utf-8-sig")
    errors = sum(1 for row in rows if row.get("오류"))
    seconds = time.time() - started
    print(f"{name}: {len(rows)}행 → {path.name} (오류 {errors}건)"
          f" / 호출 {calls}번, 약 {seconds:.0f}초")


async def crawl_each(crawler, ids, config, pause):
    """raw/의 상세 원본을 하나씩, pause초씩 쉬며 LLM에 넘긴다."""
    rows = []
    for job_id in ids:
        await asyncio.sleep(pause)
        html = (RAW_DIR / f"posting-{job_id}.html").read_text(
            encoding="utf-8")
        result = await crawler.arun(url="raw:" + html, config=config)
        item = first_item(result)
        for name in ["필수_기술", "우대_기술"]:
            if name in item:
                item[name] = names_text(item[name])
        rows.append({"공고번호": job_id, **item})
    return rows


async def run_llm(crawler, ids):
    load_dotenv(ENV_FILE)  # .env의 값을 환경 변수로 읽어 들임
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        print("GEMINI_API_KEY가 없어 LLM 단계를 건너뜁니다.")
        print("예제의 실행 결과 파일(_output/llm/)로 검수만 따라 하세요.")
        return
    started = time.time()
    strategy = LLMExtractionStrategy(
        llm_config=LLMConfig(provider=MODEL, api_token=key),
        schema=Posting.model_json_schema(),
        instruction=INSTRUCTION,
        apply_chunking=False,  # 나누면 조각을 동시에 불러 쉼이 무시됨
    )
    print(f"LLM: 공고 {len(ids)}건, {LLM_PAUSE}초 간격이라 2~3분 걸립니다.")
    # 본문 칸만 넘김. 이 셀렉터가 없는 쪽이면 쪽 전체가 넘어간다
    config = run_config(strategy, css_selector="section.description")
    rows = await crawl_each(crawler, sorted(ids), config, LLM_PAUSE)
    save(rows, LLM_PATH, "LLM", started, len(ids))
    usage = strategy.total_usage
    print(f"토큰(응답 {len(strategy.usages)}번): 입력 {usage.prompt_tokens:,}"
          f" / 출력 {usage.completion_tokens:,} ({MODEL})")


async def main():
    if not AUTH_FILE.exists():  # 로그인 상태 파일이 없으면 시작하지 않음
        raise SystemExit("auth.json이 없습니다. login_once.py를 먼저 실행하세요.")
    started = time.time()
    browser = BrowserConfig(storage_state=str(AUTH_FILE),  # 로그인 상태
                            user_agent=USER_AGENT, verbose=False)
    log = Counter({"로그인 확인": 0, "풀림": 0})
    async with AsyncWebCrawler(config=browser) as crawler:
        rows = await crawl_list(crawler)
        save(rows, CSS_PATH, "CSS 스키마", started, LIST_PAGES)
        ids = [row["공고번호"] for row in rows]
        finished = await fetch_details(crawler, ids, log)
        LOG_PATH.write_text(json.dumps(log, ensure_ascii=False),
                            encoding="utf-8")
        print(f"로그인 확인 {log['로그인 확인']}번 · 풀림 {log['풀림']}번")
        if not finished:
            raise SystemExit(1)  # 멈춤을 실패(종료 코드 1)로 알림
        await run_llm(crawler, ids)


if __name__ == "__main__":
    asyncio.run(main())
