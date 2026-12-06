# 4장. 화면엔 있는데 HTML엔 없다 1: 숨은 API와 JSON

`fill_remaining.py`는 숨은 API(페이지 스크립트가 부르는, 공개 문서 없는 데이터 주소)에서 값을 받아 3장 표의 24개 단지 잔여 세대를 채웁니다. `qna_collect.py`는 입주 문의 게시판의 질문과 답변을 `qna.json`에 담습니다.

## 파일

| 파일 | 하는 일 |
|---|---|
| `fill_remaining.py` | 3장 `listings.csv`를 읽고 `/03/remaining.json`을 받아 `잔여세대`를 채움. 0은 값(완판), JSON에 없는 것만 빈칸 → `listings_filled.csv` |
| `qna_collect.py` | 완성본. /05/ 질문 목록 JSON → 질문마다 답변 JSON → 질문 안에 `answers` 리스트를 넣어 `qna.json`(한글 그대로). 화면에 없는 필드는 버리고, 목록의 답변 수와 받은 답변 수를 대조 |
| `practice_quotes.py` | 실전 상자: quotes.toscrape.com `/scroll`이 부르는 `/api/quotes?page=N`을 2쪽까지 → `quotes.json` |
| `requirements.txt` | 0장과 같은 목록(새로 설치할 것 없음) |
| `.gitignore` | 실행하면 생기는 파일을 저장소에서 뺌 |
| `_steps/` | 본문 단계별 중간 상태. `02-first-fill/`은 0을 빈칸으로 만드는 첫 시도, `04-questions-only/`는 질문 목록만 받아 한글이 `\uXXXX`로 저장되는 판 |
| `_output/` | 저자가 실제로 실행한 결과. 내 출력과 견줘 봅니다. 그 안의 `route_to_local.py`는 저자 검증 도구로, 따라 할 때는 쓰지 않습니다 |
| `tests/`, `requirements-test.txt`, `pytest.ini` | 저자 검증용 |

## 실행

0장에서 만든 `crawling-lab/`에서 가상환경을 켠 뒤 실행합니다. 파일은 본문대로 `crawling-lab/ch04/`에 만들거나 이 폴더에서 복사합니다(Windows·macOS 공통).

```bash
mkdir ch04
python ch04/fill_remaining.py
python ch04/qna_collect.py
python ch04/practice_quotes.py
```

- 코드 전에 크롬에서 `https://crawlingstudy-dd3c9.web.app/03/apt/a01.html`을 열고 개발자도구 **네트워크** 탭 → **Fetch/XHR** → 새로고침으로 `remaining.json`을 찾습니다. /05/도 같은 방법으로 `questions.json`과 질문을 누를 때 생기는 `answers/q01.json`을 봅니다.
- `qna_collect.py`는 요청 13번, 사이마다 1초라 13초쯤 걸립니다. 멈춘 것이 아닙니다.
- 확인: `fill_remaining.py`의 `잔여세대     0`과 `잔여세대가 빈칸인 단지: []`, `qna_collect.py`의 `질문 12건, 답변 15건`과 `답변 수가 목록과 다른 질문: []`.
- `requests.exceptions.JSONDecodeError`가 나면 화면 주소를 넣은 것입니다. 네트워크 탭에서 Fetch/XHR 요청의 요청 URL을 복사해 씁니다.

## 준비물

- 먼저 3장을 끝까지 실행해 `crawling-lab/ch03/listings.csv`가 있어야 합니다(없으면 `FileNotFoundError`).
- 키: 없음. 모의 서버: 필요 없음
- 인터넷: 연습 사이트 `/03/remaining.json`·`/05/`, quotes.toscrape.com(실전 상자)

## 실행하면 생기는 파일

저장소에 올리지 않습니다(`.gitignore`).

- `ch04/listings_filled.csv`(`utf-8-sig`, 6장에서 기준값으로 읽음)
- `ch04/qna.json`, `ch04/quotes.json`(UTF-8)
