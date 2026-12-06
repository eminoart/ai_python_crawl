"""배포 전 검증용: 원고 코드를 고치지 않고 배포 주소 요청만 로컬 서빙으로 돌린다.

  python route_to_local.py http://127.0.0.1:8770 ch07/ai_reviews.py

6장 _output/route_to_local.py에 4장 방식의 requests 어댑터를 더한 것이다
(7장은 requests 파일과 Crawl4AI 파일이 함께 있다).

- Crawl4AI 브라우저(Playwright async API, 비교용 sync API도): 새 컨텍스트마다 context.route()를
  걸어 https://crawlingstudy-dd3c9.web.app/… 요청을 로컬 서빙에서 받아
  그대로 돌려준다. 페이지 주소(result.url)와 출력에는 배포 주소가 찍힌다.
- Crawl4AI robots.txt 확인(check_robots_txt=True): 브라우저가 아니라
  aiohttp로 따로 받으므로 RobotsParser.can_fetch의 주소만 로컬로 바꾼다.
- Gemini(이 검증 환경 전용): 프록시가 키를 x-goog-api-key 헤더로 넣어
  주는데, LiteLLM은 기본 엔드포인트에서 키를 ?key= 쿼리로 붙인다.
  쿼리 키가 헤더보다 앞서 400이 나므로 쿼리의 key만 지운다(독자 PC에서는
  진짜 키라 필요 없음). 환경 변수 LLM_LOG=<파일>이 있으면 Gemini 원래
  응답의 modelVersion·usageMetadata·본문을 한 줄씩(JSON) 그 파일에 적는다.
독자가 쓰는 파일이 아니다(코드 검증관용).
"""
import json
import os
import runpy
import sys
import time
from urllib.parse import parse_qsl, urlencode

import httpx
import requests
from requests.adapters import HTTPAdapter
from playwright.async_api import Browser
from playwright.sync_api import Browser as SyncBrowser

DEPLOYED = "https://crawlingstudy-dd3c9.web.app"
GEMINI_HOST = "generativelanguage.googleapis.com"


def patch_browser(local_base):
    new_context = Browser.new_context

    async def handle(route):
        url = route.request.url
        local = local_base + url[len(DEPLOYED):]
        try:
            response = await route.fetch(url=local, max_redirects=0)
            await route.fulfill(response=response)
        except Exception:  # 페이지를 닫은 뒤 늦게 끝난 요청(remaining.json)
            pass

    new_page = Browser.new_page

    async def patched_new_context(self, *args, **kwargs):
        context = await new_context(self, *args, **kwargs)
        await context.route(DEPLOYED + "/**", handle)
        return context

    async def patched_new_page(self, *args, **kwargs):
        page = await new_page(self, *args, **kwargs)
        await page.context.route(DEPLOYED + "/**", handle)
        return page

    Browser.new_context = patched_new_context
    Browser.new_page = patched_new_page


def patch_sync_browser(local_base):
    """5장 방식(sync API) 비교 파일용. 5장 route_to_local.py와 같다."""
    new_context = SyncBrowser.new_context
    new_page = SyncBrowser.new_page

    def handle(route):
        url = route.request.url
        local = local_base + url[len(DEPLOYED):]
        response = route.fetch(url=local, max_redirects=0)
        route.fulfill(response=response)

    def patched_new_context(self, *args, **kwargs):
        context = new_context(self, *args, **kwargs)
        context.route(DEPLOYED + "/**", handle)
        return context

    def patched_new_page(self, *args, **kwargs):
        page = new_page(self, *args, **kwargs)
        page.context.route(DEPLOYED + "/**", handle)
        return page

    SyncBrowser.new_context = patched_new_context
    SyncBrowser.new_page = patched_new_page


def patch_robots(local_base):
    from crawl4ai.utils import RobotsParser

    can_fetch = RobotsParser.can_fetch

    async def patched(self, url, user_agent="*"):
        if url.startswith(DEPLOYED):
            url = local_base + url[len(DEPLOYED):]
        return await can_fetch(self, url, user_agent)

    RobotsParser.can_fetch = patched


def log_gemini(request, response):
    path = os.environ.get("LLM_LOG")
    if not path:
        return
    body = json.loads(response.content)
    texts = [part.get("text", "")
             for cand in body.get("candidates", [])
             for part in cand.get("content", {}).get("parts", [])]
    record = {
        "time_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "status": response.status_code,
        "url": str(request.url),
        "modelVersion": body.get("modelVersion"),
        "usageMetadata": body.get("usageMetadata"),
        "text": "".join(texts),
        "error": body.get("error"),
        "prompt": json.loads(request.content),
    }
    with open(path, "a", encoding="utf-8") as file:
        file.write(json.dumps(record, ensure_ascii=False) + "\n")


def strip_key(request):
    if request.url.host != GEMINI_HOST or not request.url.query:
        return request
    params = parse_qsl(request.url.query.decode())
    kept = [(k, v) for k, v in params if k != "key"]
    request.url = request.url.copy_with(query=urlencode(kept).encode())
    return request


def patch_httpx():
    async_send = httpx.AsyncClient.send
    sync_send = httpx.Client.send

    async def patched_async(self, request, *args, **kwargs):
        request = strip_key(request)
        response = await async_send(self, request, *args, **kwargs)
        if request.url.host == GEMINI_HOST:
            await response.aread()
            log_gemini(request, response)
        return response

    def patched_sync(self, request, *args, **kwargs):
        request = strip_key(request)
        response = sync_send(self, request, *args, **kwargs)
        if request.url.host == GEMINI_HOST:
            response.read()
            log_gemini(request, response)
        return response

    httpx.AsyncClient.send = patched_async
    httpx.Client.send = patched_sync


class LocalAdapter(HTTPAdapter):
    """requests(collect_*.py)용: 4장 route_to_local.py와 같다."""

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


def patch_fonts():
    """리눅스 검증 환경 전용: KOREAN_FONT_FILE의 글꼴을 'AppleGothic'·
    'Malgun Gothic' 이름으로도 찾게 한다(chart.py의 글꼴 두 줄을 고치지
    않고 한글을 그리려고). 독자 PC에서는 필요 없다."""
    path = os.environ.get("KOREAN_FONT_FILE")
    if not path:
        return
    import dataclasses

    from matplotlib import font_manager

    font_manager.fontManager.addfont(path)
    entry = font_manager.ttfFontProperty(font_manager.get_font(path))
    for name in ("AppleGothic", "Malgun Gothic"):
        alias = dataclasses.replace(entry, name=name)
        font_manager.fontManager.ttflist.append(alias)


def main():
    local_base, script = sys.argv[1], sys.argv[2]
    patch_browser(local_base)
    patch_sync_browser(local_base)
    patch_robots(local_base)
    patch_requests(local_base)
    patch_fonts()
    patch_httpx()
    sys.argv = [script] + sys.argv[3:]
    sys.path.insert(0, os.path.dirname(os.path.abspath(script)))
    runpy.run_path(script, run_name="__main__")


if __name__ == "__main__":
    main()
