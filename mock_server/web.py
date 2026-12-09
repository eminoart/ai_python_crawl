"""요청·응답을 담는 작은 상자와 HTML 쪽 틀(모든 무대가 함께 쓴다)."""
import json
from dataclasses import dataclass, field
from html import escape
from http.cookies import CookieError, SimpleCookie
from urllib.parse import parse_qsl, quote

HTML = "text/html; charset=utf-8"
JSON = "application/json; charset=utf-8"
TEXT = "text/plain; charset=utf-8"

STYLE = """
body { font-family: sans-serif; max-width: 960px; margin: 0 auto;
       padding: 16px; line-height: 1.6; color: #222; }
header a { color: inherit; text-decoration: none; }
table { border-collapse: collapse; width: 100%; }
th, td { border-bottom: 1px solid #ddd; padding: 6px 8px; }
td.num, td.price, td.change, td.rate, td.volume { text-align: right; }
.up { color: #c62828; } .down { color: #1565c0; }
nav.pager a, nav.pager strong { margin: 0 4px; }
footer { margin-top: 32px; font-size: 0.85em; color: #666; }
code { background: #f3f3f3; padding: 1px 4px; }
"""


def svg_url(viewbox, shapes):
    """SVG 그림을 CSS url(…) 값으로(그림 파일·외부 주소 없이 쓴다)."""
    svg = (f"<svg xmlns='http://www.w3.org/2000/svg' "
           f"viewBox='{viewbox}'>{shapes}</svg>")
    return ('url("data:image/svg+xml,'
            + quote(svg, safe=" /='(),.-;") + '")')


@dataclass
class Request:
    method: str
    path: str     # 예: /stock/quotes
    query: dict   # 예: {"page": "2"} (같은 이름이 여럿이면 마지막 값)
    client: str   # 요청한 곳의 IP
    headers: dict = field(default_factory=dict)  # 이름은 소문자로
    body: bytes = b""  # POST 본문(9장 로그인 폼)

    def cookie(self, name):
        """요청 Cookie 헤더에서 name의 값. 없으면 None."""
        jar = SimpleCookie()
        try:
            jar.load(self.headers.get("cookie", ""))
        except CookieError:
            return None
        return jar[name].value if name in jar else None

    def form(self):
        """폼 본문(application/x-www-form-urlencoded)을 딕셔너리로."""
        text = self.body.decode("utf-8", errors="replace")
        return dict(parse_qsl(text))


@dataclass
class Response:
    status: int
    body: bytes
    content_type: str = HTML
    headers: dict = field(default_factory=dict)


def page(title, body, site_name, footer="", style=STYLE):
    """HTML 한 쪽을 만든다. title·site_name은 이스케이프한다."""
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<title>{escape(title)} - {escape(site_name)}</title>
<style>{style}</style>
</head>
<body>
<header><p class="site-name"><a href="/">{escape(site_name)}</a></p>
</header>
<main>
{body}
</main>
<footer>{footer}</footer>
</body>
</html>
"""


def html_response(status, html, headers=None):
    return Response(status, html.encode("utf-8"), HTML, headers or {})


def json_response(status, data, headers=None):
    text = json.dumps(data, ensure_ascii=False, indent=2)
    return Response(status, text.encode("utf-8"), JSON, headers or {})


def text_response(status, text):
    return Response(status, text.encode("utf-8"), TEXT)


def redirect(location, status=301, headers=None):
    """다른 주소로 보낸다(301 옮김, 302 잠시 다른 곳, 303 POST 뒤)."""
    return Response(status, b"", HTML,
                    {"Location": location} | (headers or {}))


def not_found(site_name="모의 서버"):
    body = "<h1>페이지를 찾을 수 없습니다</h1><p>주소를 확인하세요.</p>"
    return html_response(404, page("404", body, site_name))
