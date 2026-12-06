"""강좌 목록에서 강좌명·일정·수강료를 뽑는다."""
import requests
from bs4 import BeautifulSoup

URL = "https://crawlingstudy-dd3c9.web.app/02/"
USER_AGENT = "my-crawler/1.0 (+https://example.com/contact)"
HEADERS = {"User-Agent": USER_AGENT}
TIMEOUT = 10  # 초

CARD = ".course-list > .course"  # 추천 영역의 .course는 빼고


def text_of(card, selector):
    tag = card.select_one(selector)
    if tag is None:
        return ""  # 못 찾으면 빈 값
    return tag.get_text(strip=True)


def main():
    response = requests.get(URL, headers=HEADERS, timeout=TIMEOUT)
    soup = BeautifulSoup(response.content, "lxml")
    cards = soup.select(CARD)
    print("강좌 수:", len(cards))
    for card in cards:
        course_id = card["data-course-id"]
        name = text_of(card, ".name")
        schedule = text_of(card, ".schedule")
        fee = text_of(card, ".fee")
        print(f"{course_id} | {name} | {schedule} | {fee}")


if __name__ == "__main__":
    main()
