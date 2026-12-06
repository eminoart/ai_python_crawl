"""검증용: 원고 코드를 고치지 않고 Gemini 요청만 손본다(독자 파일 아님).

  LLM_LOG=<기록 파일> python route_gemini.py ch08/ai_disclosures.py

6장 `_output/route_to_local.py`의 Gemini 부분을 그대로 옮겼다(8장은 무대가
내 PC의 모의 서버라 페이지 주소를 돌릴 일이 없다).
- 이 검증 환경은 프록시가 키를 x-goog-api-key 헤더로 넣어 주는데,
  LiteLLM은 키를 ?key= 쿼리로 붙인다. 쿼리 키가 헤더보다 앞서 400이
  나므로 쿼리의 key만 지운다(독자 PC에서는 진짜 키라 필요 없음).
- KOREAN_FONT_FILE=<글꼴 파일>이 있으면 그 글꼴을 'AppleGothic'·
  'Malgun Gothic' 이름으로도 찾게 한다(7장 route_to_local.py의
  patch_fonts 그대로. chart.py의 글꼴 줄을 고치지 않고 리눅스에서 한글을
  그리려고).
- 환경 변수 LLM_LOG=<파일>이 있으면 Gemini 원래 응답의 modelVersion·
  usageMetadata·본문·보낸 프롬프트를 한 줄씩(JSON) 그 파일에 적는다.
"""
import json
import os
import runpy
import sys
import time
from urllib.parse import parse_qsl, urlencode

import httpx

GEMINI_HOST = "generativelanguage.googleapis.com"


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


def patch_fonts():
    """리눅스 검증 환경 전용(독자 PC에서는 필요 없다)."""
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
    script = sys.argv[1]
    patch_httpx()
    patch_fonts()
    sys.argv = [script] + sys.argv[2:]
    sys.path.insert(0, os.path.dirname(os.path.abspath(script)))
    runpy.run_path(script, run_name="__main__")


if __name__ == "__main__":
    main()
