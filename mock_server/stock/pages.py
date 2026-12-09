"""/stock/ 화면(HTML)을 만든다. 데이터 글자는 모두 이스케이프한다."""
from datetime import date
from html import escape
from string import Template

from mock_server.web import html_response, page, svg_url

SITE_NAME = "시세나루(가상)"
FOOTER = ("이 사이트의 회사·종목·시세·공시는 모두 지어낸 것입니다. "
          "실제 투자 정보가 아닙니다. · "
          '<a href="/stock/openapi/">OpenAPI 안내</a>')
WEEKDAYS = "월화수목금토일"

# ---- 화면 꾸밈(CSS): 증권 포털 느낌. 그림은 글자 없는 SVG ----
LOGO = svg_url("0 0 40 40",
               "<rect width='40' height='40' rx='10' fill='#2f6fed'/>"
               "<path d='M12 11v18M20 8v24M28 14v14' stroke='#fff' "
               "stroke-width='2'/><rect x='9' y='15' width='6' height='9' "
               "fill='#ff5a5a'/><rect x='17' y='12' width='6' height='13' "
               "fill='#fff'/><rect x='25' y='17' width='6' height='7' "
               "fill='#7fb2ff'/>")
WAVE = svg_url("0 0 400 60",
               "<path d='M0 46 40 38l30 8 40-20 34 10 40-26 36 14 34-8 40 "
               "18 40-30 46 8' fill='none' stroke='#fff' "
               "stroke-opacity='.18' stroke-width='3'/>")


def chart(color):
    """종목 상세의 가격 흐름 그림(장식). 오르면 빨강, 내리면 파랑."""
    heights = [70, 62, 66, 48, 54, 40, 46, 30, 36, 22, 28, 18, 24]
    if color == "#1f5fd6":  # 내린 종목은 위아래를 뒤집는다
        heights = [90 - h for h in heights]
    points = " ".join(f"{n * 50} {h}" for n, h in enumerate(heights))
    return svg_url("0 0 600 90",
                   f"<polyline points='{points}' fill='none' "
                   f"stroke='{color}' stroke-width='2.5'/>"
                   f"<polygon points='{points} 600 90 0 90' "
                   f"fill='{color}' fill-opacity='.08'/>")


