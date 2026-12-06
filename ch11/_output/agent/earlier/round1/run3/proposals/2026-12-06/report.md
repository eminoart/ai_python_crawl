# 깨짐 보고 2026-12-06

## 무엇이 깨졌나

```
결과: 깨짐 의심(3가지)
  - 제목 빈 값 급증
  - 날짜 빈 값 급증
  - 목록 머리의 전체 건수를 못 읽음
```

(참고: 건수도 기사 20 → 8, 새록 기사 10 → 2, 댓글 55 → 10. 목록 1쪽만 받았다. "다음" 링크를 못 찾아 2·3쪽으로 넘어가지 못한 것으로 보인다.)

## 원인 추정

목록 페이지 구조가 `ul.news-list > li.news-item`에서 `div.news-list > div.card`로 바뀌었다. 기사 본문 페이지는 그대로다.

| 칸 | 어제 셀렉터 → 오늘 HTML에서 찾은 것 | 근거 HTML |
|---|---|---|
| 제목 | `.title a` → `strong.tit > a` | 어제 `<h2 class="title" data-field="title"><a href="/news/article/n020">…` / 오늘 `<strong class="tit" data-field="title"><a href="/news/article/n020">…` |
| 날짜 | `.date` → `time.time` (날짜는 `datetime` 속성에 있고, 글자는 "15시간 전"처럼 상대 표기다) | 어제 `<span class="date">2026.12.04 17:55</span>` / 오늘 `<time class="time" datetime="2026-12-04T17:55:00+09:00">15시간 전</time>` |
| 전체건수 | `p.total` → `p.count-info` | 어제 `<p class="total">총 20건 · 최신순</p>` / 오늘 `<p class="count-info">전체 기사 20건</p>` |
| 다음 | `nav.pager a.next` → `div.paging a.btn-next` | 오늘 `<div class="paging">…<a class="btn-next" href="/news/?page=2">다음 ›</a></div>` (어제 표본 16줄에는 없음. 건수가 8로 준 것과 맞음) |
| 기사 | `[data-article-id]` → 그대로 맞음 | `<div class="card" data-article-id="n020">`. "관련 기사" 칸의 카드에는 이 속성이 없어 섞이지 않는다 |
| 본문 | `#article-body p` → 그대로 맞음 | 기사 쪽 `<div class="view-cont" id="article-body"><p>…` |

## 고친 안

| 칸 | 지금 셀렉터 | 고친 셀렉터 |
|---|---|---|
| 제목 | `.title a` | `.tit a` |
| 날짜 | `.date` | `time.time` |
| 전체건수 | `p.total` | `p.count-info` |
| 다음 | `nav.pager a.next` | `.paging a.btn-next` |

## 고친 안으로 받은 결과

시험 수집 마지막 줄:

```
저장: proposals/2026-12-06/ news.csv 20행 · comments.csv 55행 · sample.csv 5행 (약 37초)
```

check.py:

```
건수(기준 → 오늘, 참고):
  기사 20 → 20
  새록 기사 10 → 10
  댓글 55 → 55
빈 값 비율(기준 → 오늘):
  제목 0% → 0%
  날짜 0% → 0%
  주소 0% → 0%
목록이 밝힌 전체 건수: 20
날짜 모양이 다른 값: 0건
중복 주소: 0건
결과: 통과
```

## 표본 5건

```
기사id,제목,날짜,주소
n017,데이터센터 전력 사용 늘어… 냉각 방식 바꾸는 기업들,2026-12-04 10:05,http://localhost:8830/news/article/n017
n015,"[인터뷰] 윤재하 새록생활 대표 ""세제도 다시 채워 쓰는 게 기본""",2026-12-03 16:45,http://localhost:8830/news/article/n015
n014,소비자 체감 경기 두 달째 제자리… 연말 소비 '신중 모드',2026-12-03 14:00,http://localhost:8830/news/article/n014
n013,"겨울 캠핑, 난로보다 먼저 챙길 것은 '환기'",2026-12-03 11:30,http://localhost:8830/news/article/n013
n010,무인 매장 결제 오류 줄이려면… '두 번 찍힘' 막는 장치 늘어,2026-12-02 13:15,http://localhost:8830/news/article/n010
```

## 사람이 할 일

checklist.md로 대조한 뒤 승인 또는 반려

- 날짜 칸: 화면 글자가 상대 표기("15시간 전")로 바뀌었는데, 수집 결과에는 `datetime` 속성의 절대 시각이 들어왔다. 표본 날짜를 원문 기사 쪽의 날짜(예: n018 "2026.12.04. 오후 12:30")와 맞는지 확인해 주세요.
- 승인하면 `proposals/2026-12-06/selectors.json`을 직접 `scripts/selectors.json`으로 옮겨 주세요.
