"""collect_all.py: 쪽 넘기기·robots.txt 건너뛰기·원본 저장·멈출 조건."""
from types import SimpleNamespace

import pytest
import requests

import collect_all
from conftest import SITE_DIR, point_to, serve

LIST_HTML = """<!DOCTYPE html><html><head><meta charset="UTF-8"></head>
<body><ul class="apt-list">{cards}</ul>{next}</body></html>"""
DETAIL_HTML = '<html><body><h1 class="name">x</h1></body></html>'


def test_saves_24_details_and_links_in_list_order(collected):
    raw_dir, _ = collected
    saved = sorted(path.name for path in raw_dir.glob("*.html"))
    assert saved == [f"a{number:02d}.html" for number in range(1, 25)]
    links = (raw_dir / "links.txt").read_text(encoding="utf-8").split()
    assert len(links) == 25  # 중복 포함, robots.txt로 막힌 주소 제외
    names = [link.split("/")[-1] for link in links]
    assert names.count("a17.html") == 2
    assert all("/03/apt/" in link for link in links)


def test_output_first_lines_and_summary(collected, site):
    _, out = collected
    lines = out.splitlines()
    assert lines[:5] == [
        "목록 1쪽: 링크 9개",
        "목록 2쪽: 링크 9개",
        "목록 3쪽: 링크 8개",
        f"건너뜀(robots.txt): {site}/private/agents.html",
        "200 a01.html",
    ]
    assert lines.count("200 a17.html") == 1  # 같은 주소는 한 번만
    assert lines[-3].startswith("요청 28번, 약 ")
    assert lines[-2] == "상세 링크 25개, 중복을 빼면 24개"
    assert lines[-1] == f"건너뛴 주소: ['{site}/private/agents.html']"


def test_saved_file_is_raw_bytes_of_detail_page(collected):
    raw_dir, _ = collected
    original = SITE_DIR / "03" / "apt" / "a01.html"
    assert (raw_dir / "a01.html").read_bytes() == original.read_bytes()


def write_list(path, cards, next_href=None):
    links = "".join(f'<li><a href="{href}">c</a></li>' for href in cards)
    next_link = ""
    if next_href:
        next_link = f'<a class="next" href="{next_href}">다음</a>'
    path.write_text(LIST_HTML.format(cards=links, next=next_link),
                    encoding="utf-8")


def test_stops_at_max_pages_when_next_never_ends(tmp_path, monkeypatch,
                                                 capsys):
    # '다음'이 자기 자신을 가리키는 목록: MAX_PAGES에서 멈춰야 함
    (tmp_path / "03").mkdir()
    write_list(tmp_path / "03" / "index.html", ["x.html"], "index.html")
    monkeypatch.setattr(collect_all, "MAX_PAGES", 3)
    with serve(tmp_path) as base:
        point_to(monkeypatch, base, tmp_path / "raw")
        with requests.Session() as session:
            robots = collect_all.read_robots(session)  # 404: 모두 허용
            links, pages = collect_all.collect_links(session, robots)
    assert pages == 3
    assert len(links) == 3
    out = capsys.readouterr().out
    assert out.count("링크 1개") == 3
    assert "MAX_PAGES(3)에서 멈춤: 남은 쪽이 있을 수 있음" in out


def test_404_detail_does_not_stop(tmp_path, monkeypatch, capsys):
    site = tmp_path / "site"
    (site / "03" / "apt").mkdir(parents=True)
    write_list(site / "03" / "index.html",
               ["apt/gone.html", "apt/b01.html"])
    (site / "03" / "apt" / "b01.html").write_text(DETAIL_HTML)
    (site / "robots.txt").write_text("User-agent: *\nAllow: /\n")
    raw_dir = tmp_path / "raw"
    with serve(site) as base:
        point_to(monkeypatch, base, raw_dir)
        collect_all.main()
    out = capsys.readouterr().out
    assert "404 gone.html\n200 b01.html\n" in out
    assert out.splitlines()[-3].startswith("요청 4번")
    assert [p.name for p in raw_dir.glob("*.html")] == ["b01.html"]


def test_robots_read_with_requests_and_parse(site, monkeypatch):
    # read()가 아니라 requests로 받아 parse()에 넘김(timeout·User-Agent)
    monkeypatch.setattr(collect_all, "ROBOTS_URL", site + "/robots.txt")
    with requests.Session() as session:
        session.headers["User-Agent"] = collect_all.USER_AGENT
        robots = collect_all.read_robots(session)
    agent = collect_all.USER_AGENT
    assert robots.can_fetch(agent, site + "/03/apt/a01.html")
    assert not robots.can_fetch(agent, site + "/private/agents.html")


def test_constants_match_chapter1():
    assert collect_all.USER_AGENT == (
        "my-crawler/1.0 (+https://example.com/contact)")
    assert collect_all.TIMEOUT == 10
    assert collect_all.PAUSE == 1
    assert collect_all.MAX_PAGES == 10
    assert collect_all.START_URL == (
        "https://crawlingstudy-dd3c9.web.app/03/")
    assert collect_all.ROBOTS_URL == (
        "https://crawlingstudy-dd3c9.web.app/robots.txt")


# --- 기술 감수 T1~T5 반영 확인 ---

