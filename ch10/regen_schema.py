"""바뀐 목록 HTML을 LLM에 보여 주고 CSS 스키마를 다시 만들게 한다.

collect_news.py가 오늘 저장한 raw/list-1.html을 쓴다(서버에 다시
가지 않음). 결과 schema_ai.json은 사람이 건수와 표본으로 확인하기
전에는 쓰지 않는다: python ai_news.py schema_ai.json → check.py
"""
import json
import os
from pathlib import Path

from crawl4ai import JsonCssExtractionStrategy, LLMConfig
from crawl4ai.models import TokenUsage
from dotenv import load_dotenv

MODEL = "gemini/gemini-3.5-flash-lite"  # 모델 이름은 여기 한 곳
HERE = Path(__file__).parent  # 이 파일이 있는 폴더(ch10)
ENV_FILE = HERE / ".env"  # GEMINI_API_KEY=… 한 줄. 저장소에 올리지 않음
HTML_PATH = HERE / "raw" / "list-1.html"  # 오늘 받은 목록 1쪽
SCHEMA_PATH = HERE / "schema_ai.json"
QUERY = "뉴스 목록 쪽입니다. 기사마다 제목, 기사 주소, 날짜를 뽑아 주세요."
EXAMPLE = {"제목": "기사 제목", "주소": "/news/article/n001",
           "날짜": "2026-12-04 17:55"}  # 어제 news.csv와 같은 칸 이름


def main():
    load_dotenv(ENV_FILE)  # .env의 값을 환경 변수로 읽어 들임
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        raise SystemExit("GEMINI_API_KEY가 없습니다. .env를 확인하세요.")
    html = HTML_PATH.read_text(encoding="utf-8")
    usage = TokenUsage()  # LLM을 몇 번, 얼마나 썼나
    try:
        schema = JsonCssExtractionStrategy.generate_schema(
            html=html, query=QUERY,
            target_json_example=json.dumps(EXAMPLE, ensure_ascii=False),
            llm_config=LLMConfig(provider=MODEL, api_token=key),
            validate=True,  # 도구가 스스로 시험(건수는 안 봄, 실패해도 돌려줌)
            usage=usage)
    except Exception as error:  # 한도(429)·혼잡(503) 등
        raise SystemExit(f"스키마를 만들지 못했습니다: {error}"[:300])
    SCHEMA_PATH.write_text(json.dumps(schema, ensure_ascii=False,
                                      indent=2), encoding="utf-8")
    print(json.dumps(schema, ensure_ascii=False, indent=2))
    items = JsonCssExtractionStrategy(schema).extract("", html)
    print(f"이 쪽에서 뽑힌 항목: {len(items)}건 → {SCHEMA_PATH.name}")
    print(f"토큰: 입력 {usage.prompt_tokens:,} / 출력 "
          f"{usage.completion_tokens:,} ({MODEL})")


if __name__ == "__main__":
    main()
