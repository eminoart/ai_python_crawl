"""검증용(독자 파일 아님): Crawl4AI 0.9.6 스키마 생성의 '검증'이
건수를 보지 않는다는 것을 실제 라이브러리 코드로 보인다.

LLM 응답만 가짜다. Gemini 대신, '관련 기사' 카드까지 잡는 스키마
(tests/data/trap_schema.json, 사람이 쓴 함정 흉내 — AI 결과 아님)를
돌려주게 litellm.acompletion을 바꿔 끼우고, regen_schema.py와 같은
인자(html=, query=, target_json_example=, validate=True)로
generate_schema를 부른다. LLM을 몇 번 불렀는지(= 검증 실패로 다시
물었는지)와, 같은 검증 함수(_validate_schema, 내부 함수)의 판정을
찍는다.

    python _output/llm/validate_demo.py <v2 목록 1쪽 HTML 파일>
"""
import asyncio
import json
import sys
from pathlib import Path

import litellm
from crawl4ai import JsonCssExtractionStrategy, LLMConfig
from crawl4ai.extraction_strategy import JsonElementExtractionStrategy

CH10 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(CH10))
import regen_schema  # noqa: E402

TRAP = CH10 / "tests" / "data" / "trap_schema.json"
HUMAN = CH10 / "schema.json"
calls = []


def fake_reply(schema):
    async def acompletion(**kwargs):
        calls.append(kwargs["model"])
        return litellm.ModelResponse(
            choices=[{"message": {"role": "assistant",
                                  "content": json.dumps(schema)}}],
            usage={"prompt_tokens": 0, "completion_tokens": 0,
                   "total_tokens": 0})
    return acompletion


def show_validation(name, schema, html, expected):
    result = JsonElementExtractionStrategy._validate_schema(
        schema, html, "CSS", expected_fields=expected)
    print(f"[{name}] baseSelector {schema['baseSelector']!r}")
    print(f"  success={result['success']}  "
          f"base_elements_found={result['base_elements_found']}  "
          f"field_coverage={result['field_coverage']:.0%}")
    for detail in result["field_details"]:
        print(f"  {detail['name']}: {detail['populated_count']}/"
              f"{detail['total_count']} 채움, 예 {detail['sample_value']!r}")
    print(f"  issues={result['issues']}")


def main():
    html = Path(sys.argv[1]).read_text(encoding="utf-8")
    trap = json.loads(TRAP.read_text(encoding="utf-8"))
    human = json.loads(HUMAN.read_text(encoding="utf-8"))
    expected = list(regen_schema.EXAMPLE)  # 제목·주소·날짜
    print("기대 칸(target_json_example의 키):", expected)
    show_validation("함정 흉내", trap, html, expected)
    show_validation("사람이 고친 schema.json", human, html, expected)
    litellm.acompletion = fake_reply(trap)
    schema = JsonCssExtractionStrategy.generate_schema(
        html=html, query=regen_schema.QUERY,
        target_json_example=json.dumps(regen_schema.EXAMPLE,
                                       ensure_ascii=False),
        llm_config=LLMConfig(provider=regen_schema.MODEL,
                             api_token="fake-key-for-demo"),
        validate=True)
    items = JsonCssExtractionStrategy(schema).extract("", html)
    print(f"generate_schema(validate=True): LLM 호출 {len(calls)}번, "
          f"돌려준 스키마 = 함정 흉내 그대로: {schema == trap}, "
          f"이 쪽에서 {len(items)}건")


if __name__ == "__main__":
    main()