def fake_session(status, body=b""):
    """read_robots용: 정해진 상태 코드·본문만 돌려주는 가짜 세션."""
    response = SimpleNamespace(status_code=status, content=body,
                               text=body.decode("latin-1"))
    return SimpleNamespace(get=lambda url, timeout: response)


@pytest.mark.parametrize("status, allowed", [
    (500, False), (503, False), (401, False), (403, False),
    (404, True), (410, True),
])
def test_robots_status_code(status, allowed):
    # 5xx·401·403: 모두 막음 / 404 등: 모두 허용(RFC 9309, read()와 같음)
    error_page = b"<html><body><h1>Error</h1></body></html>"
    robots = collect_all.read_robots(fake_session(status, error_page))
    agent = collect_all.USER_AGENT
    for path in ["/03/", "/private/agents.html"]:
        url = "https://example.com" + path
        assert robots.can_fetch(agent, url) is allowed


def test_robots_korean_rule_without_charset(tmp_path, monkeypatch):
    # Content-Type에 charset이 없으면 response.text는 ISO-8859-1로 푼다
    (tmp_path / "robots.txt").write_text(
        "User-agent: *\nDisallow: /검색/\n", encoding="utf-8")
    with serve(tmp_path) as base:
        monkeypatch.setattr(collect_all, "ROBOTS_URL",
                            base + "/robots.txt")
        with requests.Session() as session:
            check = session.get(base + "/robots.txt", timeout=10)
            robots = collect_all.read_robots(session)
    assert "charset" not in check.headers["Content-Type"]
    assert check.encoding == "ISO-8859-1"  # .text를 쓰면 깨진다
    agent = collect_all.USER_AGENT
    assert not robots.can_fetch(agent, base + "/검색/?q=아파트")
    assert robots.can_fetch(agent, base + "/03/")


def make_two_page_site(site, robots_text):
    (site / "03" / "apt").mkdir(parents=True)
    write_list(site / "03" / "index.html", ["apt/b01.html"],
               "page2.html")
    write_list(site / "03" / "page2.html", ["apt/b02.html"])
    for name in ["b01.html", "b02.html"]:
        (site / "03" / "apt" / name).write_text(DETAIL_HTML)
    (site / "robots.txt").write_text(robots_text)


def test_blocked_list_page_is_not_requested(tmp_path, monkeypatch,
                                            capsys):
    site = tmp_path / "site"
    make_two_page_site(site, "User-agent: *\nDisallow: /03/page2\n")
    raw_dir = tmp_path / "raw"
    with serve(site) as base:
        point_to(monkeypatch, base, raw_dir)
        collect_all.main()
    lines = capsys.readouterr().out.splitlines()
    assert lines[:3] == [
        "목록 1쪽: 링크 1개",
        f"건너뜀(robots.txt): {base}/03/page2.html",
        "200 b01.html",
    ]
    assert lines[-3].startswith("요청 3번")  # robots + 목록 1 + 상세 1
    assert [p.name for p in raw_dir.glob("*.html")] == ["b01.html"]


def test_blocked_start_url_requests_nothing(tmp_path, monkeypatch,
                                            capsys):
    site = tmp_path / "site"
    make_two_page_site(site, "User-agent: *\nDisallow: /03/\n")
    raw_dir = tmp_path / "raw"
    with serve(site) as base:
        point_to(monkeypatch, base, raw_dir)
        collect_all.main()
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == f"건너뜀(robots.txt): {base}/03/"
    assert lines[1].startswith("요청 1번")  # robots.txt만
    assert list(raw_dir.glob("*.html")) == []


def test_list_page_error_stops(tmp_path, monkeypatch):
    site = tmp_path / "site"
    site.mkdir()  # /03/ 없음 → 목록 404
    (site / "robots.txt").write_text("User-agent: *\nAllow: /\n")
    with serve(site) as base:
        point_to(monkeypatch, base, tmp_path / "raw")
        with pytest.raises(requests.HTTPError):
            collect_all.main()


def test_rerun_removes_files_of_last_run(tmp_path, monkeypatch, capsys):
    # 지난 실행의 b02.html이 남으면 이번에 못 받은 것이 행 수에 안 드러남
    site = tmp_path / "site"
    make_two_page_site(site, "User-agent: *\nAllow: /\n")
    raw_dir = tmp_path / "raw"
    with serve(site) as base:
        point_to(monkeypatch, base, raw_dir)
        collect_all.main()
        names = sorted(p.name for p in raw_dir.iterdir())
        assert names == ["b01.html", "b02.html", "links.txt"]
        (site / "03" / "apt" / "b02.html").unlink()  # 이번엔 404
        collect_all.main()
    assert "404 b02.html" in capsys.readouterr().out
    names = sorted(p.name for p in raw_dir.iterdir())
    assert names == ["b01.html", "links.txt"]


def test_start_url_without_slash_follows_redirect(site, tmp_path,
                                                  monkeypatch, capsys):
    # '/03'은 '/03/'으로 이동한다. 바탕 주소가 response.url이라야 맞는다
    raw_dir = tmp_path / "raw"
    point_to(monkeypatch, site, raw_dir, start_path="/03")
    collect_all.main()
    lines = capsys.readouterr().out.splitlines()
    assert lines[-2] == "상세 링크 25개, 중복을 빼면 24개"
    assert len(list(raw_dir.glob("a*.html"))) == 24
