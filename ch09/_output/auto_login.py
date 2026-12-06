"""검증용: 사람 대신 로그인 칸을 채워 login_once.py를 돌린다(독자 파일 아님).

  python auto_login.py ch09/login_once.py

login_once.py는 창을 띄우고 사람이 로그인하기를 기다린다. 화면이 없는
검증 환경에서는 사람이 칠 수 없으므로, page.goto() 뒤에 로그인 화면에
공개된 실습 계정(p.demo-account의 <code> 두 개)을 읽어 칸을 채우고
'로그인'을 누른다. 아이디·비밀번호는 이 파일에도 적지 않는다.
원고 코드는 고치지 않는다(6·8장 route 스크립트와 같은 방식).
- AUTO_LOGIN_DELAY=<초>: 채우기 전에 그만큼 쉰다(사람이 치는 시간 흉내)
"""
import os
import runpy
import sys
import time

from playwright.sync_api import Page


def patch_goto():
    original = Page.goto

    def goto_and_fill(self, url, *args, **kwargs):
        response = original(self, url, *args, **kwargs)
        if "/jobs/login" in self.url:
            time.sleep(float(os.environ.get("AUTO_LOGIN_DELAY", "0")))
            user, password = self.locator("p.demo-account code") \
                .all_inner_texts()
            self.get_by_label("아이디").fill(user)
            self.get_by_label("비밀번호").fill(password)
            self.get_by_role("button", name="로그인").click()
        return response

    Page.goto = goto_and_fill


def main():
    script = sys.argv[1]
    patch_goto()
    sys.argv = [script] + sys.argv[2:]
    sys.path.insert(0, os.path.dirname(os.path.abspath(script)))
    runpy.run_path(script, run_name="__main__")


if __name__ == "__main__":
    main()
