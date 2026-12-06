"""timeout은 전체 시간이 아니라 응답 없이 기다리는 한도다."""
import time

import requests

USER_AGENT = "my-crawler/1.0 (+https://example.com/contact)"
HEADERS = {"User-Agent": USER_AGENT}
TIMEOUT = 3  # 초
# 5초 동안 한 바이트도 보내지 않는 주소
SILENT_URL = "https://httpbin.org/delay/5"
# 6초 동안 1초에 1바이트씩 보내는 주소
DRIP_URL = "https://httpbin.org/drip?duration=6&numbytes=6&delay=0"


def timed_get(url):
    start = time.monotonic()
    try:
        response = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
        result = f"상태 코드 {response.status_code}"
    except requests.Timeout:
        result = "timeout으로 멈춤"
    seconds = time.monotonic() - start
    print(url)
    print(f"  -> {result}, 약 {seconds:.0f}초 걸림")


def main():
    timed_get(SILENT_URL)
    timed_get(DRIP_URL)


if __name__ == "__main__":
    main()
