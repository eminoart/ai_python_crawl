# 9장. 채용·부동산·공공데이터 레시피: 로그인과 인증키 너머의 데이터

로컬 모의 서버의 가상 채용 사이트 '일터숲'(공고 30건, 상세는 회원만)에서 요구 기술 상위 10개와 경력 구간별 연봉 범위, 차트 두 개를 만듭니다.

## 파일

| 파일 | 하는 일 |
|---|---|
| `login_once.py` | Playwright로 창을 띄워 사람이 직접 로그인할 때까지 기다린 뒤 로그인 상태를 `auth.json`에 저장. 아이디·비밀번호는 코드에 없음 |
| `collect_jobs.py` | 완성본. `auth.json`의 쿠키로 목록 2쪽 → 상세 30건. 상세마다 로그인 확인, 풀리면 멈추고 두 줄 보고, 다시 로그인한 뒤 이어 받기 → `jobs_hand.csv` |
| `ai_jobs.py` | 6장 틀 + 로그인 상태(`BrowserConfig(storage_state=…)`). 목록은 CSS 스키마, 상세는 로그인 확인 뒤 `raw/`에 저장, 그다음 LLM으로 필수·우대 기술, 경력, 연봉 → `jobs.csv` |
| `skills_alias.csv` | 기술 이름 표기 → 통일 이름(사람이 정하는 사전). `파이썬`·`python`·`Python3` → `Python` 등 |
| `check.py` | 검수: 로그인 확인 줄, 네 숫자, 필수·우대 원문 대조, 경력 대조, 연봉 검사, 표기 통일 전후 개수 |
| `chart.py` | 검수를 통과한 값으로 요구 기술 상위 10과 경력 구간별 연봉 범위 → `chart_skills.png`, `chart_salary.png` |
| `public_api.py` | 실전 상자: 공공데이터포털 국토교통부 아파트 매매 실거래가. 키가 틀리면 403과 본문의 이유 코드 |
| `requirements.txt` | 8장과 같은 10줄 |
| `.env.example` | 키 이름만(`GEMINI_API_KEY=`, `DATA_GO_KR_KEY=`) |
| `.gitignore` | `.env`, `auth.json`과 실행하면 생기는 파일을 저장소에서 뺌 |
| `_steps/` | 본문 단계별 중간 상태. `02-no-check/collect_jobs.py`는 받은 상세가 로그인 화면인지 보지 않는 첫 시도 |
| `_output/` | 저자가 실제로 실행한 결과. 키나 구독이 없을 때 이것으로 검수를 이어 갑니다. `llm/`은 Gemini 실행 기록. 그 안의 `auto_login.py`·`route_gemini.py` 같은 `.py` 파일은 저자 검증 도구로, 따라 할 때는 쓰지 않습니다 |
| `tests/`, `requirements-test.txt`, `pytest.ini` | 저자 검증용 |

## 실행

이 저장소의 `mock_server/`를 `crawling-lab/`에 다시 덮어쓰고, `requirements.txt`·`ai_jobs.py`·`check.py`·`chart.py`·`skills_alias.csv`·`public_api.py`·`.gitignore`·`.env.example`을 `crawling-lab/ch09/`로 복사합니다. 완성본 `collect_jobs.py`는 본문 4단계에서 복사합니다.

한 창에서 `python mock_server/run.py`로 서버를 켜 두고, 다른 창에서 `crawling-lab/`의 가상환경을 켜고 실행합니다(Windows·macOS 공통).

```bash
mkdir ch09
pip install -r ch09/requirements.txt
python ch09/login_once.py
python ch09/collect_jobs.py
python ch09/ai_jobs.py
python ch09/check.py
python ch09/chart.py
python ch09/public_api.py
```

- 코드 전에 회원 약관 `http://localhost:8800/jobs/terms` 제5조(자동 수집)를 읽습니다.
- `login_once.py`가 띄운 창의 로그인 화면에 실습 계정이 적혀 있습니다. 그것을 보고 직접 넣습니다.
- 서버를 다시 켜면 모든 로그인이 풀립니다. 그때는 `login_once.py`부터 다시 합니다.
- 로그인이 도중에 풀리는 장면: 서버를 `python mock_server/run.py --session-ttl 30`으로 켜면 로그인 30초 뒤 풀립니다. 장면이 끝나면 옵션 없이 다시 켭니다(기본 30분).
- 확인: `collect_jobs.py` 마지막 줄 `로그인 확인 30번 · 풀림 0번`, `jobs_hand.csv` 30행. `collect_jobs.py`는 약 32초, `ai_jobs.py`는 LLM까지 약 3분 걸립니다.

## 준비물

- 모의 서버: 필요(`http://localhost:8800/jobs/`). 켜는 법은 [`mock_server/README.md`](../mock_server/README.md)
- 키: `ch09/.env.example`을 `ch09/.env`로 복사하고 채웁니다. 아이디·비밀번호는 적지 않습니다.
  - `GEMINI_API_KEY`: LLM 단계(없어도 됨). 6장에서 만든 키
  - `DATA_GO_KR_KEY`: 실전 상자만(없으면 읽기만). 공공데이터포털 일반 인증키(Decoding)
- 인터넷: Gemini API(LLM 단계), 공공데이터포털(실전 상자)

## 키·구독 없이 따라 하기

1. 키 없이 `python ch09/ai_jobs.py`를 실행합니다. 목록 CSS 스키마와 상세 저장(`jobs_css.csv`·`raw/`·`login_log.json`)까지 하고 LLM 단계는 건너뜁니다.
2. 저자 실행 결과를 복사합니다.

   ```powershell
   # Windows(PowerShell)
   copy <예제 폴더>\ch09\_output\llm\run1\jobs.csv ch09\jobs.csv
   ```

   ```bash
   # macOS(터미널)
   cp <예제 폴더>/ch09/_output/llm/run1/jobs.csv ch09/jobs.csv
   ```

3. `python ch09/check.py`, `python ch09/chart.py`를 실행하면 `_output/llm/run1/check.txt`·`chart.txt`와 같은 결과가 나옵니다(필수를 우대로 옮긴 SQL, 만 원을 원으로 적은 연봉 등).

## 실행하면 생기는 파일

저장소에 올리지 않습니다(`.gitignore`).

- `ch09/.env`(API 키), `ch09/auth.json`(로그인 쿠키, 비밀번호처럼 다룸)
- `ch09/progress.json`(이어 받기 기록), `ch09/raw/`(상세 원본)
- `ch09/jobs_hand.csv`, `ch09/jobs_css.csv`, `ch09/jobs.csv`, `ch09/login_log.json`
- `ch09/chart_skills.png`, `ch09/chart_salary.png`
