"""배포 전 검증용: 원고 코드를 고치지 않고 배포 주소 요청만 로컬 서빙으로 돌린다.

  python route_to_local.py http://127.0.0.1:8763 ch03/collect_all.py

requests.Session에 어댑터를 달아 https://crawlingstudy-dd3c9.web.app/…
요청을 http://127.0.0.1:8763/…로 보낸다. 스크립트의 주소 상수·출력은
그대로라 출력에는 배포 주소가 찍힌다(hosts 파일로 돌리는 것과 같은 효과).
독자가 쓰는 파일이 아니다(코드 검증관용).
"""
import runpy
import sys

import requests
from requests.adapters import HTTPAdapter

DEPLOYED = "https://crawlingstudy-dd3c9.web.app"


class LocalAdapter(HTTPAdapter):
    def __init__(self, local_base):
        super().__init__()
        self.local_base = local_base

    def send(self, request, **kwargs):
        request.url = self.local_base + request.url[len(DEPLOYED):]
        response = super().send(request, **kwargs)
        # 받은 쪽 주소(response.url)도 배포 주소로 되돌린다(hosts와 같게)
        if response.url.startswith(self.local_base):
            rest = response.url[len(self.local_base):]
            response.url = DEPLOYED + rest
        return response


def main():
    local_base, script = sys.argv[1], sys.argv[2]
    original_init = requests.Session.__init__

    def init(self, *args, **kwargs):
        original_init(self, *args, **kwargs)
        self.mount(DEPLOYED, LocalAdapter(local_base))

    requests.Session.__init__ = init
    sys.argv = [script]
    runpy.run_path(script, run_name="__main__")


if __name__ == "__main__":
    main()
