"""저장한 로그인으로 특가 목록을 열고, 화면의 특가를 CSV로 저장한다."""
from pathlib import Path

import pandas as pd
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

LIST_URL = "https://crawlingstudy-dd3c9.web.app/06/"
AUTH_FILE = Path(__file__).parent / "auth.json"
CSV_PATH = Path(__file__).parent / "deals.csv"
HEADLESS = False  # True로 바꾸면 창 없이 실행


def text_of(tag, selector):
    found = tag.select_one(selector)
    if found is None:
        return ""  # 못 찾으면 빈 값
    return found.get_text(strip=True)


def read_deals(html):
    """그려진 HTML에서 특가 카드를 딕셔너리 리스트로 뽑는다."""
    soup = BeautifulSoup(html, "lxml")
    rows = []
    for card in soup.select(".deal"):
        rows.append({
            "특가번호": card["data-deal-id"],
            "숙소": text_of(card, ".name"),
            "지역": text_of(card, ".region"),
            "객실": text_of(card, ".room"),
            "특가": text_of(card, ".price"),
            "투숙기간": text_of(card, ".stay"),
        })
    total = text_of(soup, "#deal-total")  # 화면의 '총 N건'
    return rows, total


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=HEADLESS)
        context = browser.new_context(storage_state=AUTH_FILE)
        page = context.new_page()
        page.goto(LIST_URL)
        if page.url.endswith("login.html"):  # 로그인이 풀렸으면 멈춤
            raise SystemExit("로그인이 풀렸습니다. save_login.py부터 다시")
        page.get_by_role("button", name="닫기").click()  # 안내 창 닫기
        html = page.content()  # 지금 화면에 그려진 HTML
        browser.close()
    rows, total = read_deals(html)
    df = pd.DataFrame(rows)
    df.to_csv(CSV_PATH, index=False, encoding="utf-8-sig")
    print(f"{len(rows)}건 (화면 {total})")


if __name__ == "__main__":
    main()
