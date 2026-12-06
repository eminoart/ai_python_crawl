# 5장. 화면엔 있는데 HTML엔 없다 2: Playwright로 브라우저 움직이기

`save_login.py`는 로그인 상태를 `auth.json`에 저장합니다. `browser_collect.py`는 그 상태로 연습 사이트 /06/ 특가 목록의 '더 보기'를 끝까지 눌러 `deals.csv`에 저장하고, 멈춘 이유와 건수를 찍습니다.

## 파일

| 파일 | 하는 일 |
|---|---|
| `first_try.py` | 4장 방법(requests)으로 /06/을 받아 보기: 특가 0건, 로그인 쪽으로 보내는 스크립트만 있음 |
| `open_browser.py` | Playwright로 처음 띄우는 브라우저. 로그인 쪽으로 보내지는 것을 봄 |
| `save_login.py` | codegen이 녹화한 로그인 세 줄 + 목록으로 넘어갈 때까지 기다림 → 로그인 상태를 `auth.json`에 저장 |
| `browser_collect.py` | 완성본. `auth.json`으로 열고, 안내 창을 닫고, '더 보기'를 버튼이 없을 때까지 누름(안전장치 `MAX_CLICKS = 20`) → `deals.csv`, 멈춘 이유와 건수 |
| `catch_json.py` | '더 보기'가 부르는 JSON을 브라우저 안에서 잡고, 같은 주소를 requests로 받아 둘이 같은지 비교 |
| `practice_quotes.py` | 실전 상자: quotes.toscrape.com `/js/`. requests로는 0개, Playwright로 그린 뒤 10개 |
| `requirements.txt` | 0장과 같은 목록(새로 설치할 것 없음) |
| `.gitignore` | `auth.json`과 실행하면 생기는 파일을 저장소에서 뺌 |
| `_steps/` | 본문 단계별 중간 상태. `05-no-wait/browser_collect.py`는 그려지기 전에 읽어 0건이 나오는 첫 시도 |
| `_output/` | 저자가 실제로 실행한 결과. 내 출력과 견줘 봅니다. `codegen-login.py`는 codegen이 녹화한 코드 원본, `ai-browser/`는 AI가 짠 브라우저 코드를 돌린 기록. `route_to_local.py`는 저자 검증 도구로, 따라 할 때는 쓰지 않습니다 |
| `tests/`, `requirements-test.txt`, `pytest.ini` | 저자 검증용 |

## 실행

0장에서 만든 `crawling-lab/`에서 가상환경을 켠 뒤 실행합니다. 파일은 본문대로 `crawling-lab/ch05/`에 만들거나 이 폴더에서 복사합니다(Windows·macOS 공통).

```bash
mkdir ch05
python ch05/first_try.py
python ch05/open_browser.py
playwright codegen https://crawlingstudy-dd3c9.web.app/06/
python ch05/save_login.py
python ch05/browser_collect.py
python ch05/catch_json.py
python ch05/practice_quotes.py
```

- `playwright codegen`은 브라우저와 Playwright Inspector 창을 띄웁니다. 로그인을 한 번 해 보고 Inspector에 생긴 코드를 본 뒤 창을 닫습니다(파일은 만들지 않음).
- `save_login.py`를 먼저 돌려야 합니다. `auth.json`이 없으면 `browser_collect.py`·`catch_json.py`가 `Error reading storage state`로 멈춥니다.
- 확인: `browser_collect.py` 마지막 줄 `멈춘 이유: '더 보기' 버튼 없음 / 37건 (화면 총 37건)`에서 앞의 37건과 화면의 '총 37건'이 같으면 됩니다.
- 창 없이 돌려 보려면 `browser_collect.py`의 `HEADLESS = False`를 `True`로 바꿉니다. 결과는 같습니다.
- /06/ 로그인은 7일 뒤 풀립니다. `로그인이 풀렸습니다. save_login.py부터 다시`가 나오면 `save_login.py`를 다시 실행합니다.

## 준비물

- 0장에서 `playwright install chromium`으로 받은 Chromium
- 키: 없음. 모의 서버: 필요 없음. /06/의 실습 계정은 로그인 화면에 적혀 있습니다.
- 인터넷: 연습 사이트 `https://crawlingstudy-dd3c9.web.app/06/`, quotes.toscrape.com `/js/`(실전 상자)

## 실행하면 생기는 파일

저장소에 올리지 않습니다(`.gitignore`).

- `ch05/auth.json`: 로그인 상태(쿠키·저장소 값). 비밀번호처럼 다룹니다.
- `ch05/deals.csv`
