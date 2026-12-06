"""실전: 금융감독원 OpenDART 공시검색 API로 최근 공시 몇 건을 본다."""
import os
from datetime import date, timedelta
from pathlib import Path

import requests
from dotenv import load_dotenv

LIST_URL = "https://opendart.fss.or.kr/api/list.json"
USER_AGENT = "my-crawler/1.0 (+https://example.com/contact)"
TIMEOUT = 10  # 초
ENV_FILE = Path(__file__).parent / ".env"  # DART_API_KEY=… 한 줄


def main():
    load_dotenv(ENV_FILE)
    key = os.getenv("DART_API_KEY")
    if not key:
        raise SystemExit("DART_API_KEY가 없습니다. ch08/.env를 보세요.")
    today = date.today()
    params = {
        "crtfc_key": key,
        "bgn_de": (today - timedelta(days=7)).strftime("%Y%m%d"),
        "end_de": today.strftime("%Y%m%d"),
        "page_count": 5,  # 한 쪽에 5건만
    }
    response = requests.get(LIST_URL, params=params, timeout=TIMEOUT,
                            headers={"User-Agent": USER_AGENT})
    print("상태 코드:", response.status_code)
    data = response.json()
    # 키가 틀려도 200이 온다. 본문의 status를 봐야 한다
    print("본문 status:", data["status"], data["message"])
    if data["status"] != "000":  # 000이 정상
        raise SystemExit(1)
    shown = len(data["list"])
    print(f"최근 7일 공시 {data['total_count']}건 중 {shown}건")
    for item in data["list"]:
        print(item["rcept_dt"], item["corp_name"], item["report_nm"])


if __name__ == "__main__":
    main()
