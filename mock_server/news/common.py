"""/news/ 두 레이아웃(v1·v2)이 함께 쓰는 것: 주소 만들기, 글자 도우미.

같은 기사를 모의 서버(/news/…)와 정적 사본(/news/v1/…·/news/v2/…)
두 곳에서 그리므로, 주소는 Links 객체가 정한다.
"""
from datetime import datetime
from html import escape

from mock_server.web import html_response, page

SITE_NAME = "아침뜰일보(가상)"
# v2의 '몇 분 전' 표기 기준 시각. 실제 시계 대신 고정해 늘 같은 화면
SITE_NOW = datetime(2026, 12, 5, 9, 0)
FOOTER = ("이 사이트의 언론사·기사·인물·회사·브랜드·댓글은 모두 지어낸 "
          "것입니다. 댓글 닉네임은 가상이며 앞 두 글자만 보입니다.")


class ServerLinks:
    """모의 서버 주소."""

    def list_page(self, number):
        return "/news/" if number == 1 else f"/news/?page={number}"

    def article(self, article_id):
        return f"/news/article/{article_id}"

    def comments(self, article_id):
        return f"/news/api/comments/{article_id}/"


class StaticLinks:
    """정적 사본 주소(/news/v1/…, /news/v2/…). 댓글 API는 함께 쓴다."""

    def __init__(self, layout):
        self.base = f"/news/{layout}/"

    def list_page(self, number):
        return self.base if number == 1 else f"{self.base}page{number}.html"

    def article(self, article_id):
        return f"{self.base}article/{article_id}.html"

    def comments(self, article_id):
        return f"/news/api/comments/{article_id}/"


def news_page(title, body, style):
    html = page(title, body, SITE_NAME, FOOTER, style)
    return html_response(200, html)


def parse_time(text):
    return datetime.strptime(text, "%Y-%m-%d %H:%M")


def iso_time(text):
    """'2026-12-04 17:55' → '2026-12-04T17:55:00+09:00'."""
    return parse_time(text).strftime("%Y-%m-%dT%H:%M:00+09:00")


def dotted_time(text):
    """'2026-12-04 17:55' → '2026.12.04. 오후 5:55'."""
    moment = parse_time(text)
    half = "오전" if moment.hour < 12 else "오후"
    hour = moment.hour % 12 or 12
    return (f"{moment:%Y.%m.%d}. {half} {hour}:{moment:%M}")


def plain_time(text):
    """'2026-12-04 17:55' → '2026.12.04 17:55'(v1 표기)."""
    return parse_time(text).strftime("%Y.%m.%d %H:%M")


def relative_time(text, now=SITE_NOW):
    """기준 시각(now)에서 얼마 전인지: '45분 전'·'3시간 전'·'2일 전'."""
    minutes = int((now - parse_time(text)).total_seconds() // 60)
    if minutes < 60:
        return f"{minutes}분 전"
    if minutes < 24 * 60:
        return f"{minutes // 60}시간 전"
    return f"{minutes // (24 * 60)}일 전"


def link(href, text, css=""):
    attr = f' class="{css}"' if css else ""
    return f'<a{attr} href="{escape(href)}">{escape(text)}</a>'


def comments_script(render):
    """댓글을 API에서 받아 그리는 스크립트. render는 한 건 그리는 JS."""
    return f"""<script>
// 댓글은 HTML에 없고, 이 스크립트가 API에서 쪽마다 받아 그린다
const box = document.querySelector("#comments");
const list = box.querySelector("[data-role=list]");
async function load(page) {{
  const response = await fetch(box.dataset.api + page + ".json");
  const data = await response.json();
  for (const c of data.comments) {{
    list.append(render(c));
  }}
  if (data.has_more) await load(page + 1);
}}
load(1).catch(() => {{
  list.textContent = "댓글을 불러오지 못했습니다.";
}});
function el(tag, css, text) {{
  const node = document.createElement(tag);
  if (css) node.className = css;
  if (text !== undefined) node.textContent = text;
  return node;
}}
function render(c) {{
{render}
}}
</script>"""
