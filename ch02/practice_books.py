"""books.toscrape.com 첫 화면에서 책 제목 셀렉터가 몇 개 걸리는지 센다."""
import requests
from bs4 import BeautifulSoup

URL = "https://books.toscrape.com/"
USER_AGENT = "my-crawler/1.0 (+https://example.com/contact)"
HEADERS = {"User-Agent": USER_AGENT}
TIMEOUT = 10  # 초

SELECTOR = "article.product_pod h3 a"


def main():
    response = requests.get(URL, headers=HEADERS, timeout=TIMEOUT)
    soup = BeautifulSoup(response.content, "lxml")
    links = soup.select(SELECTOR)
    print("개수:", len(links))
    if links:
        print("첫 제목(화면 글자):", links[0].get_text(strip=True))
        print("첫 제목(title 속성):", links[0]["title"])


if __name__ == "__main__":
    main()
