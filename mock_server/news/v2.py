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

from mock_server.news.common import (NEWS_STYLE, comments_script,
                                     dotted_time, iso_time, link,
                                     news_page, photo_rules, relative_time)

RELATED_SIZE = 4  # 목록 쪽 '관련 기사' 카드 수
V2_STYLE = NEWS_STYLE + """
body { background: #eef0f4; }
header { background: linear-gradient(90deg, #0e1f40, #1b3563); }
main { max-width: 1088px; }
.feed-title { display: inline-block; margin: 0 12px 0 0; font-size: 1.7em;
  letter-spacing: -.04em; }
.feed-title::after { content: ""; display: block; height: 4px;
  margin-top: 2px; border-radius: 2px;
  background: linear-gradient(90deg, var(--red), #f06a7e); }
.count-info { display: inline-block; margin: 0 0 18px; padding: 2px 12px;
  border-radius: 999px; background: #dfe5f0; color: var(--navy);
  font-size: .85em; font-weight: 700; }
.news-list { display: grid; gap: 18px;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); }
.card { display: flex; flex-direction: column; overflow: hidden;
  padding: 0; background: #fff; border: 1px solid #e1e4ea;
  border-radius: 16px; box-shadow: 0 2px 8px rgba(16, 24, 40, .05);
  transition: transform .15s ease, box-shadow .15s ease; }
.card:hover { transform: translateY(-3px);
  box-shadow: 0 14px 28px rgba(16, 24, 40, .12); }
.card::before { content: ""; aspect-ratio: 16 / 9;
  background: var(--pic, var(--photo) center bottom / 88% no-repeat),
  var(--sky); }
.card-body { flex: 1; padding: 14px 18px 6px; }
.card .tit { display: block; margin: 0 0 6px; font-size: 1.08em;
  line-height: 1.45; letter-spacing: -.02em; }
.lead { margin: 0; color: #5b6170; font-size: .9em; }
.card-meta { display: flex; flex-wrap: wrap; align-items: center;
  gap: 6px 10px; padding: 8px 18px 16px; color: #7a8090;
  font-size: .82em; }
.card-meta > * { margin: 0; }
.cate { padding: 1px 9px; border-radius: 999px; background: #e7ecf6;
  color: var(--navy); font-weight: 700; }
.cmt { margin-left: auto; color: var(--red); }
.related-news { margin-top: 36px; padding: 22px; border-radius: 20px;
  background: #e3e7ef; }
.sec-tit { margin: 0 0 14px; font-size: 1.15em; }
.related { grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
  gap: 14px; }
.related .card::before { aspect-ratio: 2 / 1; }
.related .card:nth-child(4n+1) { --photo: var(--scene3); }
.related .card:nth-child(4n+2) { --photo: var(--scene0);
  --sky: linear-gradient(160deg, #f3d9c4, #fbf1e8); }
.related .card:nth-child(4n+3) { --photo: var(--scene2);
  --sky: linear-gradient(160deg, #cfe3d8, #f0f7f2); }
.related .card:nth-child(4n) { --photo: var(--scene4);
  --sky: linear-gradient(160deg, #e2d5ee, #f6f1fa); }
.paging { display: flex; justify-content: center; gap: 6px;
  margin: 30px 0 0; }
.paging a, .paging span { display: inline-flex; align-items: center;
  justify-content: center; min-width: 40px; height: 40px; margin: 0;
  padding: 0 14px; border-radius: 999px; background: #fff;
  border: 1px solid #d9dde5; font-size: .92em; }
.paging .on { background: var(--navy); border-color: var(--navy);
  color: #fff; font-weight: 700; }
.view-wrap, .cmt-area { max-width: 860px; margin-left: auto;
  margin-right: auto; }
.view-wrap { padding: 32px clamp(18px, 5vw, 56px) 24px;
  background: #fff; border-radius: 20px;
  box-shadow: 0 4px 18px rgba(16, 24, 40, .06); }
.view-head .cate { display: inline-block; margin-bottom: 10px; }
.view-head .tit { margin: 0 0 14px; font-size: 2em; line-height: 1.32;
  letter-spacing: -.04em; }
.view-info { padding-bottom: 16px; color: #7a8090; font-size: .88em;
  border-bottom: 1px solid #e6e8ee; }
.view-info .writer { margin-right: 10px; color: var(--ink);
  font-weight: 700; }
.view-cont { font-size: 1.08em; line-height: 1.9; }
#article-body::before { content: ""; display: block; aspect-ratio: 16 / 8;
  margin: 22px 0; border-radius: 14px; background: var(--pic,
  var(--photo) center bottom / auto 86% no-repeat), var(--sky); }
.related-box { margin-top: 26px; padding: 14px 20px; font-size: .95em;
  background: #f4f6fa; border-left: 4px solid var(--navy);
  border-radius: 0 12px 12px 0; }
.rel-tit { margin: 0 0 4px; color: var(--navy); font-weight: 800; }
.related-box p { margin: 4px 0; }
.copyright { color: #9aa0ad; font-size: .82em; }
.cmt-area { margin-top: 20px; padding: 22px clamp(18px, 5vw, 56px);
  background: #fff; border-radius: 20px; }
.cmt-tit { margin: 0 0 8px; font-size: 1.1em; }
.cmt-num { color: var(--red); font-style: normal; }
.cmt-item { padding: 14px 0 12px 48px; position: relative;
  border-bottom: 1px solid #eef0f4; }
.cmt-item::before { content: ""; position: absolute; left: 0; top: 14px;
  width: 36px; height: 36px; border-radius: 50%;
  background: linear-gradient(135deg, #c7d2fe, #a5b4fc); }
.cmt-item:nth-child(3n+2)::before { background: linear-gradient(135deg,
  #fecaca, #fda4af); }
.cmt-item:nth-child(3n)::before { background: linear-gradient(135deg,
  #bbf7d0, #86efac); }
.cmt-nick { margin-right: 6px; }
.cmt-date { color: #9aa0ad; font-size: .85em; }
.cmt-txt { margin: 4px 0 8px; }
.cmt-like { padding: 3px 12px; border: 1px solid #d9dde5;
  border-radius: 999px; background: #fff; color: #5b6170;
  font: inherit; font-size: .82em; cursor: pointer; }
@media (max-width: 640px) {
  .view-head .tit { font-size: 1.55em; }
  .related-news { padding: 16px; }
}
""" + photo_rules("[data-article-id")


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