MENU_ICONS = [
    "<path d='M6 30h28M10 26V16M17 26V10M24 26V18M31 26V13' "
    "stroke='#13265c' stroke-width='3' stroke-linecap='round'/>",
    "<path d='M11 6h14l6 6v22H11z' fill='none' stroke='#13265c' "
    "stroke-width='2.6'/><path d='M15 18h12M15 23h12M15 28h8' "
    "stroke='#13265c' stroke-width='2.4'/>",
    "<path d='M14 12 7 20l7 8M26 12l7 8-7 8' fill='none' "
    "stroke='#13265c' stroke-width='3' stroke-linecap='round'/>",
]
STOCK_STYLE = Template("""
:root { --navy: #0b1f4b; --blue: #2f6fed; --up: #e0262f; --down: #1f5fd6;
  --ink: #1b2233; --muted: #6b7385; --line: #e4e8f0; --soft: #f5f7fb; }
* { box-sizing: border-box; }
body { margin: 0; color: var(--ink); background: #eef1f6;
  line-height: 1.6; -webkit-font-smoothing: antialiased;
  font-family: Pretendard, "Apple SD Gothic Neo", "Malgun Gothic",
  "Noto Sans KR", NanumBarunGothic, system-ui, sans-serif; }
header { position: sticky; top: 0; z-index: 10;
  padding: 0 max(16px, calc(50% - 540px));
  background: $wave right center / 420px 60px no-repeat,
  linear-gradient(90deg, #0b1f4b, #16357a);
  box-shadow: 0 2px 12px rgba(11, 31, 75, .35); }
header a { color: inherit; text-decoration: none; }
.site-name { display: flex; align-items: center; gap: 10px; margin: 0;
  min-height: 60px; color: #fff; font-size: 1.2em; font-weight: 800;
  letter-spacing: -.02em; }
.site-name::before { content: ""; width: 34px; height: 34px;
  background: $logo center / contain no-repeat; }
main { max-width: 1080px; margin: 22px auto; padding: 24px 28px 28px;
  overflow-x: auto; background: #fff; border: 1px solid var(--line);
  border-radius: 14px; box-shadow: 0 2px 10px rgba(11, 31, 75, .05); }
main a { color: var(--ink); text-decoration: none; }
main a:hover { color: var(--blue); text-decoration: underline; }
h1 { margin: 0 0 6px; font-size: 1.5em; letter-spacing: -.03em; }
h2 { margin: 26px 0 10px; font-size: 1.12em; padding-left: 10px;
  border-left: 4px solid var(--navy); }
.date { margin: 0 0 4px; color: var(--muted); font-size: .88em; }
.total { margin: 0 0 14px; color: var(--muted); font-size: .88em; }
table { width: 100%; border-collapse: collapse;
  font-variant-numeric: tabular-nums; font-size: .93em; }
th, td { padding: 9px 12px; border-bottom: 1px solid var(--line); }
thead th, table.endpoints th, table.params th, table.errors th {
  background: var(--soft); color: #4a5368; font-size: .88em;
  font-weight: 700; border-top: 2px solid var(--navy); }
tbody tr:nth-child(even) td { background: #fafbfd; }
tbody tr:hover td { background: #eef4ff; }
th { text-align: left; }
td.num, td.price, td.change, td.rate, td.volume { text-align: right; }
table.quotes, table.disclosures { min-width: 620px; }
table.quotes th, table.quotes td, td.time { white-space: nowrap; }
td.code { color: var(--muted); font-size: .9em; }
td.name a { font-weight: 700; }
td.price { font-weight: 700; }
.up { color: var(--up); } .down { color: var(--down); }
.flat { color: var(--muted); }
td.rate.up, td.rate.down { font-weight: 700; }
nav.pager { display: flex; flex-wrap: wrap; justify-content: center;
  gap: 4px; margin: 22px 0 6px; }
nav.pager a, nav.pager strong { min-width: 34px; margin: 0;
  padding: 4px 10px; border: 1px solid var(--line); border-radius: 6px;
  text-align: center; font-size: .9em; }
nav.pager strong { background: var(--navy); border-color: var(--navy);
  color: #fff; }
.page-info { margin: 0; text-align: center; color: var(--muted);
  font-size: .85em; }
.menu { display: grid; grid-template-columns: repeat(auto-fit,
  minmax(200px, 1fr)); gap: 14px; margin: 22px 0; padding: 0;
  list-style: none; }
.menu a { display: flex; align-items: center; gap: 14px; padding: 20px;
  border: 1px solid var(--line); border-radius: 14px; font-weight: 800;
  font-size: 1.05em; background: var(--soft); }
.menu a::before { content: ""; flex: none; width: 44px; height: 44px;
  border-radius: 12px; background: var(--icon) center / 72% no-repeat,
  #dfe8fb; }
.menu li:nth-child(1) { --icon: $menu0; }
.menu li:nth-child(2) { --icon: $menu1; }
.menu li:nth-child(3) { --icon: $menu2; }
.notice, p.empty { padding: 12px 16px; border-radius: 10px;
  background: #fff7e6; border: 1px solid #ffe1a6; color: #6b4e16;
  font-size: .9em; }
.stock-detail { display: flex; flex-direction: column; }
.stock-detail::after { content: ""; order: 6; aspect-ratio: 600 / 110;
  margin: 14px 0 6px; border-radius: 12px; border: 1px solid var(--line);
  background: $chart_up center / 100% 100% no-repeat,
  repeating-linear-gradient(0deg, #f0f2f7 0 1px, transparent 1px 30px),
  #fff; }
.stock-detail:has(.price .down)::after { background: $chart_down center
  / 100% 100% no-repeat, repeating-linear-gradient(0deg, #f0f2f7 0 1px,
  transparent 1px 30px), #fff; }
.stock-detail .sector { order: 1; align-self: flex-start; margin: 0;
  padding: 1px 10px; border-radius: 999px; background: #e7eefc;
  color: var(--blue); font-size: .8em; font-weight: 700; }
.stock-detail h1 { order: 2; margin: 8px 0 0; font-size: 1.7em; }
.stock-detail .code { order: 3; margin: 0; color: var(--muted);
  font-size: .9em; }
.stock-detail .price { order: 4; margin: 10px 0 0; font-size: 1.15em;
  font-variant-numeric: tabular-nums; }
.stock-detail .price .now { margin-right: 10px; font-size: 2.1em;
  letter-spacing: -.03em; }
.stock-detail .price:has(.up) .now { color: var(--up); }
.stock-detail .price:has(.down) .now { color: var(--down); }
.stock-detail .price span { margin-right: 8px; font-weight: 700; }
.stock-detail > .date { order: 5; }
dl.info { order: 7; display: grid; grid-template-columns: repeat(3,
  max-content minmax(0, 1fr)); margin: 10px 0 0;
  border-top: 2px solid var(--navy); font-variant-numeric: tabular-nums; }
dl.info dt, dl.info dd { margin: 0; padding: 9px 12px;
  border-bottom: 1px solid var(--line); font-size: .92em; }
dl.info dt { color: var(--muted); background: var(--soft); }
dl.info dd { text-align: right; font-weight: 700; }
dl.info .upper-limit { color: var(--up); }
dl.info .lower-limit { color: var(--down); }
.recent-disclosures { order: 8; }
.recent-disclosures ul, .disclosure .body ul { padding-left: 18px; }
.recent-disclosures li { padding: 4px 0; }
.time, td.time { color: var(--muted); font-size: .88em;
  font-variant-numeric: tabular-nums; }
.recent-disclosures .time { margin-right: 6px; }
td.title a { font-weight: 600; }
td.submitter { color: var(--muted); }
.disclosure .title { padding-bottom: 12px;
  border-bottom: 2px solid var(--navy); }
dl.meta { display: grid; grid-template-columns: max-content 1fr;
  gap: 6px 18px; margin: 14px 0; padding: 14px 18px; border-radius: 10px;
  background: var(--soft); font-size: .92em; }
dl.meta dt { color: var(--muted); }
dl.meta dd { margin: 0; font-weight: 600; }
.disclosure .body { line-height: 1.8; }
.unit { margin: 16px 0 4px; text-align: right; color: var(--muted);
  font-size: .82em; }
table.form { border-top: 2px solid var(--navy); }
table.form th { width: 34%; background: var(--soft); color: #4a5368;
  font-weight: 600; }
table.form td { text-align: right; }
code { padding: 2px 6px; border-radius: 5px; background: #eef1f6;
  color: #0b3a9e; font-size: .92em; }
.api-key { font-weight: 700; }
pre { overflow-x: auto; padding: 14px 16px; border-radius: 10px;
  background: #0b1f4b; color: #dce6ff; font-size: .88em; }
main > article + p a { display: inline-block; margin-top: 8px;
  padding: 8px 18px; border-radius: 8px; background: var(--navy);
  color: #fff; font-weight: 700; text-decoration: none; }
footer { padding: 18px max(16px, calc(50% - 540px)) 26px;
  color: #9aa6c2; font-size: .82em; background: #0b1f4b; }
footer a { color: #cdd9ff; }
@media (max-width: 640px) {
  main { margin: 12px 8px; padding: 18px 14px; }
  th, td { padding: 7px 8px; }
  dl.info { grid-template-columns: max-content minmax(0, 1fr); }
  .stock-detail .price .now { font-size: 1.8em; }
}
""").substitute(wave=WAVE, logo=LOGO, chart_up=chart("#e0262f"),
                chart_down=chart("#1f5fd6"),
                **{f"menu{n}": svg_url("0 0 40 40", icon)
                   for n, icon in enumerate(MENU_ICONS)})


