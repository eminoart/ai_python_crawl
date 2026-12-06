"""/shop/ 목록은 CSS 스키마로 끝까지, 리뷰 글은 LLM으로 뽑는다(6장 틀)."""
import asyncio
import html
import json
import os
import time
from pathlib import Path
from typing import Literal
from urllib.parse import urljoin

import pandas as pd
from crawl4ai import (AsyncWebCrawler, BrowserConfig, CrawlerRunConfig,
                      JsonCssExtractionStrategy, LLMConfig,
                      LLMExtractionStrategy)
from dotenv import load_dotenv
from pydantic import BaseModel, Field

START_URL = "https://crawlingstudy-dd3c9.web.app/shop/list/1.html"
USER_AGENT = "my-crawler/1.0 (+https://example.com/contact)"
PAUSE = 1  # 요청 사이에 쉬는 초
LLM_PAUSE = 4  # LLM 단계 간격(초): 1초면 무료 등급 한도에 걸렸음
MAX_PAGES = 30  # 안전장치: 목록을 넘길 최대 쪽수
BATCH = 20  # LLM 한 번에 넘길 리뷰 수
MODEL = "gemini/gemini-3.5-flash-lite"  # 모델 이름은 여기 한 곳
HERE = Path(__file__).parent  # 이 파일이 있는 폴더(ch07)
ENV_FILE = HERE / ".env"  # GEMINI_API_KEY=… 한 줄. 저장소에 올리지 않음
REVIEW_PATHS = [HERE / "reviews_raw.json",  # collect_reviews.py 결과
                HERE / "data" / "reviews_sample.json"]  # 없으면 사본
CSS_PATH = HERE / "css.csv"
CSS_INFO = HERE / "css_info.json"  # 멈춘 이유·쪽 수·총 개수 문구
REVIEWS_PATH = HERE / "reviews.csv"

PAGE_SCHEMA = {  # 목록 한 쪽 = 항목 하나(상품 목록·다음 링크·총 개수)
    "name": "목록 한 쪽",
    "baseSelector": "main",
    "fields": [
        {"name": "총개수", "selector": ".total", "type": "text"},
        {"name": "다음", "selector": "a.next", "type": "attribute",
         "attribute": "href"},
        {"name": "상품", "selector": "li.product", "type": "nested_list",
         "fields": [
             {"name": "상품번호", "type": "attribute",
              "attribute": "data-product-id"},  # 카드 자신의 속성
             {"name": "상품명", "selector": ".name", "type": "text"},
             {"name": "판매가", "selector": ".price .now", "type": "text"},
             {"name": "평점", "selector": ".score", "type": "text"},
             {"name": "리뷰수", "selector": ".review-count",
              "type": "text"},
         ]},
    ],
}

COMPLAINTS = Literal["사이즈", "소재·두께", "보풀·털 빠짐", "세탁 후 변형",
                     "색상", "배송·포장", "마감·박음질", "기타"]


class Review(BaseModel):
    리뷰id: str = Field(description="리뷰 제목 자리에 적힌 번호(예: r0001)")
    감정: Literal["긍정", "부정", "섞임"] = Field(
        description="리뷰 글 전체의 감정. 좋은 점과 아쉬운 점이 함께면 섞임")
    장점: str = Field(default="",
                    description="좋다고 한 점을 짧게. 없으면 빈칸")
    단점: list[COMPLAINTS] = Field(
        default_factory=list,
        description="아쉽다고 한 점의 종류. 없으면 빈 목록")
    사이즈: Literal["작다", "크다", "맞다", "없음"] = Field(
        description="사이즈 이야기. 사이즈 언급이 없으면 없음")


INSTRUCTION = ("옷가게 상품 리뷰 묶음입니다. 리뷰마다 아래 항목을 하나씩 "
               "뽑아 주세요. 리뷰 번호는 글에 적힌 그대로 쓰고, "
               "글에 없는 내용은 채우지 마세요.")


def run_config(strategy, **options):
    """이 장 공통 설정: robots.txt 먼저 확인, 페이지마다 찍는 로그는 끔"""
    return CrawlerRunConfig(extraction_strategy=strategy,
                            check_robots_txt=True, verbose=False,
                            **options)


async def crawl_list(crawler):
    """'다음'을 따라 목록을 끝까지. (상품 행, 정보)를 돌려준다."""
    config = run_config(JsonCssExtractionStrategy(PAGE_SCHEMA))
    rows, total, url = [], None, START_URL
    for page in range(1, MAX_PAGES + 1):
        await asyncio.sleep(PAUSE)
        result = await crawler.arun(url=url, config=config)
        if not result.success:
            reason = f"못 받음({result.status_code})"
            return rows, {"멈춘이유": reason, "쪽": page - 1,
                          "총개수": total}
        found = json.loads(result.extracted_content)
        items = found[0] if found else {}
        products = items.get("상품", [])
        if not products:
            return rows, {"멈춘이유": "빈 쪽", "쪽": page - 1,
                          "총개수": total}
        total = total or items.get("총개수")
        rows += products
        print(f"목록 {page}쪽: 상품 {len(products)}개")
        if "다음" not in items:
            return rows, {"멈춘이유": "다음 링크 없음", "쪽": page,
                          "총개수": total}
        url = urljoin(result.url, items["다음"])
    return rows, {"멈춘이유": f"MAX_PAGES({MAX_PAGES})에 닿음",
                  "쪽": MAX_PAGES, "총개수": total}


