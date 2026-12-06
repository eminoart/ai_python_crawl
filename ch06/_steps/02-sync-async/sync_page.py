"""5장 방식(sync): 브라우저로 a01 상세를 열어 단지명을 찍는다."""
from playwright.sync_api import sync_playwright

URL = "https://crawlingstudy-dd3c9.web.app/03/apt/a01.html"


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(URL)
        print(page.locator(".name").inner_text())
        browser.close()


if __name__ == "__main__":
    main()
