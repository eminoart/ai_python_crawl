# 8장. 금융 레시피: 주가·공시, 403·429를 만났을 때

로컬 모의 서버의 가상 시세 사이트 '시세나루'(150종목, 기준일 2026-12-04)에서 거래량 상위 10종목 차트와 금액을 검수한 공시 표를 만듭니다.

## 파일

| 파일 | 하는 일 |
|---|---|
| `first_try.py` | 일부러 만든 첫 시도에 요청 로그를 더한 판: 간격 없이 150개 상세를 받아 상태 코드별 횟수와 빈 행 수를 셈 |
| `collect_quotes.py` | 완성본. 시세표 5쪽 → 거래량 상위 10 상세 → 공시 11건. 1초 간격, `Retry-After`를 따르는 재시도, 멈추면 `멈춤:`·`이유:` 두 줄, 상태 코드별 요청 로그, 거래일 폴더 `raw/<거래일>/`에 원본 저장 → `quotes.csv` |
| `collect_async.py` | 같은 일을 `asyncio`·`httpx`로 동시에. 인자 `order`(순서대로)·`nogap`(간격 없이)·없음(동시에, 한도 아래로) → `quotes_async.csv` |
| `openapi_quotes.py` | 가상 OpenAPI로 150종목을 받아 화면 수집과 종가·거래량·거래대금 대조(화면은 백만 원, API는 원) |
| `dart_list.py` | 실전 상자: OpenDART 공시검색 최근 7일 5건. 상태 코드가 아니라 본문 `status`로 성공을 판단 |
| `ai_disclosures.py` | 6장 틀. 시세표 5쪽을 CSS 스키마로(한 번에 한 쪽, 1~2초 쉼) → `quotes_css.csv`, 저장한 공시 원본 11건을 LLM으로(금액_원·금액_원문 등) → `disclosures.csv` |
| `check.py` | 검수: 네 숫자(일치·불일치·빈칸·LLM 오류) + 금액 원문 대조(원문 표기를 코드로 원 단위로 바꿔 AI 값과 비교) |
| `chart.py` | 검수 통과 행으로 거래량 상위 10 가로 막대, 공시가 있는 종목 표시 → `chart.png` |
| `requirements.txt` | 6장 8줄 + `matplotlib` + `httpx` = 10줄 |
| `.env.example` | 키 이름만(`STOCK_API_KEY=`, `GEMINI_API_KEY=`, `DART_API_KEY=`) |
| `.gitignore` | `.env`와 실행하면 생기는 파일을 저장소에서 뺌 |
| `_steps/` | 본문 단계별 중간 상태. `01-no-delay/`는 간격 없이 상태 코드도 보지 않는 첫 시도, `03-pause/`는 1초 간격을 넣은 판(선택) |
| `_output/` | 저자가 실제로 실행한 결과. 키나 구독이 없을 때 이것으로 검수를 이어 갑니다. `llm/`은 Gemini 실행 기록. 그 안의 `route_gemini.py` 같은 `.py` 파일은 저자 검증 도구로, 따라 할 때는 쓰지 않습니다 |
| `tests/`, `requirements-test.txt`, `pytest.ini` | 저자 검증용 |

## 실행

이 저장소의 `mock_server/`를 `crawling-lab/`에 폴더째 복사하고, `collect_quotes.py`·`collect_async.py`·`ai_disclosures.py`·`check.py`·`.gitignore`·`.env.example`을 `crawling-lab/ch08/`로 복사합니다. 나머지는 본문대로 만듭니다.

한 창에서 `crawling-lab/`의 가상환경을 켜고 `python mock_server/run.py`로 서버를 켭니다(창은 켜 둠). 다른 창에서 `crawling-lab/`의 가상환경을 켜고 실행합니다(Windows·macOS 공통).

```bash
mkdir ch08
pip install -r ch08/requirements.txt
python ch08/first_try.py
python ch08/collect_quotes.py
python ch08/collect_async.py order
python ch08/collect_async.py nogap
python ch08/collect_async.py
python ch08/openapi_quotes.py
python ch08/dart_list.py
python ch08/ai_disclosures.py
python ch08/check.py
python ch08/chart.py
```

- 첫 시도 뒤에는 403이 60초 동안 이어집니다. 서버 창에서 Ctrl+C → `python mock_server/run.py`로 다시 켜거나 1분 기다린 뒤 다음 명령을 돌립니다. `collect_async.py nogap` 뒤에도 같습니다.
- 느린 서버 비교: 서버를 `python mock_server/run.py --slow 1.5`로 켜고 `collect_async.py order`와 `collect_async.py`를 견줍니다.
- 확인: `collect_quotes.py`에서 `요청 로그: 200 26번`이 행 수 줄보다 먼저 나오면 됩니다(약 26초. 같은 거래일에 다시 돌리면 `raw/<거래일>/`에 있는 것은 요청하지 않아 약 1초). `check.py`는 `일치 40 · 불일치 0 · 빈칸 0 · LLM 오류 N건`.
- Crawl4AI의 영어 안내(Cloud·'Blocked?')를 끄려면 실행 전에 Windows `$env:CRAWL4AI_NO_CLOUD_NOTICE="1"`, macOS `export CRAWL4AI_NO_CLOUD_NOTICE=1`. `.env`로는 꺼지지 않습니다.

## 준비물

- 모의 서버: 필요(`http://localhost:8800/stock/`). 켜는 법은 [`mock_server/README.md`](../mock_server/README.md)
- 키: `ch08/.env.example`을 `ch08/.env`로 복사하고 채웁니다.
  - `STOCK_API_KEY`: 가상 OpenAPI 실습 키. 값은 `http://localhost:8800/stock/openapi/` 화면에 있습니다.
  - `GEMINI_API_KEY`: LLM 단계(없어도 됨). 6장에서 만든 키
  - `DART_API_KEY`: 실전 상자만(없으면 읽기만). 금융감독원 OpenDART에서 발급
- 인터넷: Gemini API(LLM 단계), OpenDART(실전 상자)

## 키·구독 없이 따라 하기

1. `collect_quotes.py`로 공시 원본을 저장한 뒤, 키 없이 `python ch08/ai_disclosures.py`를 실행합니다. CSS 단계(`quotes_css.csv`·`css_log.json`)까지 하고 LLM 단계는 건너뜁니다.
2. 저자 실행 결과를 복사합니다.

   ```powershell
   # Windows(PowerShell)
   copy <예제 폴더>\ch08\_output\llm\run1\disclosures.csv ch08\disclosures.csv
   ```

   ```bash
   # macOS(터미널)
   cp <예제 폴더>/ch08/_output/llm/run1/disclosures.csv ch08/disclosures.csv
   ```

3. `python ch08/check.py`를 실행하면 `_output/check.txt`와 같은 결과가 나옵니다(원문에 없는 금액 표기 1건). 이어 `python ch08/chart.py`.

503 오류 행을 보려면 `run1` 대신 `run3/disclosures.csv`를 복사합니다(`_output/check-run3.txt`).

## 실행하면 생기는 파일

저장소에 올리지 않습니다(`.gitignore`).

- `ch08/.env`(API 키)
- `ch08/quotes_all.csv`, `ch08/quotes.csv`, `ch08/quotes_async.csv`(하나라도 못 받으면 쓰지 않음)
- `ch08/raw/<거래일>/`: 원본 HTML. 다음 거래일에는 새 폴더가 생기고 전날 폴더는 남습니다.
- `ch08/quotes_css.csv`, `ch08/css_log.json`, `ch08/disclosures.csv`, `ch08/chart.png`
