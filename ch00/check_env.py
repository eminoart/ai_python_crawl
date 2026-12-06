"""0장 작업대 점검: 파이썬·라이브러리 버전, 연습 사이트, 브라우저 창."""
import sys
from importlib.metadata import version

import requests
from playwright.sync_api import sync_playwright

PRACTICE_URL = "https://crawlingstudy-dd3c9.web.app/01/"
PACKAGES = ["requests", "beautifulsoup4", "lxml",
            "pandas", "playwright"]


def check_python():
    print("파이썬 버전:", sys.version.split()[0])
    print("파이썬 위치:", sys.executable)
    if sys.version_info[:2] != (3, 13):
        print("  -> 이 책의 예제는 파이썬 3.13에서 확인했습니다.")


def check_packages():
    for name in PACKAGES:
        print(f"  {name:<16}{version(name)}")


def check_site():
    response = requests.get(PRACTICE_URL, timeout=10)
    print("연습 사이트 응답:", response.status_code)


def check_browser():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()
        page.goto(PRACTICE_URL)
        print("브라우저 창 제목:", page.title())
        page.wait_for_timeout(2000)  # 창을 2초 동안 보여 주기
        browser.close()


def main():
    check_python()
    print("라이브러리 버전:")
    check_packages()
    check_site()
    check_browser()
    print("작업대 준비 끝")


if __name__ == "__main__":
    main()
