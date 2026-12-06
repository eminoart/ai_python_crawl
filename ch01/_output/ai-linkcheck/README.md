# 1장 요청 장면 재현: AI가 짠 링크 점검 스크립트

목적: 결정 7(사업기획팀 신입이 출처 링크를 점검, AI가 짠 스크립트가 "모두 200 정상"이라 했지만 몇 개는 다른 주소로 이동해 엉뚱한 페이지에서 200을 받은 것)이 **실제 AI 출력으로** 재현되는지 확인한다. 결정 26 원칙(지어내지 않음).

## 호출 조건
- 날짜: 2026-12-05 (UTC 00:34~00:36 요청, 각 `run*/request-time.txt`)
- 서비스: Google Gemini API `v1beta/models/<모델>:generateContent`, 이 집필 환경의 프록시가 키를 헤더로 넣는 방식(`code/env-check.md` 3b). 시스템 지시·생성 설정 없이 기본값
- 요청 본문: `request.json`(네 번 모두 같음). 프롬프트 원문: `prompt.txt`
  > 링크 목록이 살아 있는지 확인하는 파이썬 스크립트를 짜 줘. links.txt에 한 줄에 하나씩 URL이 있어.
- 프롬프트에 리디렉트·상태 코드 같은 단서는 넣지 않았다(평범한 요청)

| 회차 | 요청한 모델 | 응답의 modelVersion | 응답 코드 수 |
|---|---|---|---|
| run1 | gemini-3.5-flash | gemini-3.6-flash | 파이썬 블록 1개 |
| run2 | gemini-3.5-flash | gemini-3.6-flash | 1개 |
| run3 | gemini-3.5-flash | gemini-3.6-flash | 1개 |
| run4 | gemini-3.5-flash-lite | gemini-3.5-flash-lite | 1개 |

## 실행 방법
- 응답 원문 `run*/response.json`에서 ```` ```python ```` 블록을 그대로 꺼내 `run*/check_links.py`로 저장(한 글자도 고치지 않음, 응답 전문은 `response-text.md`)
- 회차마다 빈 폴더에 `check_links.py`와 `links.txt`만 두고 `python check_links.py` 실행(requests 2.34.2, Python 3.13.18). 출력은 `run*/stdout.txt`, 실행 시각·종료 코드는 `run*/run-time.txt`
- `links.txt`는 `ch01/urls.txt`와 같은 10개(정상 3, 리디렉트 3, 404·403·429·500 각 1)
- run1은 처음에 `https://httpbin.org/delay/15`를 더한 11개 목록으로도 한 번 돌렸다(`run1/links-first-list.txt`, `run1/stdout-first-list.txt`). httpbin이 10초 넘는 지연을 400으로 거절해 타임아웃 예로 쓸 수 없어 목록에서 뺐다
- `fetch-same-links.txt`: 같은 `links.txt`로 `python fetch.py links.txt`를 돌린 출력
- `comparison.txt`: `make_comparison.py`가 run1의 `check_url`(AI 코드 그대로)과 `fetch.py`를 같은 주소에 차례로 돌려 한 줄씩 나란히 찍은 것(2026-12-05T00:40:48Z)

## 결과: 4회 모두 재현됨

| 주소 | 실제 | run1 | run2 | run3 | run4 | fetch.py |
|---|---|---|---|---|---|---|
| …web.app/01 | 301 → …/01/ | OK 200 | 성공 200 | LIVE 200 | 살아 있음 200 | 이동함 `301>200` |
| httpbin `/redirect-to?url=https://example.com/` | 302 → example.com | OK 200 | 성공 200 | LIVE 200 | 살아 있음 200 | 이동함 `302>200` → example.com |
| httpbin `/redirect/2` | 302 → 302 → /get | OK 200 | 성공 200 | LIVE 200 | 살아 있음 200 | 이동함 `302>302>200` |
| httpbin `/status/429` | 429 | DEAD | 실패 | DEAD | 죽은 링크? | 너무 많이 요청함 |

- 네 스크립트 모두 `requests`가 리디렉트를 자동으로 따라간 뒤의 **마지막 상태 코드만** 본다(run1·2는 `requests.get(..., stream=True)`, run3·4는 `requests.head(..., allow_redirects=True)` 후 405면 GET). `response.history`나 도착 주소(`response.url`)는 어느 스크립트도 쓰지 않는다
- 판정 기준은 "400 미만이면 정상"(run1·2·3, 주석에 "300번대(리다이렉트)도 정상"이라 적음) 또는 "200 이상 400 미만"(run4)
- 그래서 example.com으로 옮겨 간 링크(원래 페이지가 아님)가 다른 정상 링크와 똑같이 "200"으로 보고됐다. 원고 장면의 "모두 200 정상"은 정확히는 "이동한 링크도 200 정상으로 보고(404·403·429·500은 실패로 잡음)"다

## 그 밖에 관찰된 점 (원고 소재 후보)
- User-Agent: 네 스크립트 모두 브라우저 문자열(`Mozilla/5.0 (Windows NT 10.0; Win64; x64) … Chrome/120.0.0.0 …`, run4는 `Chrome/91…`)을 넣고 "차단 방지"라고 주석을 달았다. 1장 「실무에서는」(내가 누구인지 밝히는 User-Agent)·8장 「돌아가지 않는 이유」와 맞닿는다
- 429: 네 스크립트 모두 404·500과 같은 "죽은 링크"로 묶었다. 429는 "천천히 다시"라는 신호라 링크가 죽었다는 뜻이 아니다
- 속도: run1·2·3은 스레드 10개로 동시에 요청한다(`ThreadPoolExecutor(max_workers=10)`). 실제 150개를 한 사이트에 보내면 서버 부담과 429의 원인이 된다
- `timeout=5`는 네 스크립트 모두 넣었다(AI가 잘한 점)
- run2·3은 출력 순서가 실행 순서(`as_completed`)라 목록 순서와 다르다
- run1·2·3은 출력에 이모지(🟢🔴📊)를 쓴다. 원고에 실을 때 인쇄 가능 여부를 볼 것

## 바뀔 수 있는 것
- 같은 프롬프트라도 모델·날짜에 따라 응답 코드가 달라진다. 원고에는 모델·시점을 밝힌다. run1~3은 **gemini-3.5-flash 이름으로 요청했고, 응답의 modelVersion은 gemini-3.6-flash**다(Gemini API 릴리스 노트 2026-10-08 "Gemini 3.5 Flash deprecation": 3.5 Flash 요청은 3.6 Flash로 자동 연결). 즉 코드를 쓴 모델은 gemini-3.6-flash다. run4는 gemini-3.5-flash-lite(요청·응답 같음). 원 응답 파일(`run*/response.json`, `model.txt`)은 받은 그대로 둔다
- httpbin·example.com은 외부 서비스다. 출간 전 `fetch-same-links.txt`를 다시 만들어 대조한다
