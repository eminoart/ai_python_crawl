"""/news/ v2 레이아웃(개편 뒤): 같은 기사, 다른 구조.

v1에서 바뀐 것(10장 '어제 되던 코드가 깨질 때' 재료):
- 목록: ul > li 목록이 div 카드로(div.feed-wrap > div.news-list >
  div.card), 카드 안에 div.card-body, 제목 h2.title → strong.tit,
  요약 summary → lead, 날짜 span.date "2026.12.04 17:55" →
  time.time "15시간 전"(상대 표기, SITE_NOW 기준, datetime 속성에 전체
  시각), 쪽 번호 nav.pager → div.paging('다음'은 a.btn-next),
  '총 20건 · 최신순' → '전체 기사 20건'(p.count-info)
- 새로 생긴 '관련 기사' 영역: 기사 목록과 같은 카드 모양
  (div.news-list.related > div.card > div.card-body > strong.tit)에 다른
  쪽의 기사 4건. data-article-id·data-field는 없다(고치는 AI가 기사로
  잘못 잡을 재료)
- 기사: article.news-article → div.view-wrap, h1.headline → h1.tit,
  날짜 "2026.12.04. 오후 5:55" + time[datetime],
  관련 기사가 본문과 같은 class(div.view-cont)의 상자로 본문 바로 아래
- 그대로인 것: data-article-id, 제목의 data-field="title",
  본문의 id="article-body", 댓글 API 주소와 JSON 모양
"""
from html import escape

from mock_server.news.common import (comments_script, dotted_time,
                                     iso_time, link, news_page,
                                     relative_time)
from mock_server.web import STYLE

RELATED_SIZE = 4  # 목록 쪽 '관련 기사' 카드 수
V2_STYLE = STYLE + """
body { max-width: 1040px; background: #fafafa; }
.news-list { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.card { background: #fff; border: 1px solid #e3e3e3; border-radius: 8px;
        padding: 12px; }
.card .tit { display: block; font-size: 1.05em; margin: 0 0 4px; }
.card-meta { color: #777; font-size: 0.85em; }
.card-meta > * { margin-right: 8px; }
.related-news { margin-top: 24px; }
.paging a, .paging span { margin: 0 4px; }
.view-head .tit { font-size: 1.6em; }
.related-box { border-top: 1px dashed #ccc; margin-top: 16px; }
.cmt-item { border-bottom: 1px solid #eee; padding: 6px 0; }
"""


def card(article, links, comment_count, marked=True):
    """기사 카드. marked가 False면 data- 이름 없이(관련 기사 영역)."""
    aid = article["id"]
    when = article["published"]
    card_attr = f' data-article-id="{aid}"' if marked else ""
    title_attr = ' data-field="title"' if marked else ""
    return f"""<div class="card"{card_attr}>
<div class="card-body">
<strong class="tit"{title_attr}>\
{link(links.article(aid), article["title"])}</strong>
<p class="lead">{escape(article["lead"])}</p>
</div>
<div class="card-meta"><span class="cate">{escape(article["category"])}\
</span><time class="time" datetime="{iso_time(when)}">{relative_time(when)}\
</time><span class="cmt">댓글 {comment_count}</span></div>
</div>"""


def paging(links, number, last):
    parts = []
    if number > 1:
        parts.append(link(links.list_page(number - 1), "‹ 이전",
                          "btn-prev"))
    for n in range(1, last + 1):
        if n == number:
            parts.append(f'<span class="num on">{n}</span>')
        else:
            parts.append(link(links.list_page(n), str(n), "num"))
    if number < last:
        parts.append(link(links.list_page(number + 1), "다음 ›",
                          "btn-next"))
    return f'<div class="paging">{"".join(parts)}</div>'


def related(site, rows, links):
    """다른 쪽 기사 중 댓글 많은 4건을 목록과 같은 카드로."""
    shown = {a["id"] for a in rows}
    others = [a for a in site.ranked() if a["id"] not in shown]
    cards = "\n".join(card(a, links, site.comment_count(a["id"]),
                           marked=False)
                      for a in others[:RELATED_SIZE])
    return f"""<section class="related-news">
<h2 class="sec-tit">관련 기사</h2>
<div class="news-list related">
{cards}
</div>
</section>"""


def list_page(site, rows, number, links):
    cards = "\n".join(card(a, links, site.comment_count(a["id"]))
                      for a in rows)
    body = f"""<div class="feed-wrap">
<h1 class="feed-title">오늘의 뉴스</h1>
<p class="count-info">전체 기사 {len(site.articles)}건</p>
<div class="news-list">
{cards}
</div>
{related(site, rows, links)}
{paging(links, number, site.list_pages)}
</div>"""
    return news_page(f"오늘의 뉴스 {number}쪽", body, V2_STYLE)


RENDER_COMMENT = """  const item = el("div", "cmt-item");
  item.dataset.commentId = c.id;
  const user = el("div", "cmt-user");
  user.append(el("strong", "cmt-nick", c.nickname), " ",
              el("span", "cmt-date", c.written_at));
  const like = el("button", "cmt-like", "공감 " + c.likes);
  like.type = "button";
  item.append(user, el("p", "cmt-txt", c.text), like);
  return item;"""


def article_page(site, article, links):
    aid = article["id"]
    when = article["published"]
    paragraphs = "\n".join(f"<p>{escape(text)}</p>"
                           for text in article["body"])
    related = "\n".join(
        f"<p>{link(links.article(r), site.by_id[r]['title'])}</p>"
        for r in article["related"])
    body = f"""<div class="view-wrap" data-article-id="{aid}">
<div class="view-head">
<span class="cate">{escape(article["category"])}</span>
<h1 class="tit" data-field="title">{escape(article["title"])}</h1>
<div class="view-info"><span class="writer">{escape(article["reporter"])} \
기자</span> <time datetime="{iso_time(when)}">{dotted_time(when)}</time>\
</div>
</div>
<div class="view-cont" id="article-body">
{paragraphs}
</div>
<div class="view-cont related-box">
<p class="rel-tit">함께 보면 좋은 기사</p>
{related}
</div>
<p class="copyright">ⓒ {escape(site.press)}(가상)</p>
</div>
<div class="cmt-area" id="comments" data-article-id="{aid}"
 data-api="{links.comments(aid)}">
<h3 class="cmt-tit">댓글 <em class="cmt-num">{site.comment_count(aid)}</em>\
</h3>
<div class="cmt-list" data-role="list"></div>
</div>
{comments_script(RENDER_COMMENT)}"""
    return news_page(article["title"], body, V2_STYLE)