def stock_page(status, title, body, headers=None):
    html = page(title, body, SITE_NAME, FOOTER, STOCK_STYLE)
    return html_response(status, html, headers)


def korean_date(text):
    day = date.fromisoformat(text)
    weekday = WEEKDAYS[day.weekday()]
    return f"{day.year}년 {day.month}월 {day.day}일({weekday})"


def change_texts(stock):
    """(색 클래스, 전일 대비 글자, 등락률 글자)."""
    change, rate = stock["change"], stock["change_rate"]
    if change > 0:
        return "up", f"▲ {change:,}", f"+{rate:.2f}%"
    if change < 0:
        return "down", f"▼ {-change:,}", f"{rate:.2f}%"
    return "flat", "0", "0.00%"


def pager(base, number, last):
    links = []
    if number > 1:
        links.append(f'<a class="prev" href="{base}?page={number - 1}">'
                     "이전</a>")
    for n in range(1, last + 1):
        if n == number:
            links.append(f'<strong class="current">{n}</strong>')
        else:
            links.append(f'<a class="page" href="{base}?page={n}">{n}</a>')
    if number < last:
        links.append(f'<a class="next" href="{base}?page={number + 1}">'
                     "다음</a>")
    return (f'<nav class="pager">{" ".join(links)}</nav>\n'
            f'<p class="page-info">{number} / {last}쪽</p>')


