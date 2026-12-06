"""일터숲에 사람이 한 번 로그인하고, 로그인 상태를 auth.json에 저장한다."""
from pathlib import Path

from playwright.sync_api import sync_playwright

LOGIN_URL = "http://localhost:8800/jobs/login"
AUTH_FILE = Path(__file__).parent / "auth.json"  # 비밀번호처럼 다룬다
LOGGED_IN = "form.login-state span.user"  # 로그인한 사람에게만 보임
WAIT_MS = 300_000  # 사람이 로그인할 때까지 기다리는 시간(5분)


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context()  # 새 브라우저 컨텍스트
        page = context.new_page()
        page.goto(LOGIN_URL)
        print("열린 창에서 아이디와 비밀번호를 직접 넣고 로그인하세요.")
        page.locator(LOGGED_IN).wait_for(timeout=WAIT_MS)
        context.storage_state(path=AUTH_FILE)
        browser.close()
    print("로그인 상태를 저장했습니다:", AUTH_FILE.name)


if __name__ == "__main__":
    main()
