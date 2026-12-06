"""연습 페이지 /06/(가상 숙소 파트너 포털)이 5장 설계대로인지 확인한다."""
import json
import re

import pytest
from bs4 import BeautifulSoup
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright

from conftest import PAGE_DIR

DATA_FILES = [PAGE_DIR / "data" / f"deals-{n}.json" for n in range(1, 5)]


def soup_of(path):
    return BeautifulSoup(path.read_bytes(), "lxml")


def test_data_37_deals_in_4_batches():
    batches = [json.loads(p.read_text(encoding="utf-8"))
               for p in DATA_FILES]
    assert [len(b["deals"]) for b in batches] == [10, 10, 10, 7]
    assert [b["page"] for b in batches] == [1, 2, 3, 4]
    assert [b["has_more"] for b in batches] == [True, True, True, False]
    assert {b["total"] for b in batches} == {37}
    deals = [deal for b in batches for deal in b["deals"]]
    assert [d["id"] for d in deals] == [f"d{n:02d}" for n in range(1, 38)]
    assert len({d["name"] for d in deals}) == 37
    for deal in deals:
        assert set(deal) == {"id", "name", "region", "room", "price",
                             "stay"}
        assert isinstance(deal["price"], int) and deal["price"] > 0
    assert not (PAGE_DIR / "data" / "deals-5.json").exists()


def test_html_has_empty_list_and_notices():
    soup = soup_of(PAGE_DIR / "index.html")
    assert soup.select(".deal") == []  # 받은 HTML에는 목록이 없다
    assert soup.select_one("#deal-total").get_text() == ""
    assert soup.select_one("#more").get_text() == "불러오는 중…"
    assert soup.select_one("#notice-close").get_text() == "닫기"
    footer = soup.select_one("footer").get_text(" ", strip=True)
    assert "연습용 가짜 로그인입니다" in footer
    assert "로그인 없이도 열립니다" in footer
    assert "지어낸 값" in footer
    script = (PAGE_DIR / "index.html").read_text(encoding="utf-8")
    assert "300 + Math.random() * 2200" in script  # 0.3~2.5초
    assert 'location.replace("login.html")' in script


def test_login_page_shows_practice_account():
    soup = soup_of(PAGE_DIR / "login.html")
    shown = soup.select_one(".demo-account").get_text(" ", strip=True)
    assert "demo" in shown and "demo1234" in shown
    labels = [label.get_text() for label in soup.select("label")]
    assert labels == ["아이디", "비밀번호"]
    footer = soup.select_one("footer").get_text(" ", strip=True)
    assert "연습용 가짜 로그인입니다" in footer


@pytest.fixture()
def browser():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        yield browser
        browser.close()


def test_not_logged_in_goes_to_login(site, browser):
    page = browser.new_page()
    page.goto(site + "/06/")
    assert page.url == site + "/06/login.html"


def test_wrong_password_stays(site, browser):
    page = browser.new_page()
    page.goto(site + "/06/login.html")
    page.get_by_role("textbox", name="아이디").fill("demo")
    page.get_by_role("textbox", name="비밀번호").fill("틀림")
    page.get_by_role("button", name="로그인").click()
    alert = page.get_by_role("alert")
    assert alert.inner_text() == "아이디 또는 비밀번호가 맞지 않습니다."
    assert page.url.endswith("/06/login.html")


def test_auth_file_keeps_local_storage(site, auth_file):
    state = json.loads(auth_file.read_text(encoding="utf-8"))
    assert state["cookies"] == []
    origin = state["origins"][0]
    assert origin["origin"] == site
    item = origin["localStorage"][0]
    assert item["name"] == "partner_login"
    assert json.loads(item["value"])["user"] == "demo"


def open_list(browser, site, auth_file):
    context = browser.new_context(storage_state=auth_file)
    page = context.new_page()
    page.goto(site + "/06/")
    return page


def test_notice_blocks_more_button(site, browser, auth_file):
    page = open_list(browser, site, auth_file)
    more = page.get_by_role("button", name="더 보기")
    more.wait_for()
    with pytest.raises(PlaywrightTimeoutError) as caught:
        more.click(timeout=2000)
    assert "intercepts pointer events" in str(caught.value)
    assert "notice" in str(caught.value)


def test_more_until_gone(site, browser, auth_file):
    page = open_list(browser, site, auth_file)
    page.get_by_role("button", name="닫기").click()
    cards = page.locator(".deal")
    cards.first.wait_for()
    assert page.locator("#deal-total").inner_text() == "총 37건"
    assert cards.count() == 10
    counts = []
    for expected in [20, 30, 37]:
        page.locator("#more").click()
        cards.nth(expected - 1).wait_for()
        counts.append(cards.count())
    assert counts == [20, 30, 37]
    assert page.locator("#more").count() == 0  # 끝에서 버튼이 사라짐
    ids = page.locator(".deal").evaluate_all(
        "cards => cards.map(card => card.dataset.dealId)")
    assert ids == [f"d{n:02d}" for n in range(1, 38)]


def test_loading_label_while_waiting(site, browser, auth_file):
    page = open_list(browser, site, auth_file)
    page.get_by_role("button", name="닫기").click()
    page.get_by_role("button", name="더 보기").wait_for()
    page.locator("#more").click()
    # 누른 직후에는 '불러오는 중…'으로 바뀌고 눌리지 않는다
    assert page.locator("#more").inner_text() == "불러오는 중…"
    assert page.locator("#more").is_disabled()


def test_price_shown_with_comma_and_won(site, browser, auth_file):
    page = open_list(browser, site, auth_file)
    first = page.locator(".deal").first
    first.wait_for()
    assert first.locator(".price").inner_text() == "89,000원"
    assert re.fullmatch(r"\d+월 \d+일~\d+월 \d+일 투숙",
                        first.locator(".stay").inner_text())


def test_expired_login_goes_to_login(site, browser, auth_file):
    state = json.loads(auth_file.read_text(encoding="utf-8"))
    item = state["origins"][0]["localStorage"][0]
    value = json.loads(item["value"])
    value["expires"] = 0  # 만료된 로그인
    item["value"] = json.dumps(value)
    context = browser.new_context(storage_state=state)
    page = context.new_page()
    page.goto(site + "/06/")
    assert page.url.endswith("/06/login.html")
