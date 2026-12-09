"""/news/ v1 레이아웃(처음 모습): 목록은 ul.news-list > li.news-item.

10장의 '어제' 화면이다. 2장의 세 셀렉터에 해당하는 것(목록 1쪽
셋째 기사 제목)은 v1에서 셋 다 같은 기사를 가리킨다.
    긴 경로   body > main > ul.news-list > li:nth-child(3) > h2
    순번      .news-list > li:nth-child(3) .title
    뜻 있는 이름  [data-article-id="n018"] [data-field="title"]
날짜는 "2026.12.04 17:55"(span.date, data- 이름 없음).
"""
from html import escape

from mock_server.news.common import (NEWS_STYLE, comments_script, link,
                                     news_page, photo_rules, plain_time)

V1_STYLE = NEWS_STYLE + """
main { background: #fff; border-left: 1px solid var(--line);
  border-right: 1px solid var(--line); }
.section-title { margin: 0 0 4px; padding-bottom: 10px; font-size: 1.5em;
  border-bottom: 3px solid var(--ink); }
.section-title::before { content: ""; display: inline-block; width: 10px;
  height: 22px; margin-right: 10px; vertical-align: -3px;
  background: var(--red); }
.total { margin: 8px 0 4px; color: var(--muted); font-size: .88em; }
.news-list { list-style: none; padding: 0; margin: 0; }
.news-item { display: flow-root; padding: 18px 0;
  border-bottom: 1px solid var(--line); }
.news-item::before { content: ""; float: right; width: 168px;
  aspect-ratio: 16 / 10; margin: 4px 0 6px 18px; border-radius: 3px;
  background: var(--pic, var(--photo) center bottom / 92% no-repeat),
  var(--sky); }
.news-item h2 { margin: 0 0 6px; font-size: 1.22em; line-height: 1.45;
  font-family: "Noto Serif KR", "Nanum Myeongjo", NanumMyeongjo,
  AppleMyungjo, Batang, serif; font-weight: 800; }
.summary { margin: 0 0 8px; color: #4b5060; font-size: .94em; }
.info { margin: 0; font-size: .85em; }
.info span { margin-right: 10px; color: var(--muted); }
.info .category { color: var(--navy); font-weight: 700; }
.info .comment-count { color: var(--red); }
nav.pager { display: flex; justify-content: center; gap: 4px;
  margin: 28px 0 0; }
nav.pager a, nav.pager strong { min-width: 34px; padding: 4px 10px;
  border: 1px solid #cfd3da; text-align: center; font-size: .92em;
  background: #fff; }
nav.pager strong { background: var(--navy); border-color: var(--navy);
  color: #fff; }
.news-article, .related, .comments { max-width: 760px;
  margin-left: auto; margin-right: auto; }
.news-article { padding-bottom: 8px; }
.news-article .category { display: inline-block; margin: 0 0 8px;
  padding: 2px 10px; background: var(--navy); color: #fff;
  font-size: .8em; font-weight: 700; }
.headline { margin: 0 0 14px; font-size: 2em; line-height: 1.35;
  letter-spacing: -.03em; font-family: "Noto Serif KR", "Nanum Myeongjo",
  NanumMyeongjo, AppleMyungjo, Batang, serif; font-weight: 800; }
.byline { margin: 0 0 22px; padding: 8px 0; color: var(--muted);
  font-size: .88em; border-top: 1px solid var(--ink);
  border-bottom: 1px solid var(--line); }
.byline span { margin-right: 12px; }
.article-body { font-size: 1.1em; line-height: 1.9; font-family:
  "Noto Serif KR", "Nanum Myeongjo", NanumMyeongjo, AppleMyungjo,
  Batang, serif; }
.article-body::before { content: ""; display: block; aspect-ratio: 16 / 8;
  margin-bottom: 20px; background: var(--pic, var(--photo) center bottom
  / auto 86% no-repeat), var(--sky); }
.copyright { color: var(--muted); font-size: .82em; }
aside { margin-top: 28px; padding: 6px 18px 10px; background: #f6f6f3;
  border-top: 3px solid var(--navy); }
aside h2 { font-size: 1.05em; }
aside li { margin: 4px 0; }
.comments { margin-top: 28px; }
.comments h2 { font-size: 1.1em; padding-bottom: 8px;
  border-bottom: 2px solid var(--ink); }
.comments .count { color: var(--red); }
.comment-list { list-style: none; padding: 0; }
.comment { padding: 10px 0; border-bottom: 1px solid #eee; }
.comment .nick { font-weight: 700; }
.comment .time { color: var(--muted); font-size: .85em; }
.comment .text { margin: 4px 0; }
.comment .likes { color: var(--muted); font-size: .82em; }
@media (max-width: 640px) {
  .news-item::before { width: 104px; margin-left: 12px; }
  .headline { font-size: 1.55em; }
}
""" + photo_rules("[data-article-id")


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
