"""연습 페이지 /02/가 2장 설계대로 생겼는지 확인한다."""
from collections import Counter

from bs4 import BeautifulSoup

from conftest import SITE

HTML = (SITE / "02" / "index.html").read_text(encoding="utf-8")
SOUP = BeautifulSoup(HTML, "lxml")


def count(selector):
    return len(SOUP.select(selector))


def test_head_and_no_script():
    assert SOUP.select_one('meta[charset="UTF-8"]') is not None
    assert SOUP.html["lang"] == "ko"
    # 연습 사이트 홈 버튼(사람 브라우저에서만 그림) 말고는 스크립트가 없다
    assert count('script:not([src="/assets/home-link.js"])') == 0


def test_ids_are_unique():
    ids = [tag["id"] for tag in SOUP.select("[id]")]
    assert Counter(ids).most_common(1)[0][1] == 1
    assert {"page-title", "notice", "timetable"} <= set(ids)


def test_course_cards():
    assert count(".course-list > .course") == 8
    assert count(".course-list > .course.sale") == 3
    assert count(".recommend .course") == 3
    assert count(".course") == 11  # 추천 영역까지
    for card in SOUP.select(".course"):
        assert card["data-course-id"]
        for part in (".name", ".schedule", ".fee"):
            assert len(card.select(part)) == 1


def test_course_ids_are_unique():
    ids = [card["data-course-id"] for card in SOUP.select(".course")]
    assert len(set(ids)) == 11


def test_links_and_nested_list():
    assert count("a") == 3
    assert count('a[target="_blank"]') == 2
    assert count(".steps li") == 7
    assert count(".steps > li") == 3


def test_timetable():
    assert count("#timetable thead th") == 4
    assert count("#timetable tbody tr") == 5
    assert count("#timetable tbody td") == 20


def test_copied_path_is_third_card_name():
    # 크롬 Copy selector 규칙(DevTools DOMPath)으로 계산한 값
    path = "body > main > div.course-list > div:nth-child(3) > h3"
    found = SOUP.select(path)
    assert len(found) == 1
    assert found[0].get_text() == "보고서 차트 만들기"
