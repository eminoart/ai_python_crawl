# 7장. 쇼핑 레시피: 상품·가격·리뷰, 마지막 쪽까지 넘기기

연습 사이트 /shop/(가상 옷가게, 겨울 상의 115개)의 상품과 리뷰를 모아 검수한 뒤, 가격대별 상품 수·불만 상위 5개 차트를 만듭니다.

## 파일

| 파일 | 하는 일 |
|---|---|
| `collect_products.py` | 완성본. '다음' 링크를 따라 끝 쪽까지, 멈출 조건 셋(다음 링크 없음·빈 쪽·`MAX_PAGES`)과 robots.txt 확인. 쪽마다 원본을 `raw/`에 저장하고 끊기면 이어 받음. 페이지가 밝힌 총 개수와 모은 개수 대조 → `products.csv` |
| `collect_reviews.py` | 리뷰 많은 상품 5개의 리뷰를 '더 보기' API로 `has_more`가 거짓일 때까지 → `reviews_raw.json` |
| `ai_reviews.py` | 6장 틀. 목록을 CSS 스키마로 → `css.csv`·`css_info.json`, 리뷰 글을 20건씩 묶어 LLM으로 감정·장점·단점·사이즈 → `reviews.csv`. 키가 없으면 LLM 단계를 건너뜀 |
| `check.py` | 검수: CSS 값을 손 수집과 대조, 리뷰의 빈칸·스키마에 없는 값, 별점과 AI 감정이 어긋난 리뷰를 원문과 나란히, 표본 5건 |
| `chart.py` | 검수를 통과한 행으로 가격대별 상품 수와 불만 상위 5 → `chart.png` |
| `practice_books.py` | 실전 상자: books.toscrape.com 50쪽을 '다음'이 없을 때까지, 화면의 "1000 results"와 대조 |
| `requirements.txt` | 6장 8줄 + `matplotlib` = 9줄 |
| `.env.example` | 키 이름만(`GEMINI_API_KEY=`) |
| `.gitignore` | `.env`와 실행하면 생기는 파일을 저장소에서 뺌 |
| `data/products.csv`, `data/reviews_sample.json` | 손 수집 결과 사본(상품 115행, 리뷰 238건). 손 수집을 건너뛰었을 때 쓰임 |
| `_steps/` | 본문 단계별 중간 상태. `01-page-links/`는 번호 링크만 돌아 5쪽·60개에서 조용히 끝나는 첫 코드, `box-range/`는 `range`로 9쪽·108개에서 끝나는 강의 상자 예 |
| `_output/` | 저자가 실제로 실행한 결과. 키나 구독이 없을 때 이것으로 검수를 이어 갑니다. `llm/`은 Gemini 실행 기록. 그 안의 `route_to_local.py` 같은 `.py` 파일은 저자 검증 도구로, 따라 할 때는 쓰지 않습니다 |
| `tests/`, `requirements-test.txt`, `pytest.ini` | 저자 검증용 |

## 실행

0장에서 만든 `crawling-lab/`에서 가상환경을 켠 뒤 실행합니다. 첫 판 `collect_products.py`는 본문대로 직접 만들고, 그다음 `collect_products.py`·`collect_reviews.py`·`ai_reviews.py`·`check.py`·`chart.py`·`practice_books.py`·`.gitignore`·`.env.example`을 이 폴더에서 `crawling-lab/ch07/`로 복사합니다(덮어씀). 숨김 파일은 Finder에서 Cmd+Shift+.로 보입니다(Windows·macOS 공통).

```bash
mkdir ch07
python ch07/collect_products.py
python ch07/collect_reviews.py
python ch07/ai_reviews.py
python ch07/check.py
pip install -r ch07/requirements.txt
python ch07/chart.py
python ch07/practice_books.py
```

- 이어 받기 실습: `collect_products.py`를 다시 실행해 4쪽이 찍히면 Ctrl+C를 누릅니다. 다시 실행하면 5쪽부터 받습니다.
- 확인: `collect_products.py` 끝의 `멈춘 이유: 다음 링크 없음 / 10쪽`, `모은 행 115개, 중복 0개, 중복을 빼면 115개 (페이지 총 115개)`, `총 개수와 같은가: True`. `check.py`는 `일치 460 · 불일치 0 · 빈칸 0 · LLM 오류 N건`.
- 걸리는 시간: `collect_products.py` 약 10초, `collect_reviews.py` 약 15초, `ai_reviews.py` 키 없이 약 13초·키 있으면 약 2분 20초, `practice_books.py` 약 50초.

## 준비물

- 먼저 읽을 장: 6장
- 키(리뷰 LLM 단계만, 없어도 됨): `ch07/.env.example`을 `ch07/.env`로 복사하고 `GEMINI_API_KEY=` 뒤에 6장에서 만든 키를 붙입니다.
- 모의 서버: 필요 없음
- 인터넷: 연습 사이트 `https://crawlingstudy-dd3c9.web.app/shop/`, Gemini API(LLM 단계), books.toscrape.com(실전 상자)
- `chart.py`의 한글 글꼴은 Windows 맑은 고딕, macOS AppleGothic입니다. 글꼴이 없으면 경고와 함께 글자가 네모로 나옵니다.

## 키·구독 없이 따라 하기

1. 키 없이 `python ch07/ai_reviews.py`를 실행해 `css.csv`·`css_info.json`을 만듭니다. LLM 단계는 건너뜁니다.
2. 저자 실행 결과를 복사합니다.

   ```powershell
   # Windows(PowerShell)
   copy <예제 폴더>\ch07\_output\llm\run3\reviews.csv ch07\reviews.csv
   ```

   ```bash
   # macOS(터미널)
   cp <예제 폴더>/ch07/_output/llm/run3/reviews.csv ch07/reviews.csv
   ```

3. `python ch07/check.py`와 `python ch07/chart.py`를 실행하면 `_output/check.txt`·`_output/chart.txt`와 같은 결과가 나옵니다(503 오류 행 40건, 별점과 AI 감정이 어긋난 리뷰 6건 포함).

## 실행하면 생기는 파일

저장소에 올리지 않습니다(`.gitignore`).

- `ch07/.env`(API 키)
- `ch07/raw/`(목록 원본), `ch07/progress.json`(끊겼을 때만 남음), `ch07/products.csv`, `ch07/reviews_raw.json`
- `ch07/css.csv`, `ch07/css_info.json`, `ch07/reviews.csv`, `ch07/chart.png`
- 실전 상자: `ch07/raw_books/`, `ch07/progress_books.json`, `ch07/books.csv`
