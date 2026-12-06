"""2장의 세 셀렉터를 /news/ 목록에 그대로 돌려 몇 개가 걸리는지 본다."""
import argparse
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from collect_news import BASE_URL

USER_AGENT = "my-crawler/1.0 (+https://example.com/contact)"
HEADERS = {"User-Agent": USER_AGENT}
TIMEOUT = 10  # 초

SELECTORS = [  # 목록 1쪽 셋째 기사(n018)를 가리키는 셀렉터들
    ("복사한 경로", "body > main > ul.news-list > li:nth-child(3) > h2"),
    ("순번", ".news-list > li:nth-child(3) .title"),
    ("뜻 있는 이름", '[data-article-id="n018"] [data-field="title"]'),
    ("날짜(이름 없음)", '[data-article-id="n018"] .date'),
]


def get_soup(url):
    response = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
    if response.status_code != 200:  # 오류·차단 화면이면 모두 0개로 보임
        raise SystemExit(f"멈춤: {response.status_code} {url}")
    return BeautifulSoup(response.content, "lxml")


def first_text(found):
    if not found:
        return "(없음)"
    text = found[0].get_text(" ", strip=True)  # 조각 사이에 공백
    return text[:20].rstrip()  # 길면 앞 20자만


def main():
    parser = argparse.ArgumentParser(description="세 셀렉터 개수 세기")
    parser.add_argument("--base-url", default=BASE_URL, help="서버 주소")
    soup = get_soup(urljoin(parser.parse_args().base_url, "/news/"))
    for kind, selector in SELECTORS:
        found = soup.select(selector)
        print(f"{len(found):>2}개  {kind}: {selector}")
        print(f"      첫 값: {first_text(found)}")


if __name__ == "__main__":
    main()
