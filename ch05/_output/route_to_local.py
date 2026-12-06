"""배포 전 검증용: 원고 코드를 고치지 않고 배포 주소 요청만 로컬 서빙으로 돌린다.

  python route_to_local.py http://127.0.0.1:8766 ch05/browser_collect.py

- requests: 3장 route_to_local.py와 같다. Session에 어댑터를 달아
  https://crawlingstudy-dd3c9.web.app/… 요청을 로컬 주소로 보낸다.
- Playwright(sync API): 새 브라우저 컨텍스트마다 context.route()를 걸어
  배포 주소 요청을 로컬 서빙에서 받아 그대로 돌려준다(route.fetch →
  route.fulfill). 페이지 주소·localStorage의 출처·응답 주소는 배포 주소
  그대로라 출력과 auth.json에는 배포 주소가 찍힌다.
독자가 쓰는 파일이 아니다(코드 검증관용).
"""
import runpy
import sys

import requests
from playwright.sync_api import Browser, BrowserContext, BrowserType
from requests.adapters import HTTPAdapter

DEPLOYED = "https://crawlingstudy-dd3c9.web.app"


class LocalAdapter(HTTPAdapter):
    def __init__(self, local_base):
        super().__init__()
        self.local_base = local_base

    def send(self, request, **kwargs):
        request.url = self.local_base + request.url[len(DEPLOYED):]
        response = super().send(request, **kwargs)
        if response.url.startswith(self.local_base):
            rest = response.url[len(self.local_base):]
            response.url = DEPLOYED + rest
        return response


def patch_requests(local_base):
    original_init = requests.Session.__init__

    def init(self, *args, **kwargs):
        original_init(self, *args, **kwargs)
        self.mount(DEPLOYED, LocalAdapter(local_base))

    requests.Session.__init__ = init


def route_context(context, local_base):
    def handle(route):
        url = route.request.url
        local = local_base + url[len(DEPLOYED):]
        response = route.fetch(url=local, max_redirects=0)
        headers = dict(response.headers)
        location = headers.get("location")
        if location and location.startswith(local_base):
            headers["location"] = DEPLOYED + location[len(local_base):]
        route.fulfill(response=response, headers=headers)

    context.route(DEPLOYED + "/**", handle)
    return context


def patch_playwright(local_base):
    new_context = Browser.new_context
    new_page = Browser.new_page
    persistent = BrowserType.launch_persistent_context

    def patched_new_context(self, *args, **kwargs):
        context = new_context(self, *args, **kwargs)
        return route_context(context, local_base)

    def patched_new_page(self, *args, **kwargs):
        page = new_page(self, *args, **kwargs)
        route_context(page.context, local_base)
        return page

    def patched_persistent(self, *args, **kwargs):
        context = persistent(self, *args, **kwargs)
        return route_context(context, local_base)

    Browser.new_context = patched_new_context
    Browser.new_page = patched_new_page
    BrowserType.launch_persistent_context = patched_persistent
    assert BrowserContext  # 컨텍스트 클래스는 바꾸지 않는다


def main():
    local_base, script = sys.argv[1], sys.argv[2]
    patch_requests(local_base)
    patch_playwright(local_base)
    sys.argv = [script] + sys.argv[3:]
    runpy.run_path(script, run_name="__main__")


if __name__ == "__main__":
    main()
