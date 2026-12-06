"""GET과 POST로 값을 보내고 서버가 받은 모습을 확인한다."""
import requests

BASE = "https://httpbin.org"  # 받은 요청을 그대로 돌려주는 시험용 서비스
USER_AGENT = "my-crawler/1.0 (+https://example.com/contact)"
HEADERS = {"User-Agent": USER_AGENT}
VALUES = {"keyword": "노트북", "page": 2}


def main():
    response = requests.get(f"{BASE}/get", params=VALUES,
                            headers=HEADERS, timeout=10)
    print("GET 주소:", response.url)
    print("서버가 받은 값:", response.json()["args"])

    response = requests.post(f"{BASE}/post", data=VALUES,
                             headers=HEADERS, timeout=10)
    print("POST 폼으로 보낸 값:", response.json()["form"])

    response = requests.post(f"{BASE}/post", json=VALUES,
                             headers=HEADERS, timeout=10)
    print("POST JSON으로 보낸 값:", response.json()["json"])

    response = requests.get(f"{BASE}/post", headers=HEADERS, timeout=10)
    print("/post에 GET으로 보내면:", response.status_code)


if __name__ == "__main__":
    main()
