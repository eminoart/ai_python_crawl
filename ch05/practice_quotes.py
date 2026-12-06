"""실전 상자: 스크립트가 그리는 인용문 쪽을 requests와 Playwright로 견준다."""
import requests
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

URL = "https://quotes.toscrape.com/js/"
USER_AGENT = "my-crawler/1.0 (+https://example.com/contact)"
TIMEOUT = 10  # 초


def count_with_requests():
    headers = {"User-Agent": USER_AGENT}
    response = requests.get(URL, headers=headers, timeout=TIMEOUT)
    soup = BeautifulSoup(response.content, "lxml")
    return len(soup.select(".quote"))


def read_with_browser():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page(user_agent=USER_AGENT)
        page.goto(URL)
        page.locator(".quote").first.wait_for()  # 그려질 때까지
        html = page.content()
        browser.close()
    soup = BeautifulSoup(html, "lxml")
    return [quote.select_one(".text").get_text(strip=True)
            for quote in soup.select(".quote")]


def main():
    print(f"requests로 받은 인용문: {count_with_requests()}개")
    quotes = read_with_browser()
    print(f"Playwright로 그린 뒤 인용문: {len(quotes)}개")
    print("첫 인용문:", quotes[0][:40])


if __name__ == "__main__":
    main()