def read_reviews():
    path = next(path for path in REVIEW_PATHS if path.exists())
    reviews = json.loads(path.read_text(encoding="utf-8"))
    print(f"리뷰 표본: {path.parent.name}/{path.name} {len(reviews)}건")
    return reviews


def batch_page(batch):
    """리뷰 묶음을 HTML 한 쪽으로. raw:를 붙이면 주소 대신 넘길 수 있다."""
    parts = []
    for review in batch:  # 본문의 <·& 같은 글자는 escape로 바꿔 넣음
        parts.append(f"<h2>{review['id']}</h2>"
                     f"<p>{html.escape(review['body'])}</p>")
    return "raw:<html><body>" + "".join(parts) + "</body></html>"


def batch_rows(result, batch):
    """묶음의 추출 결과를 리뷰마다 한 행으로. 실패·오류는 '오류' 칸에."""
    items, error = [], None
    if not result.success:  # 넘긴 쪽을 처리하지 못함
        error = f"{result.status_code} {result.error_message}"
    else:
        items = json.loads(result.extracted_content)
        bad = [item for item in items if item.get("error")]
        if bad:  # success가 True여도 LLM 오류가 숨어 있을 수 있다
            error = str(bad[0].get("content"))[:200]
    found = {item.get("리뷰id"): item for item in items}
    rows = []
    for review in batch:
        item = found.get(review["id"], {})
        rows.append({
            "리뷰id": review["id"],
            "상품번호": review["product_id"],
            "별점": review["rating"],  # 별점은 원본에서(AI에 넘기지 않음)
            "감정": item.get("감정"),
            "장점": item.get("장점"),
            "단점": complaints_text(item.get("단점")),
            "사이즈": item.get("사이즈"),
            "오류": error or (None if item else "AI 결과에 없음"),
        })
    return rows


def complaints_text(value):
    """['사이즈', '색상'] → '사이즈, 색상'. 목록이 아니면 따옴표째 둔다."""
    if value is None:
        return ""  # 칸이 없음 = 빈 목록(기본값)
    if not isinstance(value, list):  # join하면 '사, 이, 즈'가 된다
        return json.dumps(value, ensure_ascii=False)  # check.py가 잡게
    return ", ".join(str(name) for name in value)


def save(rows, path, name, started, calls):
    pd.DataFrame(rows).to_csv(path, index=False, encoding="utf-8-sig")
    errors = sum(1 for row in rows if row.get("오류"))
    seconds = time.time() - started
    print(f"{name}: {len(rows)}행 → {path.name} (오류 {errors}건)"
          f" / 호출 {calls}번, 약 {seconds:.0f}초")


async def run_llm(crawler):
    load_dotenv(ENV_FILE)  # .env의 값을 환경 변수로 읽어 들임
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        print("GEMINI_API_KEY가 없어 LLM 단계를 건너뜁니다.")
        print("예제의 실행 결과 파일(_output/llm/)로 검수만 따라 하세요.")
        return
    started = time.time()
    strategy = LLMExtractionStrategy(
        llm_config=LLMConfig(provider=MODEL, api_token=key),
        schema=Review.model_json_schema(),
        instruction=INSTRUCTION,
        apply_chunking=False,  # 묶음은 이미 손으로 나눴다
    )
    config = run_config(strategy)
    reviews = read_reviews()
    batches = [reviews[start:start + BATCH]
               for start in range(0, len(reviews), BATCH)]
    print(f"LLM: {len(batches)}묶음, 2분쯤 걸립니다. 멈춘 것이 아닙니다.")
    rows = []
    for batch in batches:
        await asyncio.sleep(LLM_PAUSE)
        page = batch_page(batch)  # 'raw:'로 시작하는 HTML 한 쪽
        result = await crawler.arun(url=page, config=config)
        rows += batch_rows(result, batch)
    save(rows, REVIEWS_PATH, "LLM", started, len(batches))
    usage = strategy.total_usage
    print(f"토큰(응답 {len(strategy.usages)}번): 입력 {usage.prompt_tokens:,}"
          f" / 출력 {usage.completion_tokens:,} ({MODEL})")


async def main():
    started = time.time()
    browser = BrowserConfig(user_agent=USER_AGENT, verbose=False)
    async with AsyncWebCrawler(config=browser) as crawler:
        rows, info = await crawl_list(crawler)
        print(f"멈춘 이유: {info['멈춘이유']} / {info['쪽']}쪽 "
              f"(페이지: {info['총개수']})")
        CSS_INFO.write_text(json.dumps(info, ensure_ascii=False),
                            encoding="utf-8")
        save(rows, CSS_PATH, "CSS 스키마", started, info["쪽"])
        await run_llm(crawler)


if __name__ == "__main__":
    asyncio.run(main())
