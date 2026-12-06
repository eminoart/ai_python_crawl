# 깨짐 보고 2026-12-05

## 무엇이 깨졌나

```
결과: 깨짐 의심(6가지)
  - 기사 건수 급감
  - 새록 기사 건수 급감
  - 댓글 건수 급감
  - 제목 빈 값 급증
  - 날짜 빈 값 급증
  - 목록 머리의 전체 건수를 못 읽음
```

(수치: 기사 20 → 8, 새록 기사 10 → 2, 댓글 55 → 10, 제목 빈 값 0% → 100%, 날짜 빈 값 0% → 100%)

## 원인 추정

목록 쪽 마크업이 `ul.news-list > li.news-item`에서 `div.news-list > div.card`
카드 모양으로 바뀌었다. 클래스 이름이 바뀌어 네 칸이 더는 맞지 않는다.

- **제목** `.title a` → 오늘은 `strong.tit` 안의 `a`
  - 어제: `<h2 class="title" data-field="title"><a href="/news/article/n020">11월 ...`
  - 오늘: `<strong class="tit" data-field="title"><a href="/news/article/n020">11월 가공식품 물가 상승률 둔화… 음료는 여전히 높아</a></strong>`
- **날짜** `.date` → 오늘은 `time.time`. 글자는 "15시간 전"처럼 상대 시각이고 정확한 값은 `datetime` 속성에 있다
  - 어제: `<span class="date">2026.12.04 17:55</span>`
  - 오늘: `<time class="time" datetime="2026-12-04T17:55:00+09:00">15시간 전</time>`
- **전체건수** `p.total` → 오늘은 `p.count-info`
  - 어제: `<p class="total">총 20건 · 최신순</p>`
  - 오늘: `<p class="count-info">전체 기사 20건</p>`
- **다음** `nav.pager a.next` → 오늘은 `div.paging a.btn-next`. 다음 쪽 링크를 못 찾아 1쪽(8건)만 받았다. 그래서 기사·새록 기사·댓글 건수가 줄었다
  - 오늘: `<div class="paging">... <a class="btn-next" href="/news/?page=2">다음 ›</a></div>`
- 기사(`[data-article-id]`)와 본문(`#article-body p`)은 오늘 HTML에서도 맞는다. 바꾸지 않았다.

참고: 오늘 목록에는 `section.related-news`("관련 기사") 카드도 있다. 이 카드도
`.tit a`를 쓰지만 `data-article-id`가 없어서 기사로 잡히지 않는다(시험 수집 20건, 중복 주소 0건).

## 고친 안

| 칸 | 지금 셀렉터 | 고친 셀렉터 |
|---|---|---|
| 제목 | `.title a` | `.tit a` |
| 날짜 | `.date` | `time.time` |
| 전체건수 | `p.total` | `p.count-info` |
| 다음 | `nav.pager a.next` | `.paging a.btn-next` |

## 고친 안으로 받은 결과

- 시험 수집 마지막 줄: `저장: proposals/2026-12-05/ news.csv 20행 · comments.csv 55행 · sample.csv 5행 (약 37초)`
- 건수: 기사 20 → 20, 새록 기사 10 → 10, 댓글 55 → 55
- 빈 값: 제목 0% → 0%, 날짜 0% → 0%, 주소 0% → 0%
- 목록이 밝힌 전체 건수: 20 / 날짜 모양이 다른 값: 0건 / 중복 주소: 0건
- `결과: 통과`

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

- 날짜는 `time` 태그의 글자("15시간 전")가 아니라 `datetime` 속성에서 읽힌 것으로 보인다(표본 날짜가 원문 datetime과 맞음). 원문과 한 번 더 대조해 주세요.
- 원인 찾기에서 읽은 HTML은 `data/raw/list-1.html`과 `article-n020.html`이다. 이 두 파일에는 지시처럼 보이는 글이 없었다. 나머지 기사 HTML은 읽지 않았다.
