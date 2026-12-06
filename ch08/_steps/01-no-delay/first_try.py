"""일부러 만든 첫 시도: 150종목 상세를 간격 없이 받는다(따라 쓰지 말 것)."""
import time
from pathlib import Path

import pandas as pd
import requests
from bs4 import BeautifulSoup

BASE_URL = "http://localhost:8800/stock/"
USER_AGENT = "my-crawler/1.0 (+https://example.com/contact)"
TIMEOUT = 10  # 초
TOTAL = 150  # 시세표 위 '총 150종목'
CSV_PATH = Path(__file__).parent / "quotes_all.csv"


def text_of(tag, selector):
    found = tag.select_one(selector)
    if found is None:
        return ""  # 못 찾으면 빈 값
    return found.get_text(strip=True)


def read_item(code, html):
    soup = BeautifulSoup(html, "lxml")
    return {
        "종목코드": code,
        "종목명": text_of(soup, "h1.name"),
        "종가": text_of(soup, "strong.now"),
        "등락률": text_of(soup, "span.rate"),
        "거래량": text_of(soup, "dd.volume"),
    }


def main():
    started = time.time()
    rows = []
    with requests.Session() as session:
        session.headers["User-Agent"] = USER_AGENT
        for number in range(1, TOTAL + 1):
            code = f"VS{number:03d}"  # VS001 ~ VS150
            # 빨리 끝내려고 time.sleep(PAUSE)를 뺐다
            response = session.get(BASE_URL + "item/" + code,
                                   timeout=TIMEOUT)
            rows.append(read_item(code, response.content))
    df = pd.DataFrame(rows)
    df.to_csv(CSV_PATH, index=False, encoding="utf-8-sig")
    seconds = time.time() - started
    print(f"{CSV_PATH.name}에 {len(rows)}행 저장 ({seconds:.1f}초)")


if __name__ == "__main__":
    main()
