"""주소를 요청해 응답을 확인한다."""
import sys

import requests

USER_AGENT = "my-crawler/1.0 (+https://example.com/contact)"
HEADERS = {"User-Agent": USER_AGENT}
TIMEOUT = 10  # 초


def fetch(url):
    """요청 결과를 딕셔너리 하나로 돌려준다."""
    response = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
    # 거쳐 온 응답(history)과 마지막 응답의 상태 코드
    codes = [r.status_code for r in response.history]
    codes.append(response.status_code)
    return {"url": url, "codes": codes, "final_url": response.url}


def main():
    if len(sys.argv) < 2:
        print("사용법: python ch01/fetch.py <주소>")
        sys.exit(1)
    result = fetch(sys.argv[1])
    print("상태 코드:", result["codes"])
    print("도착 주소:", result["final_url"])


if __name__ == "__main__":
    main()
