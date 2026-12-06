"""연습 페이지 /03/이 3장 설계(결정 10·12·13·15)대로인지 파일로 확인한다."""
import json
import re
from urllib.robotparser import RobotFileParser

from bs4 import BeautifulSoup

from conftest import SITE_DIR

PAGE_DIR = SITE_DIR / "03"
LIST_PAGES = ["index.html", "page2.html", "page3.html"]


def soup_of(path):
    return BeautifulSoup(path.read_bytes(), "lxml")


def card_ids():
    ids = []
    for name in LIST_PAGES:
        soup = soup_of(PAGE_DIR / name)
        ids += [li["data-apt-id"] for li in soup.select("li.apt")]
    return ids


def test_list_pages_have_total_and_next_links():
    for number, name in enumerate(LIST_PAGES, start=1):
        soup = soup_of(PAGE_DIR / name)
        assert soup.select_one(".total").get_text() == "총 24개 단지"
        next_link = soup.select_one("a.next")
        if number < 3:
            assert next_link["href"] == LIST_PAGES[number]
        else:
            assert next_link is None  # 마지막 쪽


def test_cards_25_unique_24_one_duplicate_between_page2_and_3():
    ids = card_ids()
    assert len(ids) == 25
    assert len(set(ids)) == 24
    page2 = [li["data-apt-id"]
             for li in soup_of(PAGE_DIR / "page2.html").select("li.apt")]
    page3 = [li["data-apt-id"]
             for li in soup_of(PAGE_DIR / "page3.html").select("li.apt")]
    assert set(page2) & set(page3) == {page2[-1]} == {page3[0]}


def test_card_links_are_relative_and_exist():
    for name in LIST_PAGES:
        for a in soup_of(PAGE_DIR / name).select("li.apt a"):
            assert re.fullmatch(r"apt/a\d\d\.html", a["href"])
            assert (PAGE_DIR / a["href"]).exists()


def test_one_private_link_blocked_by_robots():
    hrefs = []
    for name in LIST_PAGES:
        hrefs += [a["href"] for a in soup_of(PAGE_DIR / name)
                  .select(".apt-list a")]
    private = [href for href in hrefs if href.startswith("/private/")]
    assert len(private) == 1
    robots = RobotFileParser()
    robots.parse((SITE_DIR / "robots.txt").read_text().splitlines())
    site = "https://crawlingstudy-dd3c9.web.app"
    assert not robots.can_fetch("my-crawler/1.0", site + private[0])
    assert robots.can_fetch("my-crawler/1.0", site + "/03/apt/a01.html")


def test_detail_pages_fields_and_empty_remaining():
    remaining = json.loads((PAGE_DIR / "remaining.json").read_text())
    pages = sorted((PAGE_DIR / "apt").glob("a*.html"))
    assert [p.stem for p in pages] == sorted(set(card_ids()))
    assert sorted(remaining) == [p.stem for p in pages]
    for page in pages:
        soup = soup_of(page)
        for selector in [".name", ".region", ".price", ".households",
                         ".move-in"]:
            assert soup.select_one(selector).get_text(strip=True)
        # 받은 HTML에서는 비어 있고 스크립트가 채운다(4장 다리)
        assert soup.select_one(".remaining").get_text(strip=True) == ""
        assert "remaining.json" in soup.select_one("script").get_text()
        intro = soup.select_one(".intro p").get_text()
        assert 2 <= intro.count("니다.") <= 4  # 소개 글 2~4문장


def test_messy_formats_are_mixed():
    prices, households, move_ins = [], [], []
    for page in (PAGE_DIR / "apt").glob("a*.html"):
        soup = soup_of(page)
        prices.append(soup.select_one(".price").get_text())
        households.append(soup.select_one(".households").get_text())
        move_ins.append(soup.select_one(".move-in").get_text())
    assert "4억 5,000만 원" in prices and "5억 원" in prices
    assert "3억 9,800만원" in prices
    assert sum("문의" in price for price in prices) >= 1
    assert any(" 세대" in text for text in households)
    assert any("." in text for text in move_ins)
    assert any("상반기" in text for text in move_ins)
    assert any("월" in text for text in move_ins)
