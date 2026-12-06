"""2장 예제를 로컬 서버로 돌려 _output과 같은지 확인한다."""
import subprocess
import sys

import pytest

import courses
import practice_books
import select_lab
import table_to_dicts
from conftest import CH02, OUTPUT, recorded_output


def run_main(module, monkeypatch, capsys, url):
    monkeypatch.setattr(module, "URL", url)
    module.main()
    return capsys.readouterr().out.splitlines()


def test_select_lab(monkeypatch, capsys, page_url):
    lines = run_main(select_lab, monkeypatch, capsys, page_url)
    assert lines == recorded_output("select_lab.txt")
    assert lines[0] == " 3개  태그: a"
    assert lines[8] == " 0개  공백 그대로: .course sale"
    assert lines[14] == " 7개  후손: .steps li"
    assert lines[16] == " 3개  자식: .steps > li"


def test_lifespan_rows_agree_today(monkeypatch, capsys, page_url):
    lines = run_main(select_lab, monkeypatch, capsys, page_url)
    last_three = lines[-6:]
    assert [line[:3] for line in last_three[::2]] == [" 1개"] * 3
    assert set(last_three[1::2]) == {"      첫 값: 보고서 차트 만들기"}


def test_space_in_class_finds_nothing(page_url):
    soup = select_lab.get_soup(page_url)
    assert soup.select(".course sale") == []
    assert len(soup.select(".course.sale")) == 3


def test_none_and_index_errors(page_url):
    soup = select_lab.get_soup(page_url)
    with pytest.raises(AttributeError):
        soup.select_one(".price").get_text()
    with pytest.raises(IndexError):
        soup.select(".price")[0]


def test_table_to_dicts(monkeypatch, capsys, page_url):
    lines = run_main(table_to_dicts, monkeypatch, capsys, page_url)
    assert lines == recorded_output("table_to_dicts.txt")
    assert lines[0] == "행 수: 5"


def test_table_missing(monkeypatch, capsys, site_url):
    # 표가 없는 페이지(404.html)면 오류 대신 안내 한 줄
    url = site_url + "/404.html"
    lines = run_main(table_to_dicts, monkeypatch, capsys, url)
    assert lines == ["표를 찾지 못했습니다."]


def test_courses(monkeypatch, capsys, page_url):
    lines = run_main(courses, monkeypatch, capsys, page_url)
    assert lines == recorded_output("courses.txt")
    assert lines[0] == "강좌 수: 8"
    assert not any(line.startswith("r2") for line in lines)


def test_text_of_missing_is_empty(page_url):
    soup = select_lab.get_soup(page_url)
    card = soup.select_one(".course")
    assert courses.text_of(card, ".price") == ""


def test_korean_without_charset_header(page_url):
    # 로컬 서버는 charset을 안 보내도 meta charset으로 읽힘
    soup = select_lab.get_soup(page_url)
    title = soup.select_one("#page-title").get_text()
    assert title == "제휴 기관 강좌 안내"


def test_ai_comparison_record(page_url):
    folder = OUTPUT / "ai-selector"
    runs = ["run1", "run2", "run3", "run4"]
    result = subprocess.run(
        [sys.executable, "make_comparison.py", str(CH02), page_url,
         *runs],
        cwd=folder, capture_output=True, text=True, check=True)
    recorded = (folder / "comparison.txt").read_text(encoding="utf-8")
    assert result.stdout.splitlines() == recorded.splitlines()[1:]


def test_code_line_width():
    for path in CH02.glob("*.py"):
        for number, line in enumerate(path.read_text("utf-8").splitlines()):
            assert len(line) <= 80, f"{path.name}:{number + 1}"


@pytest.mark.deployed
def test_select_lab_deployed(capsys):
    # 연습 사이트에 /02/를 배포한 뒤에만 통과
    select_lab.main()
    lines = capsys.readouterr().out.splitlines()
    assert lines == recorded_output("select_lab.txt")


@pytest.mark.deployed
def test_courses_deployed(capsys):
    courses.main()
    lines = capsys.readouterr().out.splitlines()
    assert lines == recorded_output("courses.txt")


@pytest.mark.deployed
def test_table_to_dicts_deployed(capsys):
    table_to_dicts.main()
    lines = capsys.readouterr().out.splitlines()
    assert lines == recorded_output("table_to_dicts.txt")


@pytest.mark.network
def test_practice_books_real(capsys):
    practice_books.main()
    lines = capsys.readouterr().out.splitlines()
    assert lines == recorded_output("practice_books.txt")
