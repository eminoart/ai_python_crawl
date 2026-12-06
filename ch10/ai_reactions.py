"""댓글 반응(긍정·부정·질문)을 LLM으로 고른다(Crawl4AI, 6장 틀).

collect_news.py가 저장한 comments.csv를 20개씩 묶어 넘긴다.
닉네임은 처음부터 모으지 않았으므로 LLM에도 가지 않는다.
"""
import asyncio
import html
import json
import os
import time
from pathlib import Path
from typing import Literal

import pandas as pd
from crawl4ai import (AsyncWebCrawler, BrowserConfig, CrawlerRunConfig,
                      LLMConfig, LLMExtractionStrategy)
from dotenv import load_dotenv
from pydantic import BaseModel, Field

USER_AGENT = "my-crawler/1.0 (+https://example.com/contact)"
LLM_PAUSE = 4  # LLM 호출 간격(초): 1초면 무료 등급 한도에 걸렸음
BATCH = 20  # LLM 한 번에 넘길 댓글 수
MODEL = "gemini/gemini-3.5-flash-lite"  # 모델 이름은 여기 한 곳
HERE = Path(__file__).parent  # 이 파일이 있는 폴더(ch10)
ENV_FILE = HERE / ".env"  # GEMINI_API_KEY=… 한 줄. 저장소에 올리지 않음
COMMENTS_PATH = HERE / "comments.csv"
REACTIONS_PATH = HERE / "reactions.csv"


class Reaction(BaseModel):
    댓글id: str = Field(description="댓글 제목 자리에 적힌 번호(예: c001)")
    반응: Literal["긍정", "부정", "질문"] = Field(
        description="기사 속 제품·회사에 대한 댓글의 반응. "
                    "질문은 답을 구하는 물음만. 반어로 묻는 글"
                    "('이게 최선인가요?')은 뜻대로 긍정·부정")


INSTRUCTION = ("생활용품 기사에 달린 댓글 묶음입니다. 댓글마다 반응을 "
               "하나씩 골라 주세요. 댓글 번호는 글에 적힌 그대로 쓰세요.")


def batch_page(batch):
    """댓글 묶음을 HTML 한 쪽으로. raw:를 붙이면 주소 대신 넘길 수 있다."""
    parts = [f"<h2>{row['댓글id']}</h2><p>{html.escape(row['글'])}</p>"
             for row in batch]
    return "raw:<html><body>" + "".join(parts) + "</body></html>"


def batch_rows(result, batch):
    """묶음의 결과를 댓글마다 한 행으로. 실패·오류는 '오류' 칸에."""
    items, error = [], None
    if not result.success:  # 넘긴 쪽을 처리하지 못함
        error = f"{result.status_code} {result.error_message}"
    else:
        items = json.loads(result.extracted_content)
        bad = [item for item in items if item.get("error")]
        if bad:  # success가 True여도 LLM 오류가 숨어 있을 수 있다
            error = str(bad[0].get("content"))[:200]
    found = {item.get("댓글id"): item for item in items}
    rows = []
    for row in batch:
        item = found.get(row["댓글id"], {})
        rows.append({"기사id": row["기사id"], "댓글id": row["댓글id"],
                     "반응": item.get("반응"),
                     "오류": error or (None if item else "AI 결과에 없음")})
    return rows


async def classify(crawler, comments, strategy):
    config = CrawlerRunConfig(extraction_strategy=strategy, verbose=False)
    batches = [comments[start:start + BATCH]
               for start in range(0, len(comments), BATCH)]
    print(f"LLM: 댓글 {len(comments)}개를 {len(batches)}묶음으로, "
          f"{LLM_PAUSE}초 간격")
    rows = []
    for batch in batches:
        await asyncio.sleep(LLM_PAUSE)
        result = await crawler.arun(url=batch_page(batch), config=config)
        rows += batch_rows(result, batch)
    return rows, len(batches)


async def main():
    load_dotenv(ENV_FILE)  # .env의 값을 환경 변수로 읽어 들임
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        print("GEMINI_API_KEY가 없어 LLM 단계를 건너뜁니다.")
        print("예제의 실행 결과 파일(_output/llm/)로 검수만 따라 하세요.")
        return
    started = time.time()
    comments = pd.read_csv(COMMENTS_PATH, encoding="utf-8-sig", dtype=str,
                           keep_default_na=False).to_dict("records")
    strategy = LLMExtractionStrategy(
        llm_config=LLMConfig(provider=MODEL, api_token=key),
        schema=Reaction.model_json_schema(),
        instruction=INSTRUCTION,
        apply_chunking=False,  # 묶음은 이미 손으로 나눴다
    )
    browser = BrowserConfig(user_agent=USER_AGENT, verbose=False)
    async with AsyncWebCrawler(config=browser) as crawler:
        rows, calls = await classify(crawler, comments, strategy)
    pd.DataFrame(rows).to_csv(REACTIONS_PATH, index=False,
                              encoding="utf-8-sig")
    errors = sum(1 for row in rows if row["오류"])
    seconds = time.time() - started
    print(f"LLM: {len(rows)}행 → {REACTIONS_PATH.name} (오류 {errors}건)"
          f" / 호출 {calls}번, 약 {seconds:.0f}초")
    usage = strategy.total_usage
    print(f"토큰(응답 {len(strategy.usages)}번): 입력 {usage.prompt_tokens:,}"
          f" / 출력 {usage.completion_tokens:,} ({MODEL})")


if __name__ == "__main__":
    asyncio.run(main())
