"""AI 코드를 고치지 않고 실행하면서, 끝났을 때 화면 상태를 옆에서 기록한다.

  python observe.py <로컬 주소> <ai_code.py>

- 배포 주소 요청은 ../route_to_local.py와 같은 방법으로 로컬 서빙으로 돌린다.
- browser.close()가 불리기 직전에 열린 쪽마다 화면에 그려진 특가 카드
  수(.deal), '더 보기' 버튼 상태, 안내 창이 열려 있는지를 [관찰] 줄로
  stderr에 찍는다. 특가 JSON 요청이 나갈 때도 [관찰] 줄을 찍는다.
- AI 코드의 동작·대기 시간은 바꾸지 않는다(관찰 코드는 닫기 직전에 한 번
  페이지 안에서 숫자를 읽을 뿐).
"""
import runpy
import sys
import time
from pathlib import Path

from playwright.sync_api import Browser

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import route_to_local  # noqa: E402

STARTED = time.time()
SNAPSHOT = """() => {
  const more = document.querySelector('#more');
  const notice = document.querySelector('#notice');
  return {
    url: location.href,
    deals: document.querySelectorAll('.deal').length,
    total: (document.querySelector('#deal-total') || {}).textContent,
    more: more ? more.textContent : '(없음)',
    notice_open: notice ? !notice.hidden : null,
  };
}"""


def note(text):
    seconds = time.time() - STARTED
    print(f"[관찰 {seconds:5.1f}초] {text}", file=sys.stderr, flush=True)


def patch_observer():
    original_close = Browser.close

    def close(self, *args, **kwargs):
        for context in self.contexts:
            for page in context.pages:
                try:
                    note(f"닫기 직전 화면: {page.evaluate(SNAPSHOT)}")
                except Exception as error:  # 관찰 실패는 기록만
                    note(f"화면을 읽지 못함: {error}")
        return original_close(self, *args, **kwargs)

    Browser.close = close
    original_route = route_to_local.route_context

    def route_context(context, local_base):
        context.on("request", lambda request: note(
            "요청 " + request.url.split("/")[-1])
            if "/data/deals-" in request.url else None)
        return original_route(context, local_base)

    route_to_local.route_context = route_context


def main():
    local_base, script = sys.argv[1], sys.argv[2]
    route_to_local.patch_requests(local_base)
    route_to_local.patch_playwright(local_base)
    patch_observer()
    sys.argv = [script]
    runpy.run_path(script, run_name="__main__")


if __name__ == "__main__":
    main()
