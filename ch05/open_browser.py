"""브라우저 창을 띄워 특가 목록 쪽을 열고, 어디에 도착했는지 본다."""
from playwright.sync_api import sync_playwright

URL = "https://crawlingstudy-dd3c9.web.app/06/"


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)  # 창을 띄운다
        page = browser.new_page()
        page.goto(URL)
        print("연 주소:", URL)
        print("도착한 주소:", page.url)
        print("창 제목:", page.title())
        browser.close()


if __name__ == "__main__":
    main()
