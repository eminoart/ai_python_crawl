"""shop_spider.py: 7장과 같은 칸, 정중한 설정, scrapy runspider 실행."""
import subprocess
import sys

import pandas as pd
import pytest
from bs4 import BeautifulSoup
from scrapy.http import HtmlResponse, Request

import collect_products
import shop_spider
from conftest import APPENDIX, CH07, SITE_DIR, copy_site, serve

LIST_DIR = SITE_DIR / "shop" / "list"
PAGE_URL = shop_spider.START_URL.replace("1.html", "{n}.html")
FAST = ["-s", "DOWNLOAD_DELAY=0", "-s", "AUTOTHROTTLE_ENABLED=False"]


def response_of(n):
    """practice-site의 목록 n쪽을 Scrapy 응답으로(네트워크 없이)."""
    body = (LIST_DIR / f"{n}.html").read_bytes()
    url = PAGE_URL.format(n=n)
    return HtmlResponse(url=url, body=body, encoding="utf-8")


@pytest.mark.parametrize("n", range(1, 11))
def test_cards_match_chapter7(n):
    soup = BeautifulSoup((LIST_DIR / f"{n}.html").read_bytes(), "lxml")
    expected = [collect_products.read_card(card)
                for card in soup.select(collect_products.CARD)]
    cards = response_of(n).css(shop_spider.CARD)
    assert [shop_spider.read_card(card) for card in cards] == expected


def test_same_selectors_and_address_as_chapter7():
    assert shop_spider.START_URL == collect_products.START_URL
    assert shop_spider.CARD == collect_products.CARD
    assert shop_spider.NEXT_LINK == collect_products.NEXT_LINK
    assert shop_spider.read_total(response_of(1)) == 115


def test_parse_follows_next_link():
    spider = shop_spider.ShopSpider()
    results = list(spider.parse(response_of(1)))
    items = [r for r in results if isinstance(r, dict)]
    requests = [r for r in results if isinstance(r, Request)]
    assert len(items) == 12
    assert [r.url for r in requests] == [PAGE_URL.format(n=2)]
    assert spider.total == 115


def test_parse_stops_on_last_page():
    spider = shop_spider.ShopSpider()
    results = list(spider.parse(response_of(10)))
    assert len(results) == 7
    assert all(isinstance(r, dict) for r in results)


def test_polite_settings():
    settings = shop_spider.ShopSpider.custom_settings
    assert settings["ROBOTSTXT_OBEY"] is True
    assert settings["DOWNLOAD_DELAY"] == 1
    assert settings["CONCURRENT_REQUESTS_PER_DOMAIN"] == 1
    assert settings["AUTOTHROTTLE_ENABLED"] is True
    assert settings["USER_AGENT"] == collect_products.USER_AGENT
    feed = settings["FEEDS"][APPENDIX / "products.csv"]
    assert feed == {"format": "csv", "encoding": "utf-8-sig",
                    "mode": "overwrite", "store_empty": False}


def run_spider(base, folder, *extra):
    """원고 파일의 주소만 바꾼 사본을 scrapy runspider로 돌린다."""
    source = (APPENDIX / "shop_spider.py").read_text(encoding="utf-8")
    deployed = shop_spider.START_URL.removesuffix("/shop/list/1.html")
    copy = folder / "shop_spider.py"
    copy.write_text(source.replace(deployed, base), encoding="utf-8")
    command = [sys.executable, "-m", "scrapy", "runspider", str(copy),
               *FAST, *extra]
    return subprocess.run(command, capture_output=True, text=True,
                          cwd=folder, timeout=120)


def test_runspider_makes_same_csv(site, tmp_path):
    base, log = site
    start = len(log)
    done = run_spider(base, tmp_path)
    assert done.returncode == 0, done.stderr[-2000:]
    assert "목록 10쪽: 상품 7개" in done.stderr
    assert ("끝난 이유: finished / 상품 115개 (페이지 총 115개)"
            in done.stderr)
    got = pd.read_csv(tmp_path / "products.csv", encoding="utf-8-sig")
    want = pd.read_csv(CH07 / "data" / "products.csv",
                       encoding="utf-8-sig")
    pd.testing.assert_frame_equal(got, want)
    assert (tmp_path / "products.csv").read_bytes()[:3] == b"\xef\xbb\xbf"
    asked = log[start:]
    assert asked[0] == "/robots.txt"  # 목록보다 robots.txt를 먼저
    assert asked[1:] == [f"/shop/list/{n}.html" for n in range(1, 11)]


def test_runspider_obeys_robots(tmp_path):
    folder = copy_site(tmp_path / "site")
    (folder / "robots.txt").write_text(
        "User-agent: *\nDisallow: /shop/\n", encoding="utf-8")
    lab = tmp_path / "lab"
    lab.mkdir()
    (lab / "products.csv").write_text("어제 결과", encoding="utf-8")
    with serve(folder) as (base, log):
        done = run_spider(base, lab)
    assert done.returncode == 0  # 막혀도 종료 코드는 0이다
    assert "끝난 이유: robotstxt_denied / 상품 0개" in done.stderr
    assert log == ["/robots.txt"]  # 목록은 한 쪽도 받지 않음
    saved = (lab / "products.csv").read_text(encoding="utf-8")
    assert saved == "어제 결과"  # 0개로 덮어쓰지 않음


def test_runspider_404_overwrites_with_partial(tmp_path):
    """중간 쪽이 404면 받은 만큼으로 덮어쓰고 종료 코드는 0(S1)."""
    lab = tmp_path / "lab"
    lab.mkdir()
    yesterday = (CH07 / "data" / "products.csv").read_bytes()  # 115행
    (lab / "products.csv").write_bytes(yesterday)
    folder = copy_site(tmp_path / "site")
    (folder / "shop" / "list" / "3.html").unlink()
    with serve(folder) as (base, _):
        done = run_spider(base, lab)
    assert done.returncode == 0  # 404여도 종료 코드는 0이다
    assert "Ignoring response <404" in done.stderr
    assert ("끝난 이유: finished / 상품 24개 (페이지 총 115개)"
            in done.stderr)
    got = pd.read_csv(lab / "products.csv", encoding="utf-8-sig")
    assert len(got) == 24  # 어제의 115행이 남지 않는다
