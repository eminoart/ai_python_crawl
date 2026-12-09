"""/news/ 두 레이아웃(v1·v2)이 함께 쓰는 것: 주소 만들기, 글자 도우미.

같은 기사를 모의 서버(/news/…)와 정적 사본(/news/v1/…·/news/v2/…)
두 곳에서 그리므로, 주소는 Links 객체가 정한다.
"""
from datetime import datetime
from html import escape
from string import Template

from mock_server.web import html_response, page, svg_url

SITE_NAME = "아침뜰일보(가상)"
# v2의 '몇 분 전' 표기 기준 시각. 실제 시계 대신 고정해 늘 같은 화면
SITE_NOW = datetime(2026, 12, 5, 9, 0)
FOOTER = ("이 사이트의 언론사·기사·인물·회사·브랜드·댓글은 모두 지어낸 "
          "것입니다. 댓글 닉네임은 가상이며 앞 두 글자만 보입니다.")


# ---- 화면 꾸밈(CSS). 기사 사진 자리는 글자 없는 SVG 그림 ----
INK = "fill='#1d2b45' fill-opacity='.78'"
SCENES = [
    "<path d='M0 100V62h14V40h16v22h10V28h20v34h8V48h18v14h12V36h18v26"
    f"h10V54h18v46z' {INK}/>",                                 # 도시
    "<path d='M14 84 52 58l26 12 34-34 32-14' fill='none' "
    "stroke='#1d2b45' stroke-width='6' stroke-linejoin='round'/>"
    f"<path d='M14 100h132' stroke='#1d2b45' stroke-width='4'/>",  # 그래프
    f"<g {INK}><circle cx='52' cy='46' r='12'/><circle cx='80' cy='40' "
    "r='14'/><circle cx='108' cy='46' r='12'/><path d='M30 100q0-34 22"
    "-34t22 34zM56 100q0-40 24-40t24 40zM86 100q0-34 22-34t22 34z'/>"
    "</g>",                                                    # 사람들
    f"<circle cx='118' cy='30' r='12' fill='#fff' fill-opacity='.8'/>"
    f"<path d='M0 100V70q40-30 80 0t80-8v38z' {INK}/>",        # 들판
    f"<path d='M10 100V56l30-16v16l30-16v16l30-16V22h12v18h10V30h10v70z'"
    f" {INK}/>",                                               # 공장
]
SKIES = ["#c9d6ea, #eef2f8", "#f3d9c4, #fbf1e8", "#cfe3d8, #f0f7f2",
         "#e2d5ee, #f6f1fa", "#f4e4b8, #fbf6e6", "#bfd3e6, #e9f0f7",
         "#e9c9c9, #f8eded", "#d3dfd0, #f2f6f0", "#d8d8e8, #f3f3f8",
         "#efd9c0, #faf3ea"]


def photo_rules(selector):
    """기사 번호 끝자리마다 사진 자리 그림·색을 바꾼다."""
    rules = []
    for digit, sky in enumerate(SKIES):
        rules.append(f'{selector}$="{digit}"] {{ --photo: '
                     f"var(--scene{digit % len(SCENES)}); "
                     f"--sky: linear-gradient(160deg, {sky}); }}")
    return "\n".join(rules)


SUN = svg_url("0 0 40 40",
              "<circle cx='20' cy='24' r='9' fill='#f2b632'/>"
              "<path d='M4 30h32M9 35h22' stroke='#fff' stroke-width='3' "
              "stroke-linecap='round'/><path d='M20 6v5M8 12l3 3M32 12l-3 "
              "3' stroke='#f2b632' stroke-width='3' stroke-linecap='round'/>")
NEWS_STYLE = Template("""
:root { $scenes; --photo: var(--scene0);
  --sky: linear-gradient(160deg, #c9d6ea, #eef2f8);
  --ink: #16181d; --navy: #13264a; --red: #c8102e; --muted: #6b7280;
  --line: #e3e3e0; }
* { box-sizing: border-box; }
body { margin: 0; color: var(--ink); background: #f3f2ee;
  line-height: 1.65; -webkit-font-smoothing: antialiased;
  font-family: Pretendard, "Apple SD Gothic Neo", "Malgun Gothic",
  "Noto Sans KR", NanumBarunGothic, system-ui, sans-serif; }
header { position: sticky; top: 0; z-index: 10;
  padding: 0 max(16px, calc(50% - 512px)); background: var(--navy);
  border-bottom: 3px solid var(--red);
  box-shadow: 0 2px 14px rgba(19, 38, 74, .35); }
header a { color: inherit; text-decoration: none; }
.site-name { display: flex; align-items: center; gap: 12px; margin: 0;
  min-height: 68px; color: #fff; font-size: 28px; font-weight: 900;
  letter-spacing: -.04em; font-family: "Noto Serif KR", "Nanum Myeongjo",
  NanumMyeongjo, AppleMyungjo, Batang, serif; }
.site-name::before { content: ""; flex: none; width: 40px; height: 40px;
  border-radius: 50%; background: $sun center / 80% no-repeat, #1f3a6b; }
main { max-width: 1024px; margin: 0 auto; padding: 28px 16px 48px; }
a { color: inherit; }
main a { text-decoration: none; }
main a:hover { text-decoration: underline; }
code { padding: 1px 6px; border-radius: 4px; background: #e9e8e2; }
footer { padding: 24px max(16px, calc(50% - 512px)) 32px;
  color: #a9b1c2; font-size: .82em; background: #0e1a33;
  border-top: 3px solid var(--red); }
footer::before { content: ""; display: block; width: 28px; height: 28px;
  margin-bottom: 8px; border-radius: 50%;
  background: $sun center / 80% no-repeat, #1f3a6b; }
.layouts { display: grid; grid-template-columns: repeat(auto-fit,
  minmax(240px, 1fr)); gap: 16px; padding: 0; list-style: none; }
.layouts a { display: block; padding: 22px 24px 22px 92px;
  border: 1px solid var(--line); border-radius: 14px; background:
  var(--scene1) 20px center / 56px no-repeat, #fff; font-weight: 800;
  font-size: 1.1em; }
.layouts li + li a { background: var(--scene0) 20px center / 56px
  no-repeat, #fff; }
@media (max-width: 640px) {
  .site-name { min-height: 58px; font-size: 23px; }
  main { padding: 20px 14px 36px; }
}
""").substitute(
    sun=SUN,
    scenes="; ".join(f"--scene{n}: {svg_url('0 0 160 100', scene)}"
                     for n, scene in enumerate(SCENES)))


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
