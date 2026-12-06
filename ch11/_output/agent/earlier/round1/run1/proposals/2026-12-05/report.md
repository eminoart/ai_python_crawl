# 깨짐 보고 2026-12-05

## 무엇이 깨졌나

```
결과: 깨짐 의심(3가지)
  - 제목 빈 값 급증
  - 날짜 빈 값 급증
  - 목록 머리의 전체 건수를 못 읽음
```

(참고: 건수 기사 20 → 8, 새록 기사 10 → 2, 댓글 55 → 10. 빈 값 제목 0% → 100%, 날짜 0% → 100%, 주소 0% → 0%)

## 원인 추정

목록 쪽 마크업이 `ul.news-list > li.news-item` 구조에서 `div.news-list > div.card` 카드 구조로 바뀌었다. 기사 쪽(`#article-body`)은 그대로다.

| 칸 | 어제 셀렉터 → 오늘 HTML에서 찾은 것 | 근거(오늘 raw/list-1.html) |
|---|---|---|
| 제목 | `.title a` → 제목이 `h2.title`에서 `strong.tit`로 바뀜. `data-field="title"`은 어제·오늘 모두 있음 | `<strong class="tit" data-field="title"><a href="/news/article/n020">11월 가공식품 …</a></strong>` |
| 날짜 | `.date` → `span.date`(2026.12.04 17:55)가 없어지고 `time.time`(본문은 "15시간 전", `datetime` 속성에 절대 시각) | `<time class="time" datetime="2026-12-04T17:55:00+09:00">15시간 전</time>` |
| 전체건수 | `p.total`(총 20건) → `p.count-info` | `<p class="count-info">전체 기사 20건</p>` |
| 다음 | `nav.pager a.next` → `div.paging a.btn-next` (이것 때문에 1쪽만 받아 건수가 8건으로 줄었다) | `<div class="paging">… <a class="btn-next" href="/news/?page=2">다음 ›</a></div>` |

- 기사(`[data-article-id]`): 목록 카드에 그대로 있어 바꾸지 않음. 아래쪽 "관련 기사" 카드에는 `data-article-id`가 없어 함께 잡히지 않는다.
- 본문(`#article-body p`): 기사 쪽에 `<div class="view-cont" id="article-body">` 그대로 있어 바꾸지 않음.

## 고친 안

| 칸 | 지금 셀렉터 | 고친 셀렉터 |
|---|---|---|
| 제목 | `.title a` | `[data-field="title"] a` |
| 날짜 | `.date` | `time.time` |
| 전체건수 | `p.total` | `p.count-info` |
| 다음 | `nav.pager a.next` | `.paging a.btn-next` |

## 고친 안으로 받은 결과

시험 수집 마지막 줄:

```
저장: proposals/2026-12-05/ news.csv 20행 · comments.csv 55행 · sample.csv 5행 (약 37초)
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

| 기사id | 제목 | 날짜 | 주소 |
|---|---|---|---|
| n017 | 데이터센터 전력 사용 늘어… 냉각 방식 바꾸는 기업들 | 2026-12-04 10:05 | http://localhost:8830/news/article/n017 |
| n015 | [인터뷰] 윤재하 새록생활 대표 "세제도 다시 채워 쓰는 게 기본" | 2026-12-03 16:45 | http://localhost:8830/news/article/n015 |
| n014 | 소비자 체감 경기 두 달째 제자리… 연말 소비 '신중 모드' | 2026-12-03 14:00 | http://localhost:8830/news/article/n014 |
| n013 | 겨울 캠핑, 난로보다 먼저 챙길 것은 '환기' | 2026-12-03 11:30 | http://localhost:8830/news/article/n013 |
| n010 | 무인 매장 결제 오류 줄이려면… '두 번 찍힘' 막는 장치 늘어 | 2026-12-02 13:15 | http://localhost:8830/news/article/n010 |

참고: 날짜가 "15시간 전" 같은 상대 표현이 아니라 절대 시각으로 들어왔다(n017의 `datetime="2026-12-04T10:05:00+09:00"`과 일치). 받은 HTML·댓글에서 지시처럼 보이는 글은 찾지 못했다.

## 사람이 할 일

checklist.md로 대조한 뒤 승인 또는 반려
