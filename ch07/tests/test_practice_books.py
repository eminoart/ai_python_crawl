"""practice_books.py(실전 상자): 인터넷이 필요한 테스트는 RUN_NETWORK=1일 때만."""
import pandas as pd
import pytest
from bs4 import BeautifulSoup

from conftest import CH07, load

books = load(CH07 / "practice_books.py", "practice_books")


def test_card_and_total_on_saved_shape():
    # books.toscrape.com 목록 카드와 건수 문구 모양(2026-12-05 확인)
    html = """<form class="form-horizontal">
    <strong>1000</strong> results - showing <strong>1</strong> to
    <strong>20</strong>.</form>
    <article class="product_pod"><h3><a
    href="catalogue/a-light-in-the-attic_1000/index.html"
    title="A Light in the Attic">A Light in the ...</a></h3>
    <p class="price_color">£51.77</p></article>"""
    soup = BeautifulSoup(html, "lxml")
    assert books.read_total(soup) == 1000
    card = soup.select_one(books.CARD)
    assert books.read_card(card) == {
        "상품번호": "a-light-in-the-attic_1000",
        "상품명": "A Light in the Attic", "판매가": 51.77}
    with pytest.raises(ValueError):
        books.parse_pound("Â£51.77")  # 인코딩이 깨진 글자는 멈춤


@pytest.mark.network
def test_first_three_pages_and_total(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(books, "MAX_PAGES", 3)  # 사이트에 예의: 3쪽만
    monkeypatch.setattr(books, "RAW_DIR", tmp_path / "raw_books")
    monkeypatch.setattr(books, "PROGRESS_FILE", tmp_path / "p.json")
    monkeypatch.setattr(books, "CSV_PATH", tmp_path / "books.csv")
    books.main()
    lines = capsys.readouterr().out.splitlines()
    assert lines[:3] == [f"목록 {n}쪽: 상품 20개" for n in (1, 2, 3)]
    assert lines[3:6] == [
        "멈춘 이유: MAX_PAGES(3)에 닿음 / 3쪽",
        "모은 행 60개, 중복 0개, 중복을 빼면 60개 (페이지 총 1000개)",
        "총 개수와 같은가: False",
    ]
    df = pd.read_csv(tmp_path / "books.csv", encoding="utf-8-sig")
    assert df["상품번호"].iloc[0] == "a-light-in-the-attic_1000"