def home(site):
    body = f"""<h1>시세나루</h1>
<p class="date">{korean_date(site.date)} 장 마감 기준</p>
<ul class="menu">
<li><a href="/stock/quotes">전체 종목 시세</a></li>
<li><a href="/stock/disclosures">공시</a></li>
<li><a href="/stock/openapi/">OpenAPI 안내</a></li>
</ul>
<p class="notice">많은 페이지를 자동으로 받아 가려면 OpenAPI를 이용해
주세요. 짧은 시간에 요청이 많으면 접속이 잠시 제한될 수 있습니다.</p>"""
    return stock_page(200, "첫 화면", body)


def quote_row(stock):
    color, change, rate = change_texts(stock)
    code = escape(stock["code"])
    return (f'<tr data-code="{code}"><td class="code">{code}</td>'
            f'<td class="name"><a href="/stock/item/{code}">'
            f'{escape(stock["name"])}</a></td>'
            f'<td class="price">{stock["close"]:,}</td>'
            f'<td class="change {color}">{change}</td>'
            f'<td class="rate {color}">{rate}</td>'
            f'<td class="volume">{stock["volume"]:,}</td></tr>')


def quotes(site, rows, number):
    body_rows = "\n".join(quote_row(stock) for stock in rows)
    body = f"""<h1>전체 종목 시세</h1>
<p class="date">{site.date} 장 마감 기준</p>
<p class="total">총 {len(site.stocks)}종목 · 종목코드순</p>
<table class="quotes">
<thead><tr><th>종목코드</th><th>종목명</th><th>종가</th><th>전일 대비</th>
<th>등락률</th><th>거래량</th></tr></thead>
<tbody>
{body_rows}
</tbody>
</table>
{pager("/stock/quotes", number, site.quote_pages)}"""
    return stock_page(200, f"전체 종목 시세 {number}쪽", body)


