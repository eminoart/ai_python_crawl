# ch10 LLM 기록과 검증 도구 — 실제 실행 2026-12-06 (같은 입력 3번)

여기 있는 `.py`는 **독자 파일이 아니다**(본문에 싣지 않음). 키 없는 길에서 독자가 복사할 파일은 **`run1/schema_ai.json`**(8단계)과 **`run1/reactions.csv`**(9단계)다.

## 실행 요약
- 실행: 코드 검증관, 2026-12-06 UTC 04:50~05:00. 8단계(AI 스키마)·9단계(댓글 반응)·10단계(반응 검수)·11단계(차트, 반응 있음)
- 모델 `gemini/gemini-3.5-flash-lite`, 15번 호출(스키마 2번 × 3 + 반응 3번 × 3) 모두 HTTP 200, `modelVersion` 모두 `gemini-3.5-flash-lite`
- 같은 입력: `raw/list-1.html`(md5 `4a655513…`)·`comments.csv`(md5 `c1d5a76c…`)를 세 run이 그대로 씀
- 환경: Ubuntu 24.04 컨테이너, Python 3.13.18, crawl4ai 0.9.6, unclecode-litellm 1.81.13, 모의 서버 `python mock_server/run.py --layout v2`
- 실제 명령은 `LLM_LOG=<파일> python ch10/_output/llm/route_gemini.py ch10/regen_schema.py`(… `ai_reactions.py`). 이 검증 환경에서만 `?key=` 쿼리를 지운다. 독자 명령은 `python ch10/regen_schema.py`·`python ch10/ai_reactions.py`
- 차트: `KOREAN_FONT_FILE=/usr/share/fonts/truetype/nanum/NanumGothic.ttf python ch10/_output/llm/route_gemini.py ch10/chart.py` → `assets/ch10-chart-daily.png`

| 폴더·파일 | 내용 |
|---|---|
| `run1/` | `regen_schema.txt`, **`schema_ai.json`(키 없는 길 파일)**, `ai_news-schema_ai.txt`, `news_css-schema_ai.csv`, `check-news_css.txt`, `ai_reactions.txt`, **`reactions.csv`(키 없는 길 파일)**, `check_reactions.txt`, `compare_reactions.txt`, `chart.txt`, `regen.jsonl`·`reactions.jsonl`(응답·프롬프트, 키 없음), `run-info.txt` |
| `run2/`, `run3/` | 위 txt와 `run-info.txt`만(run3에는 `chart.txt` 없음) |

## 세 run 차이

| | run1 | run2 | run3 |
|---|---|---|---|
| 스키마 `baseSelector` | `.news-list > .card`(관련 기사까지) | 같음 | 같음 |
| 날짜 칸 | `.time` 글자 | 같음 | 같음 |
| 쪽별 건수 / 검사 | 12·12·8 / 깨짐 의심 3가지(종료 코드 1) | 같음 | 같음 |
| 스키마 토큰(입력/출력) | 13,270 / 1,075 | 13,270 / 484 | 13,270 / 1,119 |
| 반응 맞음(정답 대조) | 52/55 | 53/55 | 52/55 |
| 물음표 틀림 후보 | 1(c029, 실제 틀림) | 0 | 1(c029) |

본문의 'AI가 틀린 결과'는 실제 출력 ①(스키마가 '관련 기사'까지 잡음, 3번 중 3번)을 쓴다(편집장 결정 day7 #9, 결정 12 그대로). 반응 쪽 실제 틀림: c044 긍정→부정(3/3, 표본 첫 줄에 나옴), c042 부정→긍정(3/3, 코드·표본 모두 못 잡음), c029 질문→부정(2/3, 물음표 대조 후보).

## 키 없는 길
8단계는 키가 없으면 멈춘다. `run1/schema_ai.json`을 `ch10/schema_ai.json`으로 복사하면 `ai_news.py schema_ai.json`·`check.py --news news_css.csv`를 따라 할 수 있다(출력은 `run1/ai_news-schema_ai.txt`·`check-news_css.txt`와 같고 시각·초만 다름). 9단계는 건너뛰고 `run1/reactions.csv`를 `ch10/reactions.csv`로 복사한 뒤 `check_reactions.py`·`chart.py`(출력은 `run1/check_reactions.txt`·`chart.txt`와 같음).

## 검증 도구와 지난 기록

| 파일 | 내용 |
|---|---|
| `quota-429.txt` | 2026-12-05 UTC 22:55, `gemini/gemini-3.5-flash-lite`에 한 단어 프롬프트(10장 데이터 아님) 한 번 → **429 RESOURCE_EXHAUSTED**(무료 등급 하루 500번, "retry in 9h4m" → 약 2026-12-06 08:00 UTC). 다시 부르지 않았다 |
| `validate_demo.py` · `validate-demo.txt` | Crawl4AI 0.9.6 스키마 생성의 검증이 **건수를 보지 않는다**는 실제 라이브러리 동작. LLM 응답만 가짜(함정 흉내 스키마를 돌려줌)이고 `generate_schema(html=, query=, target_json_example=, validate=True)`와 검증 함수(`_validate_schema`, 내부 함수)는 진짜. 입력은 4단계(깨진 날)에 저장된 `raw/list-1.html` 사본. 결과: 함정 흉내 `success=True`·12건·칸 100%, 사람 스키마 `success=True`·8건, `generate_schema`는 LLM을 1번만 부르고 함정 흉내를 그대로 돌려줌. 실제 실행(2026-12-06)도 같았다: 도구가 LLM을 2번 불렀는데, 2번째 요청 글에 `baseSelector matched 12 element(s)`가 보였지만 칸 이름(영어 `title` 등)만 고치게 했다(`run1/regen.jsonl` 2번째 줄) |
| `route_gemini.py` | 8장 같은 이름 파일을 옮김. 이 검증 환경에서 Gemini 요청 주소의 `?key=`만 지우고(프록시가 헤더로 키를 넣음), `LLM_LOG=<파일>`이면 응답의 모델판·토큰·본문·프롬프트를 JSON 줄로 적음. `KOREAN_FONT_FILE`이면 차트 글꼴 이름을 이어 줌 |
| `compare_reactions.py` | `reactions.csv`를 모의 서버의 정답(`mock_server/news/data.py`의 `reaction`, 화면·API에 없음)과 대조: 행·오류 수, 다른 댓글 줄, 맞음 n/55, (정답 → AI) 짝별 개수. 실제 실행 결과는 `run1~3/compare_reactions.txt` |

`validate_demo.py`는 내부 함수 `_validate_schema`를 부른다. 원고에서 "검증이 건수를 안 본다"는 근거로는 이 기록과 `generate_schema`가 1번 만에 함정 흉내를 돌려준 줄을 쓰고, 내부 함수 이름은 본문에 쓰지 않기를 권한다(판이 바뀌면 사라질 수 있음).

## 다시 돌릴 때 (코드 검증관)
위 「실행 요약」의 명령을 1~7단계를 마친 `ch10/`(모의 서버 v2)에서 차례로: `regen_schema.py` → `ai_news.py schema_ai.json` → `check.py --news news_css.csv` → `ai_reactions.py` → `check_reactions.py` → `chart.py` → `compare_reactions.py ch10/reactions.csv`(정답 대조). 남긴 기록에 키가 없는지는 `tests/test_llm_steps.py::test_saved_runs_have_no_key`가 본다.
