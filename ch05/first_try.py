"""4장 방법(requests)으로 특가 목록 쪽을 받아 본다."""
import requests
from bs4 import BeautifulSoup

URL = "https://crawlingstudy-dd3c9.web.app/06/"
USER_AGENT = "my-crawler/1.0 (+https://example.com/contact)"
HEADERS = {"User-Agent": USER_AGENT}
TIMEOUT = 10  # 초


def main():
    response = requests.get(URL, headers=HEADERS, timeout=TIMEOUT)
    soup = BeautifulSoup(response.content, "lxml")
    cards = soup.select(".deal")
    total = soup.select_one("#deal-total").get_text(strip=True)
    print("상태 코드:", response.status_code)
    print(f"특가 항목: {len(cards)}건")
    print("'총 N건' 칸:", repr(total))
    print("login.html이 들어 있나:", "login.html" in response.text)


if __name__ == "__main__":
    main()
