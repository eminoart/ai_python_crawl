"""'더 보기'가 부르는 JSON을 브라우저 안에서 잡아 4장 길과 견준다."""
from pathlib import Path

import requests
from playwright.sync_api import sync_playwright

LIST_URL = "https://crawlingstudy-dd3c9.web.app/06/"
AUTH_FILE = Path(__file__).parent / "auth.json"
USER_AGENT = "my-crawler/1.0 (+https://example.com/contact)"
TIMEOUT = 10  # 초


def catch_in_browser():
    """'더 보기'를 한 번 누르고, 그때 온 JSON 응답을 잡는다."""
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context(storage_state=AUTH_FILE)
        page = context.new_page()
        page.goto(LIST_URL)
        page.get_by_role("button", name="닫기").click()
        more = page.get_by_role("button", name="더 보기")
        more.wait_for()  # 첫 묶음이 끝나 버튼이 보일 때까지
        with page.expect_response("**/data/deals-*.json") as caught:
            more.click()  # 응답을 일으키는 동작은 with 안에서
        response = caught.value
        url, data = response.url, response.json()
        browser.close()
    return url, data


def main():
    url, in_browser = catch_in_browser()
    print("잡은 응답:", url)
    # 4장 길: 같은 주소를 requests로 직접 받는다
    headers = {"User-Agent": USER_AGENT}
    direct = requests.get(url, headers=headers, timeout=TIMEOUT).json()
    for name, data in [("브라우저 안", in_browser), ("직접 요청", direct)]:
        first = data["deals"][0]
        print(f"{name}: {len(data['deals'])}건, 총 {data['total']}건,"
              f" 첫 항목 {first['id']} {first['name']}")
    print("두 길의 데이터가 같은가:", in_browser == direct)


if __name__ == "__main__":
    main()
