# 1장. 웹은 데이터를 어떻게 보내나: HTTP 요청·응답과 개발자도구

완성물 `fetch.py`는 주소 목록 파일의 주소마다 거쳐 온 상태 코드와 도착 주소를 찍고 '정상', '이동함', '거부·없음', '너무 많이 요청함', '서버 오류·응답 없음' 중 하나로 판정합니다.

## 파일

| 파일 | 하는 일 |
|---|---|
| `first_request.py` | 첫 요청: 상태 코드, `content-type`, 본문 글자 수, 본문 앞 200자 |
| `show_headers.py` | 보낸 요청 헤더와 받은 응답 헤더를 나눠 보기, 기본 User-Agent와 나를 밝힌 User-Agent |
| `get_post.py` | GET `params`, POST `data=`·`json=`, POST 전용 주소에 GET을 보내면 405 |
| `fix_encoding.py` | 헤더에 charset이 없어 `£`가 `Â£`로 깨지는 것을 확인하고 인코딩을 지정해 다시 읽기 |
| `slow_request.py` | `timeout=3`이 끊는 응답과 끊지 않는 응답 |
| `fetch.py` | 이 장의 완성물. 주소 목록을 1초 간격으로 돌며 판정표와 판정별 개수를 찍음 |
| `urls.txt` | 점검할 주소 10개 |
| `requirements.txt` | 0장과 같은 목록(새로 설치할 것 없음) |
| `_steps/` | 본문 단계별 중간 상태. `07-fetch-one/`·`08-judge/`는 7·8단계를 마친 `fetch.py` |
| `_output/` | 저자가 실제로 실행한 결과. 내 출력과 견줘 봅니다. `ai-linkcheck/`는 같은 주소 목록을 AI가 짠 링크 점검 스크립트로 돌린 기록(본문의 비교 장면) |
| `tests/`, `requirements-test.txt`, `pytest.ini` | 저자 검증용 |

## 실행

0장에서 만든 `crawling-lab/`에서 가상환경을 켠 뒤 실행합니다. 파일은 본문대로 `crawling-lab/ch01/`에 만들거나 이 폴더에서 복사합니다(Windows·macOS 공통).

```bash
mkdir ch01
python ch01/first_request.py
python ch01/show_headers.py
python ch01/get_post.py
python ch01/fix_encoding.py
python ch01/slow_request.py
python ch01/fetch.py ch01/urls.txt
```

- `fetch.py`의 인수는 7·8단계에서는 **주소 하나**(예: `python ch01/fetch.py https://crawlingstudy-dd3c9.web.app/01`), 완성본부터는 **주소 목록 파일**입니다. 완성본에 주소를 넣으면 `FileNotFoundError`가 납니다.
- 인수 없이 실행하면(VS Code 실행 버튼 포함) 사용법 한 줄만 찍고 끝납니다. 터미널에서 인수를 붙여 실행합니다.
- `slow_request.py`는 약 10초, `fetch.py ch01/urls.txt`는 약 13초(주소 10개, 사이마다 1초) 걸립니다. 멈춘 것이 아닙니다.
- 확인: `fetch.py` 끝의 판정별 개수가 정상 3, 이동함 3, 거부·없음 2, 너무 많이 요청함 1, 서버 오류·응답 없음 1이면 됩니다(`_output/fetch.txt`).
- 크롬 개발자도구 **네트워크** 탭으로 같은 요청을 보는 단계는 코드가 없습니다. **캐시 사용 중지**를 체크하고 새로고침해야 304가 아니라 200이 보입니다.

## 준비물

- 키: 없음. 모의 서버: 필요 없음
- 인터넷: 연습 사이트 `https://crawlingstudy-dd3c9.web.app/01/`·`/02/`, `httpbin.org`(요청을 받아 그대로 돌려주는 시험용 서비스), `books.toscrape.com`(스크래핑 연습용 서점 사이트), `example.com`(리디렉트 도착지)
- httpbin.org 등은 바깥 서비스라 나중에 결과가 달라질 수 있습니다.

## 실행하면 생기는 파일

없습니다. 이 장의 스크립트는 화면에만 찍습니다.
