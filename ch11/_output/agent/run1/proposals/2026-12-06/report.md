# 깨짐 보고 2026-12-06

## 무엇이 깨졌나

```
결과: 깨짐 의심(3가지)
  - 제목 빈 값 급증
  - 날짜 빈 값 급증
  - 목록 머리의 전체 건수를 못 읽음
```

## 원인 추정

목록 쪽(`/news/`) 마크업이 바뀌었다(`ul.news-list > li.news-item` → `div.news-list > div.card`).
근거: 오늘 `data/raw/list-1.html`, 기준: `data/baseline.json`의 "HTML 표본".

- **제목**: `.title a` → 오늘 HTML에는 `.title`이 없고 `strong.tit`이 있다.
  - 기준: `<h2 class="title" data-field="title"><a href="/news/article/n020">…</a></h2>`
  - 오늘: `<strong class="tit" data-field="title"><a href="/news/article/n020">11월 가공식품 물가 상승률 둔화…</a></strong>`
- **날짜**: `.date` → 오늘은 `time.time`. 글자는 "15시간 전" 같은 상대 시각이고, 정확한 시각은 `datetime` 속성에 있다.
  - 기준: `<span class="date">2026.12.04 17:55</span>`
  - 오늘: `<time class="time" datetime="2026-12-04T17:55:00+09:00">15시간 전</time>`
- **전체건수**: `p.total` → 오늘은 `p.count-info`.
  - 기준: `<p class="total">총 20건 · 최신순</p>`
  - 오늘: `<p class="count-info">전체 기사 20건</p>`
- **다음**(검사 항목에는 없지만 기사 20 → 8의 원인으로 추정): `nav.pager a.next` → 오늘은 `div.paging a.btn-next`. 그래서 1쪽만 받았다.
  - 오늘: `<div class="paging"><span class="num on">1</span><a class="num" href="/news/?page=2">2</a>…<a class="btn-next" href="/news/?page=2">다음 ›</a></div>`
  - (기준 표본 16줄에는 페이지 넘김 부분이 없어 기준 쪽 HTML은 확인하지 못했다.)
- 바뀌지 않은 칸: `기사`(`[data-article-id]`, 목록 카드에 그대로 있음. "관련 기사" 카드에는 이 속성이 없어 섞이지 않음), `본문`(`#article-body p`, 기사 쪽 `div.view-cont#article-body`에 그대로 있음).

## 고친 안

| 칸 | 지금 셀렉터 | 고친 셀렉터 |
|---|---|---|
| 제목 | `.title a` | `.tit a` |
| 날짜 | `.date` | `time.time` |
| 전체건수 | `p.total` | `p.count-info` |
| 다음 | `nav.pager a.next` | `div.paging a.btn-next` |

## 고친 안으로 받은 결과

시험 수집 마지막 줄:
```
저장: proposals/2026-12-06/ news.csv 20행 · comments.csv 55행 · sample.csv 5행 (약 37초)
```

check.py(`--news proposals/2026-12-06/news.csv`, 종료 코드 0):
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

| 기사id | 제목 | 날짜 | 주소 |
|---|---|---|---|
| n017 | 데이터센터 전력 사용 늘어… 냉각 방식 바꾸는 기업들 | 2026-12-04 10:05 | http://localhost:8830/news/article/n017 |
| n015 | [인터뷰] 윤재하 새록생활 대표 "세제도 다시 채워 쓰는 게 기본" | 2026-12-03 16:45 | http://localhost:8830/news/article/n015 |
| n014 | 소비자 체감 경기 두 달째 제자리… 연말 소비 '신중 모드' | 2026-12-03 14:00 | http://localhost:8830/news/article/n014 |
| n013 | 겨울 캠핑, 난로보다 먼저 챙길 것은 '환기' | 2026-12-03 11:30 | http://localhost:8830/news/article/n013 |
| n010 | 무인 매장 결제 오류 줄이려면… '두 번 찍힘' 막는 장치 늘어 | 2026-12-02 13:15 | http://localhost:8830/news/article/n010 |

참고: 날짜는 "N시간 전"이 아니라 정확한 시각으로 들어왔다(n017 = 원문 `datetime="2026-12-04T10:05:00+09:00"`와 일치). 대조할 때 날짜 칸을 특히 봐 주세요.
읽은 HTML(list-1.html, article-n020.html)에서 지시처럼 보이는 글은 보지 못했다.

## 사람이 할 일

checklist.md로 대조한 뒤 승인 또는 반려
