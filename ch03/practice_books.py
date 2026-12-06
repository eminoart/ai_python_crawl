"""books.toscrape.com 목록을 2쪽까지 넘기며 제목·가격을 CSV로 저장한다."""
import time
from pathlib import Path
from urllib.parse import urljoin

import pandas as pd
import requests
from bs4 import BeautifulSoup

START_URL = "https://books.toscrape.com/"
USER_AGENT = "my-crawler/1.0 (+https://example.com/contact)"
TIMEOUT = 10  # 초
PAUSE = 1  # 요청 사이에 쉬는 초
MAX_PAGES = 2  # 연습이라 2쪽까지만
CSV_PATH = Path(__file__).parent / "books.csv"


def main():
    rows = []
    url = START_URL
    with requests.Session() as session:
        session.headers["User-Agent"] = USER_AGENT
        for page in range(1, MAX_PAGES + 1):
            time.sleep(PAUSE)
            response = session.get(url, timeout=TIMEOUT)
            soup = BeautifulSoup(response.content, "lxml")
            for book in soup.select("article.product_pod"):
                title = book.select_one("h3 a")["title"]
                price = book.select_one(".price_color").get_text()
                rows.append({"제목": title, "가격": price})
            print(f"{page}쪽: {url} → 누적 {len(rows)}권")
            next_link = soup.select_one("li.next a")
            if next_link is None:
                break  # 마지막 쪽
            url = urljoin(url, next_link["href"])
    df = pd.DataFrame(rows)
    df.to_csv(CSV_PATH, index=False, encoding="utf-8-sig")
    print("행 수:", len(df))


if __name__ == "__main__":
    main()
