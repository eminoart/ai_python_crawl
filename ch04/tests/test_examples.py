"""practice_quotes.py, 책에 싣는 코드의 줄 길이, /05/ 화면(브라우저)."""
import json

import pytest

import practice_quotes
from conftest import CH04


def test_book_code_lines_within_72_chars():
    files = [path for path in CH04.rglob("*.py")
             if "tests" not in path.parts and "_output" not in path.parts]
    assert len(files) == 5
    for path in files:
        for number, line in enumerate(
                path.read_text(encoding="utf-8").splitlines(), start=1):
            assert len(line) <= 72, f"{path.name}:{number}"


@pytest.mark.network
def test_practice_quotes_real(tmp_path, monkeypatch, capsys):
    json_path = tmp_path / "quotes.json"
    monkeypatch.setattr(practice_quotes, "JSON_PATH", json_path)
    practice_quotes.main()
    assert capsys.readouterr().out.splitlines() == [
        "1쪽: https://quotes.toscrape.com/api/quotes?page=1 → 누적 10개",
        "2쪽: https://quotes.toscrape.com/api/quotes?page=2 → 누적 20개",
        "저장: quotes.json (20개)",
    ]
    quotes = json.loads(json_path.read_text(encoding="utf-8"))
    assert len(quotes) == 20
    assert list(quotes[0]) == ["text", "author", "tags"]
    assert quotes[0]["author"] == "Albert Einstein"
    assert quotes[0]["text"].startswith("“The world")


def test_qna_page_in_browser(site):
    """/05/을 브라우저로 열면 스크립트가 목록과 답변을 그린다."""
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        try:
            browser = p.chromium.launch()
        except sync_api.Error as error:
            pytest.skip(f"Chromium 없음: {error}")
        page = browser.new_page()
        page.goto(site + "/05/")
        items = page.locator("#qna-list > li")
        sync_api.expect(items).to_have_count(12)
        assert page.locator("#total").inner_text() == "총 12건"
        first = items.nth(0)
        assert "답변 2개" in first.locator(".meta").inner_text()
        first.get_by_role("button").click()
        sync_api.expect(first.locator(".answers li")).to_have_count(2)
        assert "상담팀" in first.locator(".answers").inner_text()
        first.get_by_role("button").click()  # 다시 누르면 접힘
        sync_api.expect(first.locator(".answers")).to_have_count(0)
        empty = items.nth(4)  # q05: 답변 없음
        empty.get_by_role("button").click()
        sync_api.expect(empty.locator(".answers")).to_have_text(
            "아직 답변이 없습니다.")
        browser.close()
