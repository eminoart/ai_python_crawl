# AI에게 맡기고 검수하는 파이썬 크롤링 데이터 수집

**Crawl4AI·Playwright·Claude Code Skill로 쇼핑·금융·채용·뉴스 데이터를 모으는 4가지 레시피**

지은이: 이민호·이진범

이 저장소에는 책의 장별 완성 예제가 들어 있습니다. 장 폴더마다 그 장을 끝까지 따라 했을 때의 파일과 저자가 실제로 실행한 결과(`_output/`)가 있고, 실행 순서와 준비물은 장 폴더의 `README.md`에 적었습니다.

## 폴더

| 폴더·파일 | 내용 |
|---|---|
| [`ch00/`](ch00/) | 0장. 실습 환경: 내 PC에 크롤링 작업대 차리기, 그리고 긁기 전에 지킬 것 |
| [`ch01/`](ch01/) | 1장. 웹은 데이터를 어떻게 보내나: HTTP 요청·응답과 개발자도구 |
| [`ch02/`](ch02/) | 2장. 원하는 값만 집어 오기: HTML 구조와 CSS 셀렉터 |
| [`ch03/`](ch03/) | 3장. 한 페이지에서 수백 건으로: 링크 따라가기, 정제, 저장 |
| [`ch04/`](ch04/) | 4장. 화면엔 있는데 HTML엔 없다 1: 숨은 API와 JSON |
| [`ch05/`](ch05/) | 5장. 화면엔 있는데 HTML엔 없다 2: Playwright로 브라우저 움직이기 |
| [`ch06/`](ch06/) | 6장. AI에게 넘기기: Crawl4AI로 뽑고 사람이 검수하기 |
| [`ch07/`](ch07/) | 7장. 쇼핑 레시피: 상품·가격·리뷰, 마지막 쪽까지 넘기기 |
| [`ch08/`](ch08/) | 8장. 금융 레시피: 주가·공시, 403·429를 만났을 때 |
| [`ch09/`](ch09/) | 9장. 채용·부동산·공공데이터 레시피: 로그인과 인증키 너머의 데이터 |
| [`ch10/`](ch10/) | 10장. 뉴스·커뮤니티 레시피: 기사·댓글, 어제 되던 코드가 깨질 때 |
| [`ch11/`](ch11/) | 11장. 내 크롤러를 Claude Code Skill로: 에이전트에게 맡기고 검수하기 |
| [`appendix/`](appendix/) | 부록. 레시피를 매일, 더 크게: 작업 스케줄러·cron으로 돌리기와 Scrapy로 옮기기 |
| [`mock_server/`](mock_server/) | 8~11장에서 내 PC에 띄우는 로컬 모의 서버 |
| [`exercises.md`](exercises.md) | 장별 점검 문제와 해답 |
| [`versions.md`](versions.md) | 고정한 버전과 검증 기록 |
| [`LICENSE`](LICENSE) | MIT 라이선스 |

## 받는 법

1. 이 저장소 페이지에서 **Code** → **Download ZIP**을 누릅니다. Git을 쓴다면 0장에서 만든 `crawling-lab/`에서 `git clone https://github.com/eminoart/ai_python_crawl`을 실행합니다.
2. 압축을 풀어 나온 폴더를 폴더째 `crawling-lab/` 안에 둡니다. 장 폴더(`ch06/` 등)가 바로 안에 보이는 폴더가 본문의 `<예제 폴더>`입니다.
3. 장마다 `<예제 폴더>`의 그 장 폴더에서 본문이 가리키는 파일을 내 작업 폴더(`crawling-lab/chNN/`)로 복사합니다.

0~5장은 본문만으로 따라 할 수 있고, 6장부터는 이 저장소의 파일을 함께 씁니다. 명령은 늘 `crawling-lab/`에서 실행합니다(11장만 `crawling-lab/ch11/`에서).

## 시작하기(0장 요약)

파이썬은 3.13을 씁니다. python.org에서 설치 파일이 있는 3.13 최신판(집필 시점 3.13.17)을 받습니다. 작업 폴더 `crawling-lab`과 가상환경을 만들고 켭니다.

**Windows(PowerShell)**

```powershell
mkdir crawling-lab
cd crawling-lab
mkdir ch00
py -3.13 -m venv .venv
.venv\Scripts\Activate.ps1
```

**macOS(터미널)**

```bash
mkdir crawling-lab
cd crawling-lab
mkdir ch00
python3.13 -m venv .venv
source .venv/bin/activate
```

