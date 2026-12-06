"""/news/ v1 레이아웃(처음 모습): 목록은 ul.news-list > li.news-item.

10장의 '어제' 화면이다. 2장의 세 셀렉터에 해당하는 것(목록 1쪽
셋째 기사 제목)은 v1에서 셋 다 같은 기사를 가리킨다.
    긴 경로   body > main > ul.news-list > li:nth-child(3) > h2
    순번      .news-list > li:nth-child(3) .title
    뜻 있는 이름  [data-article-id="n018"] [data-field="title"]
날짜는 "2026.12.04 17:55"(span.date, data- 이름 없음).
"""
from html import escape

from mock_server.news.common import (comments_script, link, news_page,
                                     plain_time)
from mock_server.web import STYLE

V1_STYLE = STYLE + """
.news-list { list-style: none; padding: 0; }
.news-item { border-bottom: 1px solid #ddd; padding: 8px 0; }
.news-item h2 { font-size: 1.15em; margin: 0; }
.info span { margin-right: 8px; color: #666; font-size: 0.9em; }
aside { margin-top: 24px; background: #f7f7f7; padding: 8px 16px; }
.comment { border-bottom: 1px solid #eee; padding: 4px 0; }
"""


def item(article, links, comment_count):
    aid = article["id"]
    return f"""<li class="news-item" data-article-id="{aid}">
<h2 class="title" data-field="title">\
{link(links.article(aid), article["title"])}</h2>
<p class="summary">{escape(article["lead"])}</p>
<p class="info"><span class="category">{escape(article["category"])}\
</span> <span class="date">{plain_time(article["published"])}</span> \
<span class="comment-count">댓글 {comment_count}</span></p>
</li>"""


def pager(links, number, last):
    parts = []
    if number > 1:
        parts.append(link(links.list_page(number - 1), "이전", "prev"))
    for n in range(1, last + 1):
        if n == number:
            parts.append(f'<strong class="current">{n}</strong>')
        else:
            parts.append(link(links.list_page(n), str(n), "page"))
    if number < last:
        parts.append(link(links.list_page(number + 1), "다음", "next"))
    return f'<nav class="pager">{" ".join(parts)}</nav>'


def list_page(site, rows, number, links):
    items = "\n".join(item(a, links, site.comment_count(a["id"]))
                      for a in rows)
    body = f"""<h1 class="section-title">최신 기사</h1>
<p class="total">총 {len(site.articles)}건 · 최신순</p>
<ul class="news-list">
{items}
</ul>
{pager(links, number, site.list_pages)}"""
    return news_page(f"최신 기사 {number}쪽", body, V1_STYLE)


RENDER_COMMENT = """  const li = el("li", "comment");
  li.dataset.commentId = c.id;
  li.append(el("span", "nick", c.nickname), " ",
            el("span", "time", c.written_at),
            el("p", "text", c.text),
            el("span", "likes", "공감 " + c.likes));
  return li;"""


def article_page(site, article, links):
    aid = article["id"]
    paragraphs = "\n".join(f"<p>{escape(text)}</p>"
                           for text in article["body"])
    related = "\n".join(
        f"<li>{link(links.article(r), site.by_id[r]['title'])}</li>"
        for r in article["related"])
    body = f"""<article class="news-article" data-article-id="{aid}">
<p class="category">{escape(article["category"])}</p>
<h1 class="headline" data-field="title">{escape(article["title"])}</h1>
<p class="byline"><span class="reporter">{escape(article["reporter"])} \
기자</span> <span class="date">입력 {plain_time(article["published"])}\
</span></p>
<div class="article-body" id="article-body">
{paragraphs}
</div>
<p class="copyright">ⓒ {escape(site.press)}(가상)</p>
</article>
<aside class="related">
<h2>관련 기사</h2>
<ul>
{related}
</ul>
</aside>
<section class="comments" id="comments" data-article-id="{aid}"
 data-api="{links.comments(aid)}">
<h2>댓글 <span class="count">{site.comment_count(aid)}</span></h2>
<ul class="comment-list" data-role="list"></ul>
</section>
{comments_script(RENDER_COMMENT)}"""
    return news_page(article["title"], body, V1_STYLE)
