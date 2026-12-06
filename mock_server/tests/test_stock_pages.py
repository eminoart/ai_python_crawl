"""/stock/ 화면: 쪽 구성, 셀렉터, 화면 숫자 = 데이터 파일."""
import re

import pytest
from bs4 import BeautifulSoup


def soup_of(session, url):
    response = session.get(url, timeout=10)
    assert response.status_code == 200
    assert response.headers["Content-Type"] == "text/html; charset=utf-8"
    return BeautifulSoup(response.content, "lxml")


def number(text):
    return int(text.replace(",", ""))


def form_cells(soup):
    """공시 본문 표 → {항목: [값, …]}."""
    cells = {}
    for tr in soup.select("table.form tr"):
        name, *values = [cell.text for cell in tr.find_all(["th", "td"])]
        cells[name] = values
    return cells


def test_home_links(base, session):
    soup = soup_of(session, base + "/stock/")
    hrefs = [a["href"] for a in soup.select("ul.menu a")]
    assert hrefs == ["/stock/quotes", "/stock/disclosures",
                     "/stock/openapi/"]
    assert "2026년 12월 4일(금)" in soup.select_one("p.date").text


def test_stock_without_slash_redirects(base, session):
    response = session.get(base + "/stock", timeout=10,
                           allow_redirects=False)
    assert response.status_code == 301
    assert response.headers["Location"] == "/stock/"


def test_quote_pages(base, session):
    rows = []
    for page in range(1, 6):
        soup = soup_of(session, f"{base}/stock/quotes?page={page}")
        rows += soup.select("table.quotes tbody tr")
        assert soup.select_one("p.page-info").text == f"{page} / 5쪽"
        has_next = soup.select_one("nav.pager a.next") is not None
        assert has_next == (page < 5)  # 5쪽에는 '다음'이 없다
    assert len(rows) == 150
    assert soup.select_one("p.total").text == "총 150종목 · 종목코드순"


@pytest.mark.parametrize("page", ["0", "6", "x"])
def test_missing_quote_page_is_404(base, session, page):
    response = session.get(f"{base}/stock/quotes?page={page}",
                           timeout=10)
    assert response.status_code == 404


def test_quote_rows_match_data(base, session, site):
    shown = {}
    for page in range(1, 6):
        soup = soup_of(session, f"{base}/stock/quotes?page={page}")
        for tr in soup.select("table.quotes tbody tr"):
            shown[tr["data-code"]] = tr
    for stock in site.stocks:
        tr = shown[stock["code"]]
        assert tr.select_one("td.name a").text == stock["name"]
        assert number(tr.select_one("td.price").text) == stock["close"]
        assert number(tr.select_one("td.volume").text) == stock["volume"]
        rate = tr.select_one("td.rate").text
        assert float(rate.rstrip("%")) == stock["change_rate"]


def test_change_cell_has_arrow_not_minus(base, session):
    soup = soup_of(session, base + "/stock/quotes?page=1")
    down = soup.select_one('tr[data-code="VS002"]')
    assert down.select_one("td.change").text == "▼ 250"
    assert down.select_one("td.rate").text == "-5.68%"
    up = soup.select_one('tr[data-code="VS001"]')
    assert up.select_one("td.change").text == "▲ 4,100"
    assert up.select_one("td.rate").text == "+6.83%"
    flat = soup.select_one('tr[data-code="VS009"]')
    assert flat.select_one("td.change").text == "0"


def test_item_page(base, session, site):
    soup = soup_of(session, base + "/stock/item/VS048")
    stock = site.by_code["VS048"]
    assert soup.select_one("h1.name").text == "아띠배터리"
    assert number(soup.select_one("strong.now").text) == stock["close"]
    upper = number(soup.select_one("dd.upper-limit").text)
    assert upper == stock["close"]  # 상한가로 끝났다
    million = number(soup.select_one("dd.trade-value").text)
    assert million == (stock["trade_value"] + 500_000) // 1_000_000
    links = [a["href"] for a in
             soup.select("section.recent-disclosures a")]
    assert links == ["/stock/disclosures/d039",
                     "/stock/disclosures/d022"]


def test_item_without_disclosure(base, session):
    soup = soup_of(session, base + "/stock/item/VS001")
    assert soup.select_one("p.empty").text == "최근 공시가 없습니다."


def test_unknown_item_is_404(base, session):
    response = session.get(base + "/stock/item/005930", timeout=10)
    assert response.status_code == 404


def test_disclosure_list(base, session):
    first = soup_of(session, base + "/stock/disclosures")
    second = soup_of(session, base + "/stock/disclosures?page=2")
    rows = (first.select("table.disclosures tbody tr")
            + second.select("table.disclosures tbody tr"))
    assert [len(first.select("tbody tr")), len(rows)] == [20, 40]
    times = [tr.select_one("td.time").text for tr in rows]
    assert times == sorted(times, reverse=True)
    assert rows[0]["data-id"] == "d040"
    assert first.select_one("p.total").text == "총 40건 · 최근순"


def test_disclosure_in_million_won(base, session):
    soup = soup_of(session, base + "/stock/disclosures/d022")
    assert soup.select_one("h1.title").text == "단일판매·공급계약체결"
    assert soup.select_one("dd.code").text == "VS048"
    assert soup.select_one("dd.submitted").text == "2026-12-04 07:42"
    assert soup.select_one("p.unit").text == "(단위: 백만 원)"
    assert form_cells(soup)["계약금액"] == ["184,200"]
    assert "이사회 결의일(결정일): 2026-12-03" in soup.text


def test_correction_shows_before_and_after(base, session):
    soup = soup_of(session, base + "/stock/disclosures/d025")
    title = soup.select_one("h1.title").text
    assert title == "[기재정정]단일판매·공급계약체결"
    cells = form_cells(soup)
    assert cells["항목"] == ["정정 전", "정정 후"]
    assert cells["계약금액"] == ["4,280,000,000", "4,820,000,000"]


def test_cancellation(base, session):
    soup = soup_of(session, base + "/stock/disclosures/d021")
    assert soup.select_one("h1.title").text == "단일판매·공급계약해지"
    assert form_cells(soup)["해지금액"] == ["96,000"]
    assert "최초 공시일: 2026-12-02" in soup.text


def test_no_real_stock_code_shape(site):
    """실제 종목코드(숫자 6자리)와 겹치지 않는 모양."""
    for stock in site.stocks:
        assert re.fullmatch(r"VS\d{3}", stock["code"])