`ch00/requirements.txt`를 본문대로 만들거나 이 저장소의 같은 파일을 복사한 뒤, 켠 터미널에서 설치하고 점검합니다(Windows·macOS 공통).

```bash
python --version
pip install -r ch00/requirements.txt
playwright install chromium
python ch00/check_env.py
```

마지막 줄에 `작업대 준비 끝`이 찍히고 Chromium 창이 2초 동안 떴다 닫히면 됩니다. 자세한 것은 [`ch00/README.md`](ch00/README.md).

## 키와 구독

| 필요한 곳 | 무엇 |
|---|---|
| 6~10장의 LLM 단계 | Gemini API 무료 등급 키(Google AI Studio의 **Create API key**). 무료 등급은 사람이 입력을 읽을 수 있으니 회사 자료·개인정보는 넣지 않습니다 |
| 11장 | Claude Code 구독(무료 플랜에는 없고, 개인은 Pro부터) |

둘 다 없어도 끝까지 따라 할 수 있습니다. 키가 필요한 단계는 건너뛰고, 장 폴더의 `_output/`에 있는 저자 실행 결과를 복사해 검수를 이어 갑니다. 방법은 각 장 `README.md`의 「키·구독 없이 따라 하기」에 있습니다.

키는 장 폴더의 `.env`에 적고(`.env.example`을 복사해 씀) 저장소에 올리지 않습니다.

## 연습 무대

- **온라인 연습 사이트** `https://ai-python-crawl.vercel.app/` — 0~7장, 부록(/01/, /02/, /03/, /05/, /06/, /shop/). 이 책의 실습 코드로 요청해도 되는 사이트입니다.
- **로컬 모의 서버** [`mock_server/`](mock_server/) — 8~11장. `crawling-lab/`에 폴더째 두고 `python mock_server/run.py`로 켜면 `http://localhost:8800/`에 가상 시세(/stock/)·채용(/jobs/)·뉴스(/news/) 사이트가 열립니다. 내 PC 안에서만 열립니다.
- 장마다 끝의 실전 상자는 실제 인터넷의 연습용 사이트(books.toscrape.com, quotes.toscrape.com)와 공개 서비스(httpbin.org, OpenDART, 공공데이터포털, 고용노동부 RSS)를 씁니다. 바깥 서비스라 결과가 달라질 수 있습니다.

## 데이터 안내

연습 사이트와 모의 서버에 나오는 회사·인물·상품·종목·공고·기사·댓글은 모두 실습용으로 지어낸 가상 데이터입니다.

## 크롤링 예절

- 요청하기 전에 그 사이트의 `/robots.txt`를 열어 가려는 경로가 막혀 있지 않은지 봅니다. robots.txt는 허가증이 아니라 사이트 주인의 뜻이지만, 이 책은 지킵니다.
- 요청 사이에는 1초를 쉬고, 403·429를 받으면 멈춥니다. 공식 API가 있으면 API부터 씁니다.
- 로그인 뒤의 데이터와 개인정보는 모으지 않고, 모은 데이터를 그대로 복제해 서비스하거나 팔지 않습니다. 자세한 기준은 0장 「긁기 전에: 법과 예의 한 쪽」.

## 점검 문제

[`exercises.md`](exercises.md)에 장마다 문제 세 개(개념, 출력 읽기, 내 데이터에 적용하는 실습)와 접어 둔 해답이 있습니다.

## 버전

[`versions.md`](versions.md) 기준이며 검증일은 2026-12-06입니다. 장마다 `requirements.txt`에 `==`로 고정했습니다.

| 대상 | 버전 | 처음 쓰는 장 |
|---|---|---|
| Python | 3.13 | 0장 |
| requests · beautifulsoup4 · lxml · pandas · playwright | 2.34.2 · 4.15.0 · 6.2.1 · 3.1.2 · 1.65.3 | 0장 |
| crawl4ai · pydantic · python-dotenv | 0.9.6 · 2.14.4 · 1.2.4 | 6장 |
| matplotlib | 3.11.2 | 7장 |
| httpx | 0.29.0 | 8장 |
| Claude Code | 2.1.337 | 11장 |
| Scrapy | 2.20.0 | 부록 |

## 라이선스

MIT. [`LICENSE`](LICENSE)를 봅니다.

### 함께 쓰는 소프트웨어

6장 이후 예제는 Crawl4AI(Apache-2.0)를 씁니다. Crawl4AI 라이선스의 표기 조건에 따라 아래 문장을 적습니다.

This product includes software developed by UncleCode (https://x.com/unclecode) as part of the Crawl4AI project (https://github.com/unclecode/crawl4ai).
