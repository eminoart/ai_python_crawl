"""첫 시도 + 요청 로그 + 1초 간격: 150종목 상세를 천천히 받는다."""
import time
from collections import Counter
from pathlib import Path

import pandas as pd
import requests
from bs4 import BeautifulSoup

BASE_URL = "http://localhost:8800/stock/"
USER_AGENT = "my-crawler/1.0 (+https://example.com/contact)"
TIMEOUT = 10  # 초
PAUSE = 1  # 요청 사이에 쉬는 초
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
    log = Counter()  # 상태 코드별 횟수
    with requests.Session() as session:
        session.headers["User-Agent"] = USER_AGENT
        for number in range(1, TOTAL + 1):
            code = f"VS{number:03d}"  # VS001 ~ VS150
            time.sleep(PAUSE)  # 뺐던 간격을 되돌림
            response = session.get(BASE_URL + "item/" + code,
                                   timeout=TIMEOUT)
            log[response.status_code] += 1
            rows.append(read_item(code, response.content))
    df = pd.DataFrame(rows)
    df.to_csv(CSV_PATH, index=False, encoding="utf-8-sig")
    seconds = time.time() - started
    print("요청 로그:", " · ".join(f"{status} {count}번"
                                for status, count in log.items()))
    blank = sum(1 for row in rows if row["종목명"] == "")
    print(f"종목명이 빈 행: {blank}")
    print(f"{CSV_PATH.name}에 {len(rows)}행 저장 ({seconds:.1f}초)")


if __name__ == "__main__":
    main()
