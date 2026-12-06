"""셀렉터를 바꿔 가며 몇 개가 걸리는지 나란히 본다."""
import requests
from bs4 import BeautifulSoup

URL = "https://crawlingstudy-dd3c9.web.app/02/"
USER_AGENT = "my-crawler/1.0 (+https://example.com/contact)"
HEADERS = {"User-Agent": USER_AGENT}
TIMEOUT = 10  # 초

SELECTORS = [
    ("태그", "a"),
    ("id", "#notice"),
    ("class", ".sale"),
    ("class 두 개", ".course.sale"),
    ("공백 그대로", ".course sale"),  # 틀린 예
    ("속성", "[data-course-id]"),
    ("속성 값", 'a[target="_blank"]'),
    ("후손", ".steps li"),
    ("자식", ".steps > li"),
    # 같은 강좌명을 세 가지 방법으로
    ("복사한 경로", "body > main > div.course-list > div:nth-child(3) > h3"),
    ("순번", ".course-list > div:nth-child(3) .name"),
    ("뜻 있는 이름", '[data-course-id="c103"] .name'),
]


def get_soup(url):
    response = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
    # 바이트를 넘기면 HTML의 meta charset을 보고 읽음
    return BeautifulSoup(response.content, "lxml")


def first_text(found):
    if not found:
        return "(없음)"
    text = found[0].get_text(" ", strip=True)  # 조각 사이에 공백
    return text[:20].rstrip()  # 길면 앞 20자만


def main():
    soup = get_soup(URL)
    for kind, selector in SELECTORS:
        found = soup.select(selector)
        print(f"{len(found):>2}개  {kind}: {selector}")
        print(f"      첫 값: {first_text(found)}")


if __name__ == "__main__":
    main()
