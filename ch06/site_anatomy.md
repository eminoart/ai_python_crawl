# 사이트 해부표

2부 레시피마다 손으로 수집하기 전에 한 장씩 채운다. 개발자도구(요소 탭·네트워크 탭)로 "데이터가 어디에 있나"를 먼저 보고, 그에 맞는 도구를 고른다.

- 어디에 있나: **HTML**(받은 HTML에 이미 있음) / **숨은 API**(페이지를 연 뒤 따로 받는 JSON, 네트워크 탭 Fetch/XHR) / **브라우저**(스크립트가 그려야 보임, 클릭·로그인이 필요)
- 쓸 도구: requests + Beautiful Soup(1~3장) / requests로 JSON 직접(4장) / Playwright(5장) / Crawl4AI CSS 스키마(6장) / LLM 추출(6장, 글에서 뜻을 뽑아야 할 때만)

## 빈 틀

사이트: 
확인한 날: 
robots.txt: 

| 데이터 | 어디에 있나 | 개발자도구에서 본 근거 | 쓸 도구 |
|---|---|---|---|
|  |  |  |  |
|  |  |  |  |
|  |  |  |  |

## 채운 예: /03/ 분양 단지(6장)

사이트: `https://crawlingstudy-dd3c9.web.app/03/` (목록 3쪽 + 상세 24쪽)
확인한 날: 2026-12-05
robots.txt: `/03/` 허용(`Disallow`는 `/private/`·`/admin/`뿐). 목록 2쪽의 '관계자 전용 자료'(`/private/agents.html`)는 막힌 주소

| 데이터 | 어디에 있나 | 개발자도구에서 본 근거 | 쓸 도구 |
|---|---|---|---|
| 상세 페이지 주소 | HTML | 요소 탭: `ul.apt-list` 안 `li.apt > a`의 `href`(2·3쪽에 a17이 한 번 더 나옴, 3장) | Crawl4AI CSS 스키마(`LINK_SCHEMA`) + 중복 빼기 |
| 단지명·분양가·세대수·입주 예정 | HTML | 요소 탭: `dd.price`·`dd.households`·`dd.move-in`, 받은 HTML(페이지 소스 보기)에도 같은 글자 | Crawl4AI CSS 스키마(`DETAIL_SCHEMA`) |
| 잔여 세대 | 숨은 API | 페이지 소스 보기: `dd#remaining`이 비어 있음 / 네트워크 탭 Fetch/XHR: `remaining.json`(4장) | Crawl4AI CSS 스키마 + `wait_for`(그려질 때까지 기다림). 4장처럼 JSON을 직접 받아도 됨 |
| 역·교통·학교·단지 안 시설 | HTML(문장 속) | 요소 탭: `section.intro p` 한 문단. 칸이 따로 없고 글로만 있음 | LLM 추출(`LLMExtractionStrategy` + Pydantic). 원문은 CSS로 함께 받아 대조 |
