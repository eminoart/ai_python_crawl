"""regex_mini.py, practice_books.py, 책에 싣는 코드의 줄 길이."""
import pytest

import practice_books
import regex_mini
from conftest import CH03


def test_regex_mini_output(capsys):
    regex_mini.main()
    assert capsys.readouterr().out.splitlines() == [
        r"\d  →  ['1', '2', '0', '4']",
        r"\d+  →  ['1', '204']",
        "[0-9,]+  →  ['1,204']",
        "1204세대",
        r"(\d+)억  →  ['4']",
        r"(\d+)만  →  ['5000']",
        r"(\d+)년 (\d+)월  →  [('2027', '3')]",
    ]


def test_book_code_lines_within_80_chars():
    files = [path for path in CH03.rglob("*.py")
             if "tests" not in path.parts]
    assert files
    for path in files:
        for number, line in enumerate(
                path.read_text(encoding="utf-8").splitlines(), start=1):
            assert len(line) <= 80, f"{path.name}:{number}"


@pytest.mark.network
def test_practice_books_real(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(practice_books, "CSV_PATH", tmp_path / "b.csv")
    practice_books.main()
    lines = capsys.readouterr().out.splitlines()
    assert lines == [
        "1쪽: https://books.toscrape.com/ → 누적 20권",
        "2쪽: https://books.toscrape.com/catalogue/page-2.html"
        " → 누적 40권",
        "행 수: 40",
    ]
    text = (tmp_path / "b.csv").read_text(encoding="utf-8-sig")
    assert text.splitlines()[1] == "A Light in the Attic,£51.77"
