# ch09 LLM 기록 — 실제 실행 2026-12-06 (같은 입력 3번)

여기 있는 `.py`는 **독자 파일이 아니다**(본문에 싣지 않음). 키 없는 독자가 복사할 파일은 **`run1/jobs.csv`** 하나다.

## 실행 요약
- 실행: 코드 검증관, 2026-12-06 UTC 04:37~04:58. 5단계(LLM)·6단계 뒷부분(LLM 검수)·7단계(차트)
- 모델 `gemini/gemini-3.5-flash-lite`, 응답 `modelVersion` 90번 모두 `gemini-3.5-flash-lite`, HTTP 90번 모두 200(3 run × 상세 30건)
- 같은 입력: 세 run이 상세 30건을 다시 받았지만 `raw/posting-*.html` 30개 md5가 세 번 모두 같다(입력 토큰 66,685로 같음)
- 환경: Ubuntu 24.04 컨테이너, Python 3.13.18, crawl4ai 0.9.6, unclecode-litellm 1.81.13, 모의 서버 `python mock_server/run.py`(기본 30분)
- 실제 명령은 `python _output/llm/route_gemini.py ch09/ai_jobs.py`(이 검증 환경에서만: 프록시가 키를 헤더로 넣으므로 `?key=` 쿼리만 지움). 독자 명령은 `python ch09/ai_jobs.py`
- 차트: `KOREAN_FONT_FILE=/usr/share/fonts/truetype/nanum/NanumGothic.ttf python _output/llm/route_gemini.py ch09/chart.py`(리눅스에 없는 'AppleGothic' 이름으로 나눔고딕을 찾게 하는 래퍼)
- **차트 다시 녹화**(2026-12-06 UTC, 예제 개발자): `chart.py`를 고친 뒤(연봉 줄에 뺀 사유별 건수 · 막대 끝점을 점으로) 각 run의 `jobs.csv`로 `chart.py`만 다시 돌렸다. **LLM은 다시 부르지 않았다.** `run1~3/chart.txt`는 5행만 바뀌었고, `assets/ch09-chart-salary.png`를 새로 그렸다(`ch09-chart-skills.png`는 바이트까지 같음)

| 폴더·파일 | 내용 |
|---|---|
| `run1/` | `console.txt`(`ai_jobs.py`), `check.txt`, `chart.txt`, **`jobs.csv`(키 없는 길 파일)**, `gemini-log.jsonl`(응답·프롬프트, 키 없음), `run-info.txt` |
| `run2/`, `run3/` | `console.txt`·`check.txt`·`chart.txt`·`run-info.txt` |
| `compare.txt` | 정답표(`mock_server/jobs/data.py`) 대조. 검증관 스크립트(저장소에 없음) |
| `route_gemini.py` | 검증용 래퍼(위) |

## 세 run 차이

| | run1 | run2 | run3 |
|---|---|---|---|
| LLM 오류 행 | 1(j008, 응답 JSON 깨짐) | 0 | 0 |
| 출력 토큰 / 시간 | 4,884 / 148초 | 4,821 / 146초 | 4,815 / 147초 |
| 연봉을 원 단위로 적음(검수 '이상값') | 16건 | 16건 | 16건 |
| j029 SQL 필수 → 우대 | 있음 | 있음 | 있음 |
| 우대 → 필수(9장 결정 5) | 0 | 0 | 0 |
| 차트 연봉 | 통과 6 · 숫자 없음 7 · 검수에 걸림 16 | 7 · 7 · 16 | 7 · 7 · 16 |

본문에 쓰는 AI의 틀림은 **j029 SQL을 필수에서 우대로**(3번 중 3번, 편집장 결정 day7 #8). 연봉 단위 틀림(16건)은 차트 절에서 "검수에 걸린 16건은 그리지 않았다" 한 줄로만.

## 키 없는 길
`ai_jobs.py`를 키 없이 돌려 `raw/`·`jobs_hand.csv`·`jobs_css.csv`·`login_log.json`을 만든 뒤, `run1/jobs.csv`를 `ch09/jobs.csv`로 복사하고 `check.py`·`chart.py`를 돌린다. 모의 서버 데이터가 같아 출력은 `run1/check.txt`·`run1/chart.txt`와 글자까지 같다.

## 가짜 LLM으로 확인한 것 (실제 결과 아님)
`tests/test_ai_jobs.py`·`tests/test_check_chart.py`는 모의 서버 정답표로 만든 응답을 Crawl4AI 안쪽 함수 자리에 넣어 돌린다. 일부러 넣은 틀림 두 개(j005 Spark를 필수로, j014 월 350을 12배 안 함)는 실제 실행에서는 나오지 않았다(j005 Spark는 세 번 모두 우대, j014는 세 번 모두 4200).

## 지난 기록
2026-12-05 UTC 22:54 예제 개발자가 한 번 호출했을 때는 무료 등급 하루 요청 한도(500) 초과로 429였다. 2026-12-06 실행에서는 429 없이 90번 모두 200이었다.
