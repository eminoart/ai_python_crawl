"""파트너 포털에 한 번 로그인하고, 로그인 상태를 auth.json에 저장한다."""
from pathlib import Path

from playwright.sync_api import sync_playwright

LOGIN_URL = "https://crawlingstudy-dd3c9.web.app/06/login.html"
LIST_URL = "https://crawlingstudy-dd3c9.web.app/06/"
AUTH_FILE = Path(__file__).parent / "auth.json"  # 비밀번호처럼 다룬다
# 연습 사이트가 화면에 공개한 실습용 계정(실제 계정은 코드에 쓰지 않음)
USER_ID = "demo"
PASSWORD = "demo1234"


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context()
        page = context.new_page()
        page.goto(LOGIN_URL)
        # 아래 세 줄은 codegen이 녹화한 코드에서 가져왔다
        page.get_by_role("textbox", name="아이디").fill(USER_ID)
        page.get_by_role("textbox", name="비밀번호").fill(PASSWORD)
        page.get_by_role("button", name="로그인").click()
        page.wait_for_url(LIST_URL)  # 목록 쪽으로 넘어가면 로그인 성공
        context.storage_state(path=AUTH_FILE)
        browser.close()
    print("로그인 상태를 저장했습니다:", AUTH_FILE.name)


if __name__ == "__main__":
    main()
