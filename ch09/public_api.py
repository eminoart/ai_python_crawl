"""실전: 공공데이터포털 아파트 매매 실거래가 API로 한 달 치를 본다."""
import os
from pathlib import Path

import pandas as pd
import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv

API_URL = ("https://apis.data.go.kr/1613000/RTMSDataSvcAptTrade/"
           "getRTMSDataSvcAptTrade")
USER_AGENT = "my-crawler/1.0 (+https://example.com/contact)"
TIMEOUT = 10  # 초
LAWD_CD = "11110"  # 지역 코드(법정동 코드 앞 다섯 자리): 서울 종로구
DEAL_YMD = "202609"  # 계약한 해와 달
ENV_FILE = Path(__file__).parent / ".env"  # DATA_GO_KR_KEY=… 한 줄


def request_xml(key):
    params = {"serviceKey": key, "LAWD_CD": LAWD_CD,
              "DEAL_YMD": DEAL_YMD, "numOfRows": 100}
    try:
        response = requests.get(API_URL, params=params, timeout=TIMEOUT,
                                headers={"User-Agent": USER_AGENT})
    except requests.RequestException as error:
        # 오류 글에는 키가 든 주소가 함께 나오므로 종류만 보인다
        raise SystemExit(f"요청 실패: {type(error).__name__}")
    # 키가 틀리면 403, 이유는 본문에 온다(그래서 바로 멈추지 않음)
    print("상태 코드:", response.status_code)
    return BeautifulSoup(response.content, "xml")


def result_of(soup):
    """결과 코드와 메시지. 키 오류는 다른 이름의 칸으로 온다."""
    code = soup.find(["resultCode", "returnReasonCode"])
    message = soup.find(["resultMsg", "returnAuthMsg"])
    return (code.get_text(strip=True) if code else "",
            message.get_text(strip=True) if message else "")


def items_of(soup):
    """<item> 하나를 한 행으로: 칸 이름은 응답의 태그 이름 그대로."""
    return [{tag.name: tag.get_text(strip=True)
             for tag in item.find_all(recursive=False)}
            for item in soup.find_all("item")]


def main():
    load_dotenv(ENV_FILE)
    key = os.getenv("DATA_GO_KR_KEY")
    if not key:
        raise SystemExit("DATA_GO_KR_KEY가 없습니다. ch09/.env를 보세요.")
    soup = request_xml(key)
    code, message = result_of(soup)
    print("결과 코드:", code, message)  # 키가 틀리면 그 이유
    rows = items_of(soup)
    if not rows:
        raise SystemExit(1)
    total = soup.find("totalCount")
    print(f"{DEAL_YMD} 거래 {total.get_text() if total else '?'}건 중 "
          f"{len(rows)}건")
    table = pd.DataFrame(rows)
    print("칸:", ", ".join(table.columns))
    print(table.head(3).to_string(index=False))


if __name__ == "__main__":
    main()