def info_rows(stock):
    million = (stock["trade_value"] + 500_000) // 1_000_000
    pairs = [
        ("전일 종가", "prev-close", f'{stock["prev_close"]:,}'),
        ("시가", "open", f'{stock["open"]:,}'),
        ("고가", "high", f'{stock["high"]:,}'),
        ("저가", "low", f'{stock["low"]:,}'),
        ("거래량", "volume", f'{stock["volume"]:,}'),
        ("거래대금(백만 원)", "trade-value", f"{million:,}"),
        ("상한가", "upper-limit", f'{stock["upper_limit"]:,}'),
        ("하한가", "lower-limit", f'{stock["lower_limit"]:,}'),
        ("상장주식수", "shares", f'{stock["shares"]:,}'),
    ]
    return "\n".join(f'<dt>{label}</dt><dd class="{css}">{value}</dd>'
                     for label, css, value in pairs)


def recent_list(found):
    if not found:
        return '<p class="empty">최근 공시가 없습니다.</p>'
    items = "\n".join(
        f'<li><span class="time">{d["submitted_at"]}</span> '
        f'<a href="/stock/disclosures/{d["id"]}">{escape(d["title"])}</a>'
        "</li>" for d in found)
    return f"<ul>\n{items}\n</ul>"


def item(site, stock):
    color, change, rate = change_texts(stock)
    found = site.disclosures_of(stock["code"])
    body = f"""<article class="stock-detail" data-code="{stock['code']}">
<p class="sector">{escape(stock['sector'])}</p>
<h1 class="name">{escape(stock['name'])}</h1>
<p class="code">{stock['code']}</p>
<p class="price"><strong class="now">{stock['close']:,}</strong>
<span class="change {color}">{change}</span>
<span class="rate {color}">{rate}</span></p>
<p class="date">{site.date} 장 마감 기준</p>
<dl class="info">
{info_rows(stock)}
</dl>
<section class="recent-disclosures">
<h2>최근 공시</h2>
{recent_list(found)}
</section>
</article>
<p><a href="/stock/quotes">전체 종목 시세로</a></p>"""
    return stock_page(200, stock["name"], body)


def disclosure_row(d):
    return (f'<tr data-id="{d["id"]}">'
            f'<td class="time">{d["submitted_at"]}</td>'
            f'<td class="company"><a href="/stock/item/{d["code"]}">'
            f'{escape(d["name"])}</a></td>'
            f'<td class="title"><a href="/stock/disclosures/{d["id"]}">'
            f'{escape(d["title"])}</a></td>'
            f'<td class="submitter">{escape(d["submitter"])}</td></tr>')


def disclosure_list(site, rows, number):
    body_rows = "\n".join(disclosure_row(d) for d in rows)
    body = f"""<h1>공시 목록</h1>
<p class="total">총 {len(site.disclosures)}건 · 최근순</p>
<table class="disclosures">
<thead><tr><th>제출 일시</th><th>회사</th><th>공시 제목</th>
<th>제출인</th></tr></thead>
<tbody>
{body_rows}
</tbody>
</table>
{pager("/stock/disclosures", number, site.disclosure_pages)}"""
    return stock_page(200, f"공시 목록 {number}쪽", body)


def table_row(cells, tag="td"):
    """첫 칸은 항목 이름(th), 나머지는 값."""
    first, *rest = (escape(cell) for cell in cells)
    values = "".join(f"<{tag}>{value}</{tag}>" for value in rest)
    return f"<tr><th>{first}</th>{values}</tr>"


def block_html(block):
    if block["type"] == "p":
        return f'<p>{escape(block["text"])}</p>'
    rows = [table_row(cells) for cells in block["rows"]]
    if "head" in block:
        rows.insert(0, table_row(block["head"], tag="th"))
    body = "\n".join(rows)
    return (f'<p class="unit">{escape(block["unit"])}</p>\n'
            f'<table class="form">\n{body}\n</table>')


