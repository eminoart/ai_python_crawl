# 6장. AI에게 넘기기: Crawl4AI로 뽑고 사람이 검수하기

`ai_extract.py`는 연습 사이트 /03/ 분양 단지 24곳의 칸 값을 CSS 스키마로, 소개 글 속 역·학교를 대규모 언어 모델(LLM)로 뽑습니다. `check.py`는 이를 4장 표와 맞춰 보고, `crawl_template.py`는 2부 공통 틀입니다.

## 파일

| 파일 | 하는 일 |
|---|---|
| `crawl_template.py` | 2부 공통 틀: Crawl4AI로 주소 하나를 받아 마크다운으로 봄. robots.txt 확인을 켜 둠 |
| `ai_extract.py` | 완성본. 목록 3쪽 → 상세 24곳을 CSS 스키마로 → `css.csv`, 이어서 소개 글 속 역·교통·분·학교·시설만 LLM으로 → `llm.csv`. 키가 없으면 LLM 단계를 건너뜀 |
| `clean.py` | 3장 `clean_save.py`의 정제 함수를 옮긴 것(`check.py`가 불러 씀) |
| `check.py` | 검수: CSS 결과를 4장 기준값과 칸마다 대조(일치·불일치·빈칸) + LLM 오류 수, 원문에 글자 그대로 없는 AI 값, 표본 3건을 원문과 나란히 |
| `site_anatomy.md` | 2부 사이트 해부표 빈 틀과 /03/로 채운 예 |
| `practice_books.py` | 실전 상자: books.toscrape.com 첫 화면 20권을 CSS 스키마로 |
| `requirements.txt` | 0장 5줄 + `crawl4ai`·`pydantic`·`python-dotenv` = 8줄 |
| `.env.example` | 키 이름만(`GEMINI_API_KEY=`) |
| `.gitignore` | `.env`와 실행하면 생기는 파일을 저장소에서 뺌 |
| `data/listings_filled.csv` | 4장 결과 사본. 4장을 건너뛰었을 때 기준값 |
| `_steps/` | 본문 단계별 중간 상태. `02-sync-async/`(5장 방식과 async 비교), `03-no-await/`·`03-no-asyncio-run/`(흔한 실수), `04-css-no-wait/`(기다리지 않은 CSS 첫 시도), `05-css/`(기다리는 한 줄을 더한 판) |
| `_output/` | 저자가 실제로 실행한 결과. 키나 구독이 없을 때 이것으로 검수를 이어 갑니다. `llm/`은 Gemini 실행 기록. 그 안의 `route_to_local.py` 같은 `.py` 파일은 저자 검증 도구로, 따라 할 때는 쓰지 않습니다 |
| `tests/`, `requirements-test.txt`, `pytest.ini` | 저자 검증용 |

## 실행

0장에서 만든 `crawling-lab/`에서 가상환경을 켠 뒤 실행합니다. `check.py`·`clean.py`·`site_anatomy.md`는 이 폴더에서 `crawling-lab/ch06/`으로 복사하고(4장 결과가 없으면 `data/`도), 나머지는 본문대로 만들거나 복사합니다(Windows·macOS 공통).

```bash
mkdir ch06
pip install -r ch06/requirements.txt
crawl4ai-doctor
python ch06/crawl_template.py
python ch06/ai_extract.py
python ch06/check.py
python ch06/practice_books.py
```

- 설치하면 가상환경이 약 770MB로 커집니다. 브라우저는 0장에서 받은 것을 씁니다. `crawl4ai-doctor` 마지막 줄이 `Crawling test passed!`면 됩니다.
- Crawl4AI를 처음 실행하면 Cloud 영어 안내 6줄이 끼어듭니다.
- `ai_extract.py`는 CSS 단계 약 33~40초(요청 27번, 사이마다 1초), LLM 단계 약 2분(4초 간격)이 걸립니다.
- 확인: `check.py` 둘째 줄 `일치 120 · 불일치 0 · 빈칸 0 · LLM 오류 N건`. 불일치·빈칸이 0이 아니면 '맞다'고 하지 않습니다.
- 5장 방식과 async 비교용 `sync_page.py`·`async_page.py`는 `_steps/02-sync-async/`에 있습니다. `ch06/`에 두고 `python ch06/sync_page.py`처럼 실행하면 둘 다 `가람 늘봄채 1단지`를 찍습니다.

## 준비물

- 먼저 할 장: 2·3·5장. 기준값은 4장 결과(`ch04/listings_filled.csv`) 또는 `data/` 사본
- 키(LLM 단계만, 없어도 됨): `ch06/.env.example`을 `ch06/.env`로 복사하고 `GEMINI_API_KEY=` 뒤에 키를 붙입니다. 키는 Google AI Studio의 **Create API key**로 만듭니다. 메모장은 `.env.txt`로 저장하기 쉬우니 VS Code로 편집합니다.
- 모의 서버: 필요 없음
- 인터넷: 연습 사이트 /03/, Gemini API(LLM 단계), crawl4ai.com(`crawl4ai-doctor`), books.toscrape.com(실전 상자)

## 키·구독 없이 따라 하기

1. 키 없이 `python ch06/ai_extract.py`를 실행합니다. CSS 단계까지 하고 `GEMINI_API_KEY가 없어 LLM 단계를 건너뜁니다.`를 찍습니다.
2. 저자 실행 결과를 복사합니다.

   ```powershell
   # Windows(PowerShell)
   copy <예제 폴더>\ch06\_output\llm\after-fix-run2\llm.csv ch06\llm.csv
   ```

   ```bash
   # macOS(터미널)
   cp <예제 폴더>/ch06/_output/llm/after-fix-run2/llm.csv ch06/llm.csv
   ```

3. `python ch06/check.py`를 실행하면 `_output/check.txt`와 같은 검수 결과가 나옵니다(LLM 오류 1건, 표본 속 이름 없는 학교를 `초등학교`로 채운 값).

## 실행하면 생기는 파일

저장소에 올리지 않습니다(`.gitignore`).

- `ch06/.env`: API 키가 들어 있습니다. Git 저장소·메신저·AI 대화창에 올리지 않습니다.
- `ch06/css.csv`, `ch06/llm.csv`(키가 있거나 복사했을 때)
