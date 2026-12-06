"""10·11장 /news/: 두 레이아웃, 세 셀렉터의 수명, 댓글 API, 정적 사본."""
import json
import re
import sys
from collections import Counter
from pathlib import Path

import pytest
import requests
from bs4 import BeautifulSoup

from conftest import running
from mock_server.app import MockApp, parse_args
from mock_server.news import NewsSite
from mock_server.news.data import ARTICLES, BRAND
from test_run import RUN, free_port, start, stop, wait_until_up

CODE_DIR = Path(__file__).resolve().parents[2]
STATIC_DIR = CODE_DIR / "practice-site" / "news"
LONG_PATH = "body > main > ul.news-list > li:nth-child(3) > h2"
ORDINAL = ".news-list > li:nth-child(3) .title"
MEANINGFUL = '[data-article-id="n018"] [data-field="title"]'
N018 = "새록생활, 충북 공장 증설… 2027년 6월부터 생산 두 배로"


@pytest.fixture(params=["v1", "v2"])
def layout(request):
    return request.param


@pytest.fixture
def news_base(layout):
    with running(MockApp([NewsSite(layout=layout)])) as url:
        yield url


def soup_of(session, url):
    response = session.get(url, timeout=10)
    assert response.status_code == 200
    return BeautifulSoup(response.text, "lxml")


def texts(soup, selector):
    return [tag.get_text(strip=True) for tag in soup.select(selector)]


def test_default_layout_is_v1():
    assert parse_args([]).layout == "v1"
    assert parse_args(["--layout", "v2"]).layout == "v2"
    assert NewsSite().title == "10·11장 /news/ 가상 뉴스(v1 레이아웃)"
    with pytest.raises(ValueError):
        NewsSite(layout="v3")


def test_bad_layout_stops(capsys):
    with pytest.raises(SystemExit) as stopped:
        parse_args(["--layout", "v3"])
    assert stopped.value.code == 2
    assert "--layout" in capsys.readouterr().err


def test_three_selectors_in_v1_all_point_to_n018(session):
    with running(MockApp([NewsSite("v1")])) as base:
        soup = soup_of(session, base + "/news/")
    for selector in [LONG_PATH, ORDINAL, MEANINGFUL]:
        assert texts(soup, selector) == [N018]


def test_three_selectors_in_v2(session):
    # 긴 경로·순번은 0개, 뜻 있는 이름(data-)만 그대로
    with running(MockApp([NewsSite("v2")])) as base:
        soup = soup_of(session, base + "/news/")
    assert texts(soup, LONG_PATH) == []
    assert texts(soup, ORDINAL) == []
    assert texts(soup, MEANINGFUL) == [N018]


def test_list_pages_and_order(news_base, session, layout):
    seen = []
    for number in [1, 2, 3]:
        soup = soup_of(session, f"{news_base}/news/?page={number}")
        ids = [tag["data-article-id"]
               for tag in soup.select("[data-article-id]")]
        seen += ids
        assert len(ids) == (8 if number < 3 else 4)
    assert seen == [f"n{n:03d}" for n in range(20, 0, -1)]  # 최신순
    for bad in ["0", "4", "abc"]:
        response = session.get(f"{news_base}/news/?page={bad}", timeout=10)
        assert response.status_code == 404


def v1_style_collect(session, base):
    """v1에 맞춘 첫 코드 흉내: 카드는 data-article-id, 제목·날짜는
    class, '다음' 링크(a.next)를 따라 쪽을 넘긴다. 없으면 빈 글자."""
    def text_of(card, selector):
        found = card.select_one(selector)
        return found.get_text(strip=True) if found else ""
    rows, url = [], base + "/news/"
    while url:
        soup = soup_of(session, url)
        for card in soup.select("[data-article-id]"):
            rows.append({"제목": text_of(card, ".title a"),
                         "날짜": text_of(card, ".date")})
        nxt = soup.select_one("nav.pager a.next")
        url = base + nxt["href"] if nxt else None
    return rows


def test_v1_code_quietly_breaks_on_v2(session):
    """오류 없이 끝나지만 건수가 줄고 제목·날짜가 빈다."""
    result = {}
    for layout in ["v1", "v2"]:
        with running(MockApp([NewsSite(layout)])) as base:
            result[layout] = v1_style_collect(session, base)
    v1_rows, v2_rows = result["v1"], result["v2"]
    assert len(v1_rows) == 20
    assert all(r["제목"] and r["날짜"] for r in v1_rows)
    assert v1_rows[0]["날짜"] == "2026.12.04 17:55"
    assert len(v2_rows) == 8  # '다음' 링크가 바뀌어 1쪽에서 멈춤
    assert all(r["제목"] == "" and r["날짜"] == "" for r in v2_rows)


