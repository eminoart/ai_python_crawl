# 2장 AI 장면 재현: AI에게 받은 강좌 셀렉터가 몇 개를 잡나

목적: 결정 4("너무 많이 걸린다" — AI가 준 셀렉터가 같은 `course` class를 쓰는 '추천 강좌' 영역까지 잡아 8개여야 할 것이 11개가 됨)가 **실제 AI 출력으로** 나오는지 확인한다. 결정 3·26 원칙(실제 실행 결과만, 지어내지 않음). 형식은 1장 `ch01/_output/ai-linkcheck/`와 같다.

## 호출 조건
- 날짜: 2026-12-05 (UTC 03:13~03:15 요청, 각 `run*/request-time.txt`)
- 서비스: Google Gemini API `v1beta/models/<모델>:generateContent`, 이 집필 환경의 프록시가 키를 헤더로 넣는 방식(`code/env-check.md` 3b). 시스템 지시·생성 설정 없이 기본값
- 요청 본문: `request.json`(네 번 모두 같음). 프롬프트 원문: `prompt.txt`
  - 첫 줄: "이 페이지에서 강좌명·일정·수강료를 뽑는 CSS 셀렉터를 알려 줘."
  - 빈 줄 하나 뒤에 `code/practice-site/02/index.html` 전체(145줄)를 그대로 붙임. 독자가 페이지 소스를 복사해 붙여 넣는 방식
- 프롬프트에 추천 영역·개수·범위 같은 단서는 넣지 않았다(평범한 요청)

| 회차 | 요청한 모델 | 응답의 modelVersion | 응답 형식 |
|---|---|---|---|
| run1 | gemini-3.5-flash | gemini-3.6-flash | 셀렉터 목록(기본 / 강좌 목록만 / 추천 포함) + 파이썬 예시 |
| run2 | gemini-3.5-flash | gemini-3.6-flash | 셀렉터 표(기본) + 범위별 + 파이썬 예시 |
| run3 | gemini-3.5-flash | gemini-3.6-flash | 셀렉터 목록(기본 / 강좌 목록 8개만 / 추천 포함 11개) + 파이썬 예시 |
| run4 | gemini-3.5-flash-lite | gemini-3.5-flash-lite | 셀렉터 목록(개별 항목 / 카드 단위) + 괄호 참고 한 줄, 코드 없음 |

gemini-3.5-flash 이름으로 요청하면 3.6 Flash가 답한다(1장 기록과 같음, Gemini API 릴리스 노트 2026-10-08).

## 세는 방법
- 응답 원문 `run*/response.json`, 응답 글 전체 `run*/response-text.md`(한 글자도 고치지 않음)
- `run*/selectors.txt`: 응답에 나온 셀렉터를 **적힌 그대로** 한 줄씩 옮긴 것(`구역<탭>셀렉터`). "또는"으로 함께 적힌 대안, 예시 코드의 `soup.select(...)` 인수도 넣었다. 예시 코드 안의 카드 내부 `select_one('.name')` 등은 카드 안에서만 찾으므로 세지 않았다
- `make_comparison.py`: `ch02/select_lab.py`의 `get_soup`·`first_text`를 그대로 불러 각 셀렉터의 개수·첫 값·끝 값을 찍는다
- `comparison.txt`: 첫 줄은 실행 명령. /02/는 배포 전이라 `code/practice-site`를 `python -m http.server 8802`로 로컬 서빙한 주소로 셌다. 배포 뒤 배포 주소로 다시 세어 대조할 것(페이지 파일이 같으면 개수도 같다)

## 결과 (실제로 나온 그대로)

회차별로 응답이 **맨 먼저 내놓은 셀렉터**와 개수:

| 회차 | 맨 먼저 내놓은 강좌명 셀렉터 | 개수 | 같은 답 안의 범위 안내 |
|---|---|---|---|
| run1 | `.name`(또는 `h3.name`) | 11 | 있음: "메인 '강좌 목록'만 추출할 경우(추천 강좌 제외)" `.course-list .name` → 8. 예시 코드는 `.course-list .course` → 8 |
| run2 | `.name`(또는 `.course .name`), 카드 `.course` | 11 | 있음: "메인 '강좌 목록' 8개만" `.course-list .course` → 8. 예시 코드도 `.course-list .course` → 8 |
| run3 | `.name`(또는 `h3.name`, `.course .name`) | 11 | 있음: "메인 '강좌 목록'의 8개 강좌만 가져오고 싶을 때 (추천)" `.course-list .name` → 8. 예시 코드 `.course-list .course` → 8 |
| run4 | `.course .name`(또는 `.course h3`), 카드 `.course` | 11 | 머리말에서 "강좌 목록(메인 강좌와 추천 강좌 포함)"이라고 추천 영역을 강좌 목록에 넣음. 괄호 참고로 `.course-list .course`·`.recommend .course`를 한 줄 언급 |

- **4회 모두, 응답이 맨 먼저 "기본" 셀렉터로 준 것은 11개를 잡는다**(강좌 목록 8 + 추천 영역 3). 첫 값은 목록 첫 강좌(엑셀 데이터 정리 입문)로 맞아 보이고, 끝 값이 추천 영역의 "업무 메일 잘 쓰는 법"·"상시 수강 · 온라인"·"29,000원"이다. 즉 첫 값만 보면 틀린 것이 안 보이고 개수(또는 끝 값)를 봐야 보인다
- 다만 **gemini-3.5-flash(→3.6 Flash) 3회는 같은 답 안에서 추천 영역을 알아보고 "강좌 목록만"용 `.course-list …`(8개)를 따로 제시했고, 예시 코드도 그것을 썼다.** run3은 "전체 11개"라고 개수까지 적었다. 노린 장면("AI가 추천 영역을 모르고 11개를 준다")과는 다르다
- **gemini-3.5-flash-lite 1회(run4)가 노린 장면에 가장 가깝다**: 본문 셀렉터가 모두 `.course` 기준(11개)이고, 추천 강좌를 강좌 목록의 일부로 보았다
- 원고에 쓸 수 있는 정확한 문장(예제 개발자 정리): "답의 맨 앞에 나온 셀렉터를 그대로 복사하면 네 번 모두 11개가 걸렸다. 세 번은 같은 답 아래쪽에 '강좌 목록만'이라는 다른 셀렉터가 있었고, 한 번은 추천 강좌까지 강좌 목록으로 보았다." 어느 쪽이든 개수를 세야 고를 수 있다

## 그 밖에 관찰된 점 (원고 소재 후보)
- run1의 예시 코드는 `select_one('.name').text`(`strip` 없음), run3은 `.text.strip()`, run2는 `get_text(strip=True)`. 셋 다 `select_one`이 `None`일 때를 검사하지 않는다(값이 없는 카드가 하나라도 있으면 `AttributeError` — 2장 「강의에서 자주 막히는 곳」과 같은 오류)
- run2·run3 예시 코드는 파서로 `"html.parser"`를 썼다(이 책은 `"lxml"`)
- run1·run3은 출력에 이모지(💡)를 쓴다. 원고에 옮길 때 인쇄 가능 여부를 볼 것
- 예시 코드는 실행하지 않았다(받은 셀렉터 개수만 셈)

## 바뀔 수 있는 것
- 같은 프롬프트라도 모델·날짜에 따라 답이 달라진다. 원고에는 모델·시점(2026-12-05)을 밝힌다
- 페이지(`practice-site/02/index.html`)를 고치면 `prompt.txt`·`request.json`이 달라지므로 이 기록은 다시 만들어야 한다
