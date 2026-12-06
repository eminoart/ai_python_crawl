"""10·11장 무대 /news/: 가상 기사·댓글, 같은 주소에서 두 레이아웃.

서버를 켤 때 고른 레이아웃(--layout v1 기본, v2)으로 같은 주소의
화면 구조가 바뀐다("사이트가 개편된 날" 재현). 댓글은 화면 HTML에
없고 별도 JSON API(/news/api/comments/<기사>/<쪽>.json, 한 쪽 5개,
has_more)에서 온다. API는 두 레이아웃에서 같다.
"""
from mock_server.news import v1, v2
from mock_server.news.common import SITE_NAME, ServerLinks, StaticLinks
from mock_server.news.data import ARTICLES, PRESS, build_comments
from mock_server.stock import page_number
from mock_server.web import json_response, not_found

LAYOUTS = {"v1": v1, "v2": v2}
PER_PAGE = 8      # 목록 한 쪽 기사 수
COMMENTS_PER_PAGE = 5  # 댓글 API 한 쪽 개수
API_FIELDS = ["id", "nickname", "written_at", "text", "likes"]


def public_comment(comment):
    """API로 내보낼 칸만(검수용 정답 reaction은 뺀다)."""
    return {name: comment[name] for name in API_FIELDS}


class NewsSite:
    prefix = "/news/"

    def __init__(self, layout="v1"):
        if layout not in LAYOUTS:
            raise ValueError(f"레이아웃은 v1 또는 v2: {layout!r}")
        self.layout = layout
        self.press = PRESS
        self.articles = sorted(  # 최신 기사부터
            ARTICLES, key=lambda a: a["published"], reverse=True)
        self.by_id = {a["id"]: a for a in ARTICLES}
        self.comments = build_comments()

    @property
    def title(self):
        return f"10·11장 /news/ 가상 뉴스({self.layout} 레이아웃)"

    @property
    def list_pages(self):
        return -(-len(self.articles) // PER_PAGE)

    def reset(self):
        pass  # 이 무대는 기억하는 상태가 없다

    def comment_count(self, article_id):
        return len(self.comments[article_id])

    def comment_pages(self, article_id):
        """댓글 API 쪽 수. 댓글이 없어도 1쪽(빈 목록)은 있다."""
        count = self.comment_count(article_id)
        return max(1, -(-count // COMMENTS_PER_PAGE))

    def ranked(self):
        """댓글 많은 순(같으면 최신 기사 먼저)."""
        return sorted(self.articles,
                      key=lambda a: -self.comment_count(a["id"]))

    def handle(self, request):
        return self.route(request.path, request.query, ServerLinks())

    def route(self, path, query, links, layout=None):
        pages = LAYOUTS[layout or self.layout]
        if path == "/news/":
            number = page_number(query, self.list_pages)
            if number is None:
                return not_found(SITE_NAME)
            start = (number - 1) * PER_PAGE
            rows = self.articles[start:start + PER_PAGE]
            return pages.list_page(self, rows, number, links)
        if path.startswith("/news/article/"):
            found = self.by_id.get(path.removeprefix("/news/article/"))
            if found:
                return pages.article_page(self, found, links)
        if path.startswith("/news/api/comments/"):
            return self.comments_api(path)
        return not_found(SITE_NAME)

    def comments_api(self, path):
        """/news/api/comments/n001/1.json → 그 기사 댓글 한 쪽."""
        article_id, _, name = path.removeprefix(
            "/news/api/comments/").partition("/")
        rows = self.comments.get(article_id)
        number = name.removesuffix(".json")
        if (rows is None or not name.endswith(".json")
                or not number.isdecimal()
                or not 1 <= int(number) <= self.comment_pages(article_id)):
            data = {"error": {"code": "NOT_FOUND",
                              "message": "없는 댓글 주소입니다."}}
            return json_response(404, data)
        number = int(number)
        start = (number - 1) * COMMENTS_PER_PAGE
        return json_response(200, {
            "article_id": article_id,
            "page": number,
            "per_page": COMMENTS_PER_PAGE,
            "total": len(rows),
            "has_more": number < self.comment_pages(article_id),
            "comments": [public_comment(c) for c in
                         rows[start:start + COMMENTS_PER_PAGE]],
        })

    def static_files(self, layout):
        """정적 사본(code/practice-site/news/<layout>/)의 파일들.

        {상대 경로: 내용 바이트}. 댓글 JSON은 api_files()로 따로.
        """
        links = StaticLinks(layout)
        files = {}
        for number in range(1, self.list_pages + 1):
            name = "index.html" if number == 1 else f"page{number}.html"
            query = {"page": str(number)}
            files[name] = self.route("/news/", query, links, layout).body
        for article in self.articles:
            path = f"/news/article/{article['id']}"
            name = f"article/{article['id']}.html"
            files[name] = self.route(path, {}, links, layout).body
        return files

    def api_files(self):
        files = {}
        for article in self.articles:
            for number in range(1, self.comment_pages(article["id"]) + 1):
                name = f"api/comments/{article['id']}/{number}.json"
                files[name] = self.comments_api("/news/" + name).body
        return files