def test_date_breaks_but_title_survives(session):
    """data- 이름이 있던 제목은 남고, 없던 날짜는 깨진다."""
    found = {}
    for layout in ["v1", "v2"]:
        with running(MockApp([NewsSite(layout)])) as base:
            found[layout] = soup_of(session, base + "/news/")
    v1, v2 = found["v1"], found["v2"]
    for soup in (v1, v2):
        assert len(soup.select("[data-article-id] [data-field=title]")) == 8
    assert len(v1.select("ul.news-list > li.news-item")) == 8
    assert texts(v1, "p.total") == ["총 20건 · 최신순"]
    assert v2.select(".news-item") == [] and v2.select(".date") == []
    assert v2.select("p.total") == [] and v2.select("nav.pager") == []
    assert texts(v2, "p.count-info") == ["전체 기사 20건"]
    assert v2.select("div.paging a.btn-next")
    times = v2.select("[data-article-id] time")
    assert [t.get_text() for t in times[:2]] == ["15시간 전", "17시간 전"]
    assert times[0]["datetime"] == "2026-12-04T17:55:00+09:00"
    assert times[-1].get_text() == "1일 전"


def test_v2_related_area_looks_like_the_list(session):
    """'관련 기사'가 같은 카드 모양이라 class로 잡으면 12건이 된다."""
    with running(MockApp([NewsSite("v2")])) as base:
        soup = soup_of(session, base + "/news/")
    assert len(soup.select(".news-list .card")) == 8 + 4
    assert len(soup.select(".card .tit")) == 8 + 4
    assert len(soup.select("[data-article-id]")) == 8
    related = texts(soup, ".related .tit")
    on_page = texts(soup, "[data-article-id] [data-field=title]")
    assert len(related) == 4 and not set(related) & set(on_page)
    assert related[0] == "새록 세제 세정력 떨어졌다?… 회사 \"원료 비율 그대로\""


def test_article_body_same_in_both_layouts(session):
    bodies = {}
    for layout in ["v1", "v2"]:
        with running(MockApp([NewsSite(layout)])) as base:
            soup = soup_of(session, base + "/news/article/n008")
        bodies[layout] = soup
    v1, v2 = bodies["v1"], bodies["v2"]
    article = next(a for a in ARTICLES if a["id"] == "n008")
    assert texts(v1, "#article-body p") == article["body"]
    assert texts(v2, "#article-body p") == article["body"]
    assert texts(v1, "h1.headline") == [article["title"]]
    assert v2.select("h1.headline") == []
    for soup in (v1, v2):
        assert texts(soup, "[data-field=title]") == [article["title"]]
    assert texts(v1, ".byline .date") == ["입력 2026.12.02 09:00"]
    assert texts(v2, ".view-info time") == ["2026.12.02. 오전 9:00"]
    # v2는 관련 기사 상자가 본문과 같은 class(view-cont)
    assert len(v2.select(".view-cont p")) == len(article["body"]) + 4
    assert len(v1.select(".article-body p")) == len(article["body"])
    assert len(v1.select("aside.related li")) == 3


def test_comments_are_not_in_html(news_base, session):
    response = session.get(news_base + "/news/article/n012", timeout=10)
    assert "덜 빠져요" not in response.text  # 댓글 글은 API에만
    soup = BeautifulSoup(response.text, "lxml")
    box = soup.select_one("#comments")
    assert box["data-api"] == "/news/api/comments/n012/"
    assert box.select_one("[data-role=list]").get_text() == ""


def test_comments_api(news_base, session):
    url = news_base + "/news/api/comments/n012/"
    response = session.get(url + "1.json", timeout=10)
    assert response.headers["Content-Type"].startswith("application/json")
    first_page = response.json()
    second_page = session.get(url + "2.json", timeout=10).json()
    assert first_page["article_id"] == "n012"
    assert first_page["total"] == 8 and first_page["per_page"] == 5
    assert first_page["has_more"] is True
    assert second_page["has_more"] is False
    rows = first_page["comments"] + second_page["comments"]
    assert [len(first_page["comments"]), len(second_page["comments"])] \
        == [5, 3]
    assert set(rows[0]) == {"id", "nickname", "written_at", "text",
                            "likes"}
    times = [c["written_at"] for c in rows]
    assert times == sorted(times, reverse=True)  # 최신순
    one = session.get(news_base + "/news/api/comments/n003/1.json",
                      timeout=10).json()
    assert one["total"] == 1 and one["has_more"] is False
    for bad in ["n012/3.json", "n012/0.json", "n999/1.json", "n012/1",
                "n012.json", "n012/x.json", "n012/"]:
        response = session.get(news_base + "/news/api/comments/" + bad,
                               timeout=10)
        assert response.status_code == 404
        assert response.json()["error"]["code"] == "NOT_FOUND"


def test_comment_api_is_same_in_both_layouts(session):
    answers = []
    for layout in ["v1", "v2"]:
        with running(MockApp([NewsSite(layout)])) as base:
            url = base + "/news/api/comments/n004/2.json"
            answers.append(session.get(url, timeout=10).content)
    assert answers[0] == answers[1]


