"""공식 경로(가상 OpenAPI)로 시세를 받아 화면 수집 결과와 맞춰 본다."""
import os
from pathlib import Path

import pandas as pd
import requests
from dotenv import load_dotenv

API_URL = "http://localhost:8800/stock/openapi/v1/quotes"
USER_AGENT = "my-crawler/1.0 (+https://example.com/contact)"
TIMEOUT = 10  # 초
HERE = Path(__file__).parent
ENV_FILE = HERE / ".env"  # STOCK_API_KEY=… 한 줄. 저장소에 올리지 않음
CSV_PATH = HERE / "quotes.csv"  # collect_quotes.py가 만든 표


def fetch_all(key):
    """쪽을 넘기며 전 종목을 받는다(has_more가 False일 때까지)."""
    items, page = [], 1
    while True:
        params = {"api_key": key, "page": page, "per_page": 100}
        response = requests.get(API_URL, params=params, timeout=TIMEOUT,
                                headers={"User-Agent": USER_AGENT})
        response.raise_for_status()  # 401(키 문제) 등은 여기서 멈춤
        data = response.json()
        items += data["items"]
        if not data["has_more"]:
            return items
        page += 1


def main():
    load_dotenv(ENV_FILE)  # .env의 값을 환경 변수로 읽어 들임
    key = os.getenv("STOCK_API_KEY")
    if not key:
        raise SystemExit("STOCK_API_KEY가 없습니다. ch08/.env를 보세요.")
    items = fetch_all(key)
    print(f"공식 API: {len(items)}종목")
    api = pd.DataFrame(items).set_index("code")
    screen = pd.read_csv(CSV_PATH, encoding="utf-8-sig")
    screen = screen.set_index("종목코드")
    api = api.loc[screen.index]  # 화면에서 받은 종목만
    won = api["trade_value"]  # API는 원 단위
    million = screen["거래대금(백만 원)"]  # 화면은 백만 원 단위
    checks = {
        "종가": api["close"] == screen["종가"],
        "거래량": api["volume"] == screen["거래량"],
        "거래대금(그대로)": won == million,
        "거래대금(원 → 백만 원)": (won / 1_000_000).round() == million,
    }
    print(f"화면 {len(screen)}종목과 대조")
    for name, same in checks.items():
        print(f"  {name}: {same.sum()}/{len(same)} 일치")
    code = screen.index[0]
    print(f"예) {code} 화면 {million[code]:,}(백만 원)"
          f" · API {won[code]:,}(원)")


if __name__ == "__main__":
    main()
