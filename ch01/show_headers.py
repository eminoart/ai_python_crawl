"""보낸 요청 헤더와 받은 응답 헤더를 나눠 본다."""
import requests

URL = "https://httpbin.org/headers"  # 받은 요청 헤더를 그대로 돌려주는 주소
USER_AGENT = "my-crawler/1.0 (+https://example.com/contact)"
HEADERS = {"User-Agent": USER_AGENT}


def print_headers(title, headers):
    print(title)
    for name, value in headers.items():
        print(f"  {name}: {value}")


def main():
    plain = requests.get(URL, timeout=10)
    print("기본 User-Agent:", plain.json()["headers"]["User-Agent"])

    response = requests.get(URL, headers=HEADERS, timeout=10)
    print_headers("[보낸 요청 헤더]", response.request.headers)
    print_headers("[받은 응답 헤더]", response.headers)


if __name__ == "__main__":
    main()
