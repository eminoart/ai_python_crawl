"""/stock/ 화면(HTML)을 만든다. 데이터 글자는 모두 이스케이프한다."""
from datetime import date
from html import escape

from mock_server.web import html_response, page

SITE_NAME = "시세나루(가상)"
FOOTER = ("이 사이트의 회사·종목·시세·공시는 모두 지어낸 것입니다. "
          "실제 투자 정보가 아닙니다. · "
          '<a href="/stock/openapi/">OpenAPI 안내</a>')
WEEKDAYS = "월화수목금토일"


def stock_page(status, title, body, headers=None):
    html = page(title, body, SITE_NAME, FOOTER)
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