def disclosure(d):
    blocks = "\n".join(block_html(block) for block in d["blocks"])
    body = f"""<article class="disclosure" data-id="{d['id']}">
<h1 class="title">{escape(d['title'])}</h1>
<dl class="meta">
<dt>회사</dt><dd class="company"><a href="/stock/item/{d['code']}">\
{escape(d['name'])}</a></dd>
<dt>종목코드</dt><dd class="code">{d['code']}</dd>
<dt>제출 일시</dt><dd class="submitted">{d['submitted_at']}</dd>
<dt>제출인</dt><dd class="submitter">{escape(d['submitter'])}</dd>
</dl>
<section class="body">
{blocks}
</section>
</article>
<p><a href="/stock/disclosures">공시 목록으로</a></p>"""
    return stock_page(200, f"{d['name']} {d['title']}", body)


def too_many(retry_after):
    body = f"""<h1>요청이 너무 많습니다</h1>
<p>짧은 시간에 요청이 많아 잠시 응답을 멈췄습니다.
{retry_after}초 뒤에 다시 시도해 주세요.</p>
<p>자동으로 모으려면 <a href="/stock/openapi/">OpenAPI</a>를 이용해
주세요.</p>"""
    return stock_page(429, "429", body, {"Retry-After": str(retry_after)})


def forbidden():
    body = """<h1>접근이 막혔습니다</h1>
<p>짧은 시간에 자동 요청이 계속되어 접근을 막았습니다.</p>
<p>자동으로 모으려면 <a href="/stock/openapi/">OpenAPI</a>를 이용해
주세요.</p>"""
    return stock_page(403, "403", body)


def missing():
    body = "<h1>페이지를 찾을 수 없습니다</h1><p>주소를 확인하세요.</p>"
    return stock_page(404, "404", body)


def openapi_docs(site, key, daily_limit):
    body = f"""<h1>시세나루 OpenAPI (가상)</h1>
<p>시세를 자동으로 모으려면 화면 대신 이 API를 쓰세요. 화면 주소의
요청 제한(429·403)은 걸지 않습니다. 대신 인증키가 필요하고, 하루 호출
수에 한도가 있습니다.</p>
<h2>인증키</h2>
<p>실습용 인증키: <code class="api-key">{key}</code></p>
<p>책 실습을 위해 공개한 키입니다. 실제 서비스의 인증키는 이렇게
공개하지 않으며, 남에게 보여 주지 않습니다.</p>
<h2>주소</h2>
<table class="endpoints">
<tr><th>주소</th><th>내용</th></tr>
<tr><td><code>GET /stock/openapi/v1/quotes</code></td>
<td>전체 종목 시세({site.date} 장 마감 기준)</td></tr>
<tr><td><code>GET /stock/openapi/v1/disclosures</code></td>
<td>공시 목록(본문 제외, 최근순)</td></tr>
</table>
<h2>매개변수</h2>
<table class="params">
<tr><th>이름</th><th>설명</th></tr>
<tr><td><code>api_key</code></td><td>인증키(필수)</td></tr>
<tr><td><code>page</code></td><td>쪽 번호(기본 1)</td></tr>
<tr><td><code>per_page</code></td><td>한 쪽 건수(기본 20, 최대 100)</td>
</tr>
</table>
<h2>예</h2>
<pre>/stock/openapi/v1/quotes?api_key={key}&amp;page=1&amp;per_page=20</pre>
<h2>오류 응답</h2>
<table class="errors">
<tr><th>상태 코드</th><th>error.code</th><th>뜻</th></tr>
<tr><td>400</td><td>BAD_PARAMETER</td><td>page·per_page 값이 잘못됨</td></tr>
<tr><td>401</td><td>MISSING_KEY</td><td>api_key가 없음</td></tr>
<tr><td>401</td><td>INVALID_KEY</td><td>등록되지 않은 인증키</td></tr>
<tr><td>404</td><td>NOT_FOUND</td><td>없는 API 주소</td></tr>
<tr><td>429</td><td>DAILY_LIMIT</td>
<td>하루 호출 한도({daily_limit:,}회)를 다 씀. 다음 날 다시</td></tr>
</table>"""
    return stock_page(200, "OpenAPI 안내", body)
