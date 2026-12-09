"""연습 페이지 /05/와 바뀐 /03/remaining.json을 파일로 확인한다."""
import json
import re

from bs4 import BeautifulSoup

from conftest import SITE_DIR

API_DIR = SITE_DIR / "05" / "api"
QUESTION_FIELDS = ["id", "apt_id", "apt_name", "title", "date",
                   "answer_count", "internal_id", "staff_memo"]
ANSWER_FIELDS = ["no", "author", "date", "body"]


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def apt_name(apt_id):
    path = SITE_DIR / "03" / "apt" / f"{apt_id}.html"
    soup = BeautifulSoup(path.read_bytes(), "lxml")
    return soup.select_one("h1.name").get_text(strip=True)


def test_remaining_has_two_sold_out():
    remaining = read_json(SITE_DIR / "03" / "remaining.json")
    assert list(remaining) == [f"a{n:02d}" for n in range(1, 25)]
    assert all(type(value) is int and value >= 0
               for value in remaining.values())
    zeros = [code for code, value in remaining.items() if value == 0]
    assert zeros == ["a09", "a21"]
    assert remaining["a01"] == 37  # 3장 그림 3-3


def test_questions_list():
    data = read_json(API_DIR / "questions.json")
    assert list(data) == ["total", "questions"]
    questions = data["questions"]
    assert data["total"] == len(questions) == 12
    ids = [q["id"] for q in questions]
    assert ids == [f"q{n:02d}" for n in range(1, 13)]
    for question in questions:
        assert list(question) == QUESTION_FIELDS
        assert apt_name(question["apt_id"]) == question["apt_name"]
        assert re.fullmatch(r"2026-11-\d\d", question["date"])
        assert type(question["internal_id"]) is int


def test_answers_match_counts():
    questions = read_json(API_DIR / "questions.json")["questions"]
    files = sorted(path.name for path in (API_DIR / "answers").iterdir())
    assert files == [f"{q['id']}.json" for q in questions]
    empty = []
    for question in questions:
        data = read_json(API_DIR / "answers" / f"{question['id']}.json")
        assert list(data) == ["question_id", "answers"]
        assert data["question_id"] == question["id"]
        assert len(data["answers"]) == question["answer_count"]
        if not data["answers"]:
            empty.append(question["id"])
        for number, answer in enumerate(data["answers"], start=1):
            assert list(answer) == ANSWER_FIELDS
            assert answer["no"] == number
            assert answer["author"] in ("상담팀", "입주예정자")
            assert answer["date"] >= question["date"]
    assert empty == ["q05", "q11"]


def test_no_personal_looking_data():
    for path in API_DIR.rglob("*.json"):
        text = path.read_text(encoding="utf-8")
        assert "@" not in text  # 이메일 없음
        assert not re.search(r"\d{2,3}-\d{3,4}-\d{4}", text)  # 전화번호 없음
        for word in ("email", "phone", "nickname", "user"):
            assert word not in text
        assert re.search("[가-힣]", text) or '"answers": []' in text


def test_index_page_loads_json_from_same_site():
    html = (SITE_DIR / "05" / "index.html").read_text(encoding="utf-8")
    home = '<script src="/assets/home-link.js" defer></script>'  # 연습 사이트 홈 버튼
    assert "<script src" not in html.replace(home, "")  # 외부 라이브러리 없음
    assert "http" not in html.split("<script>")[1]
    assert 'const API = "/05/api/";' in html
    assert 'API + "questions.json"' in html
    assert 'API + "answers/" + question.id + ".json"' in html
    soup = BeautifulSoup(html, "lxml")
    # 받은 HTML에는 목록이 비어 있다(스크립트가 채움)
    assert soup.select_one("#qna-list").find_all("li") == []
    assert soup.select_one("#total").get_text() == ""
