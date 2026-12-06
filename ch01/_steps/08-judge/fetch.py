"""주소를 요청해 응답을 확인한다."""
import sys

import requests

USER_AGENT = "my-crawler/1.0 (+https://example.com/contact)"
HEADERS = {"User-Agent": USER_AGENT}
TIMEOUT = 10  # 초


def fetch(url):
    """요청 결과를 딕셔너리 하나로 돌려준다."""
    result = {"url": url, "codes": [], "final_url": "", "error": ""}
    try:
        response = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
    except requests.Timeout:
        result["error"] = "timeout"
        return result
    except (requests.exceptions.MissingSchema,
            requests.exceptions.InvalidSchema,
            requests.exceptions.InvalidURL):
        result["error"] = "bad-url"  # 주소 형식이 틀림
        return result
    except requests.TooManyRedirects:
        result["error"] = "redirect-loop"  # 이동이 끝나지 않음
        return result
    except requests.RequestException:
        result["error"] = "conn-error"
        return result
    # 거쳐 온 응답(history)과 마지막 응답의 상태 코드
    result["codes"] = [r.status_code for r in response.history]
    result["codes"].append(response.status_code)
    result["final_url"] = response.url
    return result


def judge(result):
    if result["error"] in ("timeout", "conn-error"):
        return "서버 오류·응답 없음"
    if result["error"]:  # bad-url, redirect-loop
        return "거부·없음"
    status = result["codes"][-1]
    if status >= 500:
        return "서버 오류·응답 없음"
    if status == 429:
        return "너무 많이 요청함"
    if status >= 400:
        return "거부·없음"
    if len(result["codes"]) > 1 or status >= 300:
        return "이동함"
    return "정상"


def main():
    if len(sys.argv) < 2:
        print("사용법: python ch01/fetch.py <주소>")
        sys.exit(1)
    result = fetch(sys.argv[1])
    print("상태 코드:", result["codes"] or result["error"])
    print("도착 주소:", result["final_url"])
    print("판정:", judge(result))


if __name__ == "__main__":
    main()