def test_comment_numbers():
    site = NewsSite()
    rows = [c for cs in site.comments.values() for c in cs]
    assert len(rows) == 73
    assert Counter(c["reaction"] for c in rows) == {
        "긍정": 28, "부정": 25, "질문": 20}
    brand = [c for a in ARTICLES if a["brand"]
             for c in site.comments[a["id"]]]
    assert len(brand) == 55
    assert Counter(c["reaction"] for c in brand) == {
        "긍정": 22, "부정": 18, "질문": 15}
    assert all(re.fullmatch(r"..\*\*\*", c["nickname"]) for c in rows)
    ids = [c["id"] for c in rows]
    assert len(set(ids)) == len(ids)


def test_article_numbers():
    assert len(ARTICLES) == 20
    days = Counter(a["published"][:10] for a in ARTICLES)
    assert days == {"2026-11-30": 3, "2026-12-01": 4, "2026-12-02": 4,
                    "2026-12-03": 4, "2026-12-04": 5}
    brand = [a["id"] for a in ARTICLES if a["brand"]]
    assert brand == ["n001", "n004", "n006", "n007", "n008", "n011",
                     "n012", "n015", "n016", "n018"]
    for article in ARTICLES:
        text = article["title"] + " ".join(article["body"])
        assert (BRAND in text) == article["brand"], article["id"]
        assert len(article["related"]) == 3
        assert article["id"] not in article["related"]


def test_comment_counts_on_list_match_api(news_base, session, layout):
    soup = soup_of(session, news_base + "/news/")
    css = ".comment-count" if layout == "v1" else ".cmt"
    for tag in soup.select("[data-article-id]"):
        shown = tag.select_one(css).get_text()
        url = (news_base + "/news/api/comments/"
               f"{tag['data-article-id']}/1.json")
        assert shown == f"댓글 {session.get(url, timeout=10).json()['total']}"


def test_missing(news_base, session):
    for path in ["/news/article/n999", "/news/nope", "/news/article/",
                 "/news/promo/winter"]:
        assert session.get(news_base + path, timeout=10).status_code == 404


def test_no_outside_addresses(news_base, session):
    for path in ["/news/", "/news/article/n001"]:
        html = session.get(news_base + path, timeout=10).text
        assert "http://" not in html and "https://" not in html


def test_static_copy_is_up_to_date():
    # code/practice-site/news/ = make_news.py가 지금 만드는 것
    sys.path.insert(0, str(CODE_DIR / "practice-site-src"))
    try:
        import make_news
    finally:
        sys.path.pop(0)
    expected = make_news.build()
    actual = {str(p.relative_to(STATIC_DIR)).replace("\\", "/"):
              p.read_bytes()
              for p in STATIC_DIR.rglob("*") if p.is_file()}
    assert sorted(actual) == sorted(expected)
    for name, data in expected.items():
        assert actual[name] == data, name


def test_static_copy_links_stay_inside():
    names = {str(p.relative_to(STATIC_DIR)).replace("\\", "/")
             for p in STATIC_DIR.rglob("*") if p.is_file()}
    for path in STATIC_DIR.rglob("*.html"):
        html = path.read_text(encoding="utf-8")
        html = html.replace("http://localhost:8800/", "")  # 안내 글
        assert "http://" not in html and "https://" not in html
        for href in re.findall(r'(?:href|data-api)="(/news/[^"]*)"', html):
            target = href.removeprefix("/news/")
            if target.startswith("api/"):
                target += "1.json"  # 댓글 API는 쪽 번호를 붙여 부른다
            elif target.endswith("/") or target == "":
                target += "index.html"
            assert target in names, (path.name, href)
    comments = json.loads(
        (STATIC_DIR / "api/comments/n001/2.json").read_text("utf-8"))
    assert comments["total"] == 6 and len(comments["comments"]) == 1


def test_run_with_layout_v2(tmp_path):
    port = free_port()
    process = start([str(RUN), "--port", str(port), "--layout", "v2"],
                    tmp_path)
    try:
        wait_until_up(port)
        html = requests.get(f"http://127.0.0.1:{port}/news/",
                            timeout=10).text
    finally:
        out = stop(process)
    assert 'class="feed-wrap"' in html
    assert ("  10·11장 /news/ 가상 뉴스(v2 레이아웃): "
            f"http://localhost:{port}/news/") in out


def test_robots_for_new_stages(news_base, session):
    from urllib.robotparser import RobotFileParser
    robots = RobotFileParser()
    text = session.get(news_base + "/robots.txt", timeout=10).text
    robots.parse(text.splitlines())
    agent = "my-crawler/1.0"
    for path in ["/news/", "/news/article/n001",
                 "/news/api/comments/n001/1.json", "/jobs/",
                 "/jobs/posting/j001", "/jobs/terms", "/stock/"]:
        assert robots.can_fetch(agent, news_base + path), path
    assert "회원 약관(/jobs/terms) 제5조" in text
    assert "닉네임은 모으지 마세요" in text
