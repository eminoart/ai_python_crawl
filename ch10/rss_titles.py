"""실전 상자: 공공기관 RSS에서 제목·링크·날짜만 받는다(본문은 받지 않음).

고용노동부 「정책자료」 RSS. 공공누리 제1유형 자료는 출처를 밝히면
쓸 수 있다(저작권정책). 날짜 칸은 pubDate가 아니라 dc:date다.
"""
from collections import Counter
from email.utils import parsedate_to_datetime

import requests
from bs4 import BeautifulSoup

URL = "https://www.moel.go.kr/rss/policy.do"
USER_AGENT = "my-crawler/1.0 (+https://example.com/contact)"
TIMEOUT = 10  # 초


def item_date(item):
    """dc:date(2026-12-04 09:…)는 앞 10자, pubDate(Thu, 04 Dec …)는 풀어서."""
    if item.find("dc:date"):
        return item.find("dc:date").get_text(strip=True)[:10]
    if item.find("pubDate"):
        text = item.find("pubDate").get_text(strip=True)
        return parsedate_to_datetime(text).strftime("%Y-%m-%d")
    return ""


def read_items(xml):
    """<item>마다 제목·링크·날짜."""
    soup = BeautifulSoup(xml, "xml")  # lxml의 XML 파서
    return [{"제목": item.find("title").get_text(strip=True),
             "링크": item.find("link").get_text(strip=True),
             "날짜": item_date(item)}
            for item in soup.find_all("item")]


def main():
    try:
        response = requests.get(URL, headers={"User-Agent": USER_AGENT},
                                timeout=TIMEOUT)
    except requests.RequestException:  # 연결이 끊김·시간 초과
        raise SystemExit(f"멈춤: 연결 실패 {URL}")
    print("상태 코드:", response.status_code)
    if response.status_code != 200:
        raise SystemExit(f"멈춤: {response.status_code} {URL}")
    rows = read_items(response.content)
    print(f"항목 {len(rows)}개 (출처: 고용노동부)")
    for day, n in sorted(Counter(r["날짜"] for r in rows).items()):
        print(f"  {day}: {n}개")
    latest = sorted(rows, key=lambda r: r["날짜"], reverse=True)
    for row in latest[:3]:  # RSS는 항목 순서를 정하지 않는다
        print(f"  {row['날짜']}  {row['제목'][:30]}")


if __name__ == "__main__":
    main()
