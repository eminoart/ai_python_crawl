"""quotes.toscrape.com/scroll이 부르는 데이터 주소를 2쪽까지 받는다."""
import json
import time
from pathlib import Path

import requests

API_URL = "https://quotes.toscrape.com/api/quotes"
USER_AGENT = "my-crawler/1.0 (+https://example.com/contact)"
TIMEOUT = 10  # 초
PAUSE = 1  # 요청 사이에 쉬는 초
MAX_PAGES = 2  # 연습이라 2쪽까지만
JSON_PATH = Path(__file__).parent / "quotes.json"


def main():
    quotes = []
    with requests.Session() as session:
        session.headers["User-Agent"] = USER_AGENT
        for page in range(1, MAX_PAGES + 1):
            time.sleep(PAUSE)
            params = {"page": page}  # 주소 뒤에 ?page=1로 붙음
            response = session.get(API_URL, params=params,
                                   timeout=TIMEOUT)
            response.raise_for_status()
            data = response.json()
            for quote in data["quotes"]:
                quotes.append({"text": quote["text"],
                               "author": quote["author"]["name"],
                               "tags": quote["tags"]})
            print(f"{page}쪽: {response.url} → 누적 {len(quotes)}개")
            if not data["has_next"]:
                break  # 마지막 쪽
    with open(JSON_PATH, "w", encoding="utf-8") as file:
        json.dump(quotes, file, ensure_ascii=False, indent=2)
    print(f"저장: {JSON_PATH.name} ({len(quotes)}개)")


if __name__ == "__main__":
    main()
