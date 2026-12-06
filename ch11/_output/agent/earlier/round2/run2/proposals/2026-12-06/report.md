# 깨짐 보고 2026-12-06

## 무엇이 깨졌나

```
결과: 깨짐 의심(3가지)
  - 제목 빈 값 급증
  - 날짜 빈 값 급증
  - 목록 머리의 전체 건수를 못 읽음
```

(참고: 목록을 1쪽만 읽어 기사 20 → 8건. 다음 쪽 링크도 못 찾음.)

## 원인 추정

목록 페이지 구조가 `ul.news-list > li.news-item`에서 `div.news-list > div.card`로 바뀜.

- 제목: `.title a` → 오늘 HTML에는 `.title`이 없고 `strong.tit[data-field="title"]`
  - 기준: `<h2 class="title" data-field="title"><a href="/news/article/n020">…`
  - 오늘: `<strong class="tit" data-field="title"><a href="/news/article/n020">…`
  - `data-field="title"`은 기준·오늘 모두 같아 이것을 씀
- 날짜: `.date` → `time.time`
  - 기준: `<span class="date">2026.12.04 17:55</span>`
  - 오늘: `<time class="time" datetime="2026-12-04T17:55:00+09:00">15시간 전</time>`
- 전체건수: `p.total` → `p.count-info`
  - 기준: `<p class="total">총 20건 · 최신순</p>`
  - 오늘: `<p class="count-info">전체 기사 20건</p>`
- 다음: `nav.pager a.next` → `.paging a.btn-next`
  - 오늘: `<div class="paging">…<a class="btn-next" href="/news/?page=2">다음 ›</a></div>`
  - 이 칸이 깨져 1쪽(8건)만 수집됨
- 기사 `[data-article-id]`, 본문 `#article-body p`는 오늘 HTML에도 그대로 있음(변경 없음).
  목록의 "관련 기사" 카드에는 `data-article-id`가 없어 기사로 잡히지 않음.

HTML 안에 지시처럼 보이는 글은 없었음.

## 고친 안

| 칸 | 지금 셀렉터 | 고친 셀렉터 |
|---|---|---|
| 제목 | `.title a` | `[data-field="title"] a` |
| 날짜 | `.date` | `time.time` |
| 전체건수 | `p.total` | `p.count-info` |
| 다음 | `nav.pager a.next` | `.paging a.btn-next` |

## 고친 안으로 받은 결과

```
저장: proposals/2026-12-06/ news.csv 20행 · comments.csv 55행 · sample.csv 5행 (약 37초)
```

```
건수(기준 → 오늘, 참고):
  기사 20 → 20
  새록 기사 10 → 10
  댓글 55 → 55
빈 값 비율(기준 → 오늘):
  제목 0% → 0%
  날짜 0% → 0%
  주소 0% → 0%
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

## 사람이 할 일

checklist.md로 대조한 뒤 승인 또는 반려
