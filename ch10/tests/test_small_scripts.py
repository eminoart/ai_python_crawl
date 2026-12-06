"""three_selectors.py(2장 세 셀렉터 회수)와 rss_titles.py(실전 상자)."""
import pytest

import rss_titles
import three_selectors
from conftest import CH10
from test_collect_check import out

V1 = [" 1개  복사한 경로: body > main > ul.news-list > li:nth-child(3) > h2",
      "      첫 값: 새록생활, 충북 공장 증설… 2027",
      " 1개  순번: .news-list > li:nth-child(3) .title",
      "      첫 값: 새록생활, 충북 공장 증설… 2027",
      ' 1개  뜻 있는 이름: [data-article-id="n018"] [data-field="title"]',
      "      첫 값: 새록생활, 충북 공장 증설… 2027",
      ' 1개  날짜(이름 없음): [data-article-id="n018"] .date',
      "      첫 값: 2026.12.04 12:30"]


def test_three_selectors_v1(v1, monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["three_selectors.py", "--base-url", v1])
    three_selectors.main()
    assert out(capsys) == V1


def test_three_selectors_v2(v2, monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["three_selectors.py", "--base-url", v2])
    three_selectors.main()
    lines = out(capsys)
    counts = [line.split("개")[0].strip() for line in lines[::2]]
    assert counts == ["0", "0", "1", "0"]  # 뜻 있는 이름만 남는다
    assert lines[5] == "      첫 값: 새록생활, 충북 공장 증설… 2027"


def test_rss_reads_dc_date():
    xml = (CH10 / "tests" / "data" / "rss_sample.xml").read_bytes()
    rows = rss_titles.read_items(xml)
    assert rows == [
        {"제목": "시험 항목 하나", "링크": "https://example.com/a?no=1",
         "날짜": "2026-12-04"},
        {"제목": "시험 항목 둘", "링크": "https://example.com/a?no=2",
         "날짜": "2026-12-04"},
        {"제목": "시험 항목 셋", "링크": "https://example.com/a?no=3",
         "날짜": "2026-12-03"}]


def test_rss_reads_pub_date():
    xml = """<rss version="2.0"><channel><item><title>가</title>
    <link>https://example.com/1</link>
    <pubDate>Thu, 04 Dec 2026 10:00:00 +0900</pubDate></item>
    </channel></rss>"""
    rows = rss_titles.read_items(xml.encode())
    assert rows[0]["날짜"] == "2026-12-04"  # 'Thu, 04 De'가 아니라


class FakeResponse:
    status_code = 503
    content = b"<rss><channel><item><title>x</title></item></channel></rss>"


def test_rss_stops_on_bad_status(monkeypatch, capsys):
    monkeypatch.setattr(rss_titles.requests, "get",
                        lambda *args, **kwargs: FakeResponse())
    with pytest.raises(SystemExit) as stop:
        rss_titles.main()
    assert stop.value.code == f"멈춤: 503 {rss_titles.URL}"
    assert out(capsys) == ["상태 코드: 503"]  # 항목을 읽지 않는다


def test_rss_connection_failure(monkeypatch):
    def refuse(*args, **kwargs):
        raise rss_titles.requests.ConnectionError("reset by peer")

    monkeypatch.setattr(rss_titles.requests, "get", refuse)
    with pytest.raises(SystemExit) as stop:
        rss_titles.main()
    assert stop.value.code == f"멈춤: 연결 실패 {rss_titles.URL}"


@pytest.mark.network
def test_rss_real_feed(capsys):
    try:
        rss_titles.main()
    except SystemExit as stop:  # 접속이 자주 끊긴다(9장 테스트와 같게)
        if "연결 실패" in str(stop.code):
            pytest.skip("고용노동부 RSS에 닿지 않음: " + str(stop.code))
        raise
    lines = out(capsys)
    assert lines[0] == "상태 코드: 200"
    assert lines[1].startswith("항목 ")


def test_three_selectors_stops_on_bad_status(monkeypatch):
    """오류 화면을 '셀렉터 0개'로 읽지 않게 멈춘다."""
    monkeypatch.setattr(three_selectors.requests, "get",
                        lambda *args, **kwargs: FakeResponse())
    with pytest.raises(SystemExit) as stop:
        three_selectors.get_soup("http://localhost:8800/news/")
    assert stop.value.code == "멈춤: 503 http://localhost:8800/news/"


class OldFirstFeed:
    status_code = 200
    content = """<rss version="2.0"><channel>
    <item><title>옛 글</title><link>https://example.com/1</link>
    <pubDate>Mon, 01 Dec 2026 10:00:00 +0900</pubDate></item>
    <item><title>새 글</title><link>https://example.com/2</link>
    <pubDate>Thu, 04 Dec 2026 10:00:00 +0900</pubDate></item>
    </channel></rss>""".encode()


def test_rss_shows_latest_first(monkeypatch, capsys):
    """RSS는 순서를 정하지 않으므로 날짜로 줄 세운다."""
    monkeypatch.setattr(rss_titles.requests, "get",
                        lambda *args, **kwargs: OldFirstFeed())
    rss_titles.main()
    assert out(capsys)[-2:] == ["  2026-12-04  새 글",
                                "  2026-12-01  옛 글"]
