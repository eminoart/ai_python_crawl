"""collect_products.py: 번호 창 함정, '다음'으로 끝까지, 멈출 조건, 이어 받기."""
import inspect
import io
import json
from contextlib import redirect_stdout
from pathlib import Path

import pandas as pd
import pytest
from bs4 import BeautifulSoup

import collect_products
from conftest import (CH07, SITE_DIR, STEP01, STEP_RANGE, load,
                      point_products, serve)

LIST_HTML = """<!DOCTYPE html><html><head><meta charset="UTF-8"></head>
<body><p class="total">총 {total}개 상품 · 등록순</p>
<ul class="product-list">{cards}</ul>{next}</body></html>"""
CARD_HTML = """<li class="product" data-product-id="{pid}">
<a class="name" href="#">상품 {pid}</a>
<p class="price"><strong class="now">10,000원</strong></p>
<p class="rating"><span class="review-count">리뷰 0</span></p></li>"""


def run_final(monkeypatch, base, folder):
    folder.mkdir(exist_ok=True)
    point_products(monkeypatch, collect_products, base, folder)
    collect_products.main()


def lines_of(capsys):
    return capsys.readouterr().out.splitlines()


# --- 1단계: 1쪽 번호 링크만 따라가는 첫 코드 ---

def test_step01_ends_quietly_at_60(site, tmp_path, monkeypatch, capsys):
    base, _ = site
    step = load(STEP01, "step01_collect_products")
    point_products(monkeypatch, step, base, tmp_path)
    step.main()  # 오류 없이 끝난다
    lines = lines_of(capsys)
    assert lines == [f"목록 {n}쪽: 상품 12개" for n in range(1, 6)] + [
        "저장: products.csv (60개)"]
    df = pd.read_csv(tmp_path / "products.csv", encoding="utf-8-sig")
    assert len(df) == 60
    assert df["상품번호"].iloc[-1] == "p060"


def test_step01_shares_card_reading_with_final():
    step = load(STEP01, "step01_shared")
    for name in ["text_of", "parse_won", "read_card"]:
        assert (inspect.getsource(getattr(step, name))
                == inspect.getsource(getattr(collect_products, name)))


# --- 완성본: '다음' 링크로 끝까지 ---

@pytest.fixture(scope="module")
def finished(site, tmp_path_factory):
    folder = tmp_path_factory.mktemp("final")
    base, log = site
    start = len(log)
    with pytest.MonkeyPatch.context() as monkeypatch:
        point_products(monkeypatch, collect_products, base, folder)
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            collect_products.main()
    return folder, buffer.getvalue().splitlines(), log[start:]


def test_final_collects_115_without_duplicates(finished):
    folder, lines, _ = finished
    assert lines[:10] == [f"목록 {n}쪽: 상품 12개" for n in range(1, 10)] + [
        "목록 10쪽: 상품 7개"]
    assert lines[10:14] == [
        "멈춘 이유: 다음 링크 없음 / 10쪽",
        "모은 행 115개, 중복 0개, 중복을 빼면 115개 (페이지 총 115개)",
        "총 개수와 같은가: True",
        "판매가: 최솟값 17,900원, 최댓값 69,000원",
    ]
    assert lines[14].startswith("걸린 시간: 약 ")
    assert lines[15] == "저장: products.csv"
    df = pd.read_csv(folder / "products.csv", encoding="utf-8-sig")
    assert len(df) == df["상품번호"].nunique() == 115


def test_final_requests_each_list_page_once(finished):
    _, _, log = finished
    lists = [path for path in log if "/shop/list/" in path]
    assert lists == [f"/shop/list/{n}.html" for n in range(1, 11)]
    assert "/robots.txt" in log


def test_price_columns_are_sane(finished):
    folder, _, _ = finished
    df = pd.read_csv(folder / "products.csv", encoding="utf-8-sig")
    assert list(df.columns) == ["상품번호", "상품명", "판매가", "정가",
                                "할인", "품절", "평점", "리뷰수"]
    # 상식 범위: 겨울 상의 한 벌 1만~20만 원(통째로 읽으면 수천억)
    assert 10_000 <= df["판매가"].min() <= df["판매가"].max() <= 200_000
    assert (df["정가"] >= df["판매가"]).all()
    assert df["할인"].sum() == 35
    assert (df["할인"] == (df["정가"] > df["판매가"])).all()
    assert df["품절"].sum() == 6
    assert df["평점"].isna().sum() == (df["리뷰수"] == 0).sum() == 16
    assert df["리뷰수"].sum() == 896
    first = df.iloc[0].to_dict()
    assert first == {"상품번호": "p001", "상품명": "투톤 터틀넥 니트",
                     "판매가": 39000, "정가": 45900, "할인": True,
                     "품절": False, "평점": 4.3, "리뷰수": 48}


def test_finished_run_leaves_raw_and_no_progress(finished):
    folder, _, _ = finished
    names = sorted(p.name for p in (folder / "raw").iterdir())
    assert names == [f"list-{n:02d}.html" for n in range(1, 11)]
    original = SITE_DIR / "shop" / "list" / "1.html"
    assert (folder / "raw" / "list-01.html").read_bytes() == (
        original.read_bytes())
    assert not (folder / "progress.json").exists()


def test_whole_price_text_fails_loudly():
    # .price를 통째로 읽으면 '45,900원39,000원15%' → 규칙 밖으로 멈춤
    html = (SITE_DIR / "shop" / "list" / "1.html").read_bytes()
    card = BeautifulSoup(html, "lxml").select_one("li.product")
    whole = collect_products.text_of(card, ".price")
    assert whole == "45,900원39,000원15%"
    with pytest.raises(ValueError, match="가격 규칙 밖"):
        collect_products.parse_won(whole)


# --- 멈출 조건 ---

def test_max_pages_stops_and_counts_disagree(site, tmp_path, monkeypatch,
                                             capsys):
    base, _ = site
    monkeypatch.setattr(collect_products, "MAX_PAGES", 3)
    run_final(monkeypatch, base, tmp_path)
    lines = lines_of(capsys)
    assert lines[3:6] == [
        "멈춘 이유: MAX_PAGES(3)에 닿음 / 3쪽",
        "모은 행 36개, 중복 0개, 중복을 빼면 36개 (페이지 총 115개)",
        "총 개수와 같은가: False",
    ]


def write_list(path, ids, next_href=None, total=3):
    cards = "".join(CARD_HTML.format(pid=pid) for pid in ids)
    next_link = ""
    if next_href:
        next_link = f'<a class="next" href="{next_href}">다음</a>'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(LIST_HTML.format(total=total, cards=cards,
                                     next=next_link), encoding="utf-8")


def test_empty_page_stops(tmp_path, monkeypatch, capsys):
    site = tmp_path / "site"
    write_list(site / "shop/list/1.html", ["a1", "a2"], "2.html")
    write_list(site / "shop/list/2.html", [], "3.html")  # 빈 쪽
    write_list(site / "shop/list/3.html", ["a3"])
    with serve(site) as (base, log):
        run_final(monkeypatch, base, tmp_path / "out")
    lines = lines_of(capsys)
    assert lines[:4] == [
        "목록 1쪽: 상품 2개",
        "멈춘 이유: 빈 쪽 / 1쪽",
        "모은 행 2개, 중복 0개, 중복을 빼면 2개 (페이지 총 3개)",
        "총 개수와 같은가: False",
    ]
    assert "/shop/list/3.html" not in log


def test_shifted_page_shows_duplicate(tmp_path, monkeypatch, capsys):
    # 신상품이 끼어 2쪽 첫 칸에 1쪽 마지막 상품이 다시 나온 경우
    site = tmp_path / "site"
    write_list(site / "shop/list/1.html", ["n1", "a1", "a2"], "2.html",
               total=5)
    write_list(site / "shop/list/2.html", ["a2", "a3", "a4"], total=5)
    with serve(site) as (base, _):
        run_final(monkeypatch, base, tmp_path / "out")
    lines = lines_of(capsys)
    assert lines[3:5] == [
        "모은 행 6개, 중복 1개, 중복을 빼면 5개 (페이지 총 5개)",
        "총 개수와 같은가: True",
    ]
    df = pd.read_csv(tmp_path / "out" / "products.csv",
                     encoding="utf-8-sig")
    assert list(df["상품번호"]) == ["n1", "a1", "a2", "a3", "a4"]


def test_robots_blocked_page_is_not_requested(tmp_path, monkeypatch,
                                              capsys):
    site = tmp_path / "site"
    write_list(site / "shop/list/1.html", ["a1"], "2.html")
    write_list(site / "shop/list/2.html", ["a2"])
    (site / "robots.txt").write_text(
        "User-agent: *\nDisallow: /shop/list/2.html\n")
    with serve(site) as (base, log):
        run_final(monkeypatch, base, tmp_path / "out")
    assert lines_of(capsys)[1] == "멈춘 이유: robots.txt가 막은 주소 / 1쪽"
    assert "/shop/list/2.html" not in log


def test_missing_list_page_raises(tmp_path, monkeypatch):
    site = tmp_path / "site"
    write_list(site / "shop/list/1.html", ["a1"], "2.html")  # 2쪽 없음
    with serve(site) as (base, _):
        with pytest.raises(Exception, match="404"):
            run_final(monkeypatch, base, tmp_path / "out")


# --- 이어 받기 ---

def interrupt_on_sleep(monkeypatch, nth):
    """nth번째 time.sleep에서 Ctrl+C를 누른 것처럼 한다."""
    calls = []

    def fake_sleep(seconds):
        calls.append(seconds)
        if len(calls) == nth:
            raise KeyboardInterrupt

    monkeypatch.setattr(collect_products.time, "sleep", fake_sleep)


def test_resume_after_ctrl_c(site, tmp_path, monkeypatch, capsys):
    base, log = site
    interrupt_on_sleep(monkeypatch, 5)  # 4쪽을 받은 뒤 5쪽 앞에서
    with pytest.raises(SystemExit) as stopped:
        run_final(monkeypatch, base, tmp_path)
    assert str(stopped.value) == (
        "\n끊김: 4쪽까지 저장함. 다시 실행하면 이어 받습니다")
    assert lines_of(capsys) == [f"목록 {n}쪽: 상품 12개"
                                for n in range(1, 5)]
    progress = json.loads((tmp_path / "progress.json").read_text())
    assert progress == {"last_page": 4,
                        "next_url": base + "/shop/list/5.html"}
    assert not (tmp_path / "products.csv").exists()

    monkeypatch.undo()
    start = len(log)
    run_final(monkeypatch, base, tmp_path)
    lines = lines_of(capsys)
    assert lines[0] == "이어 받기: 4쪽까지 받은 기록이 있어 5쪽부터"
    assert lines[1] == "목록 5쪽: 상품 12개"
    assert lines[7] == "멈춘 이유: 다음 링크 없음 / 10쪽"
    assert lines[8] == (
        "모은 행 115개, 중복 0개, 중복을 빼면 115개 (페이지 총 115개)")
    lists = [p for p in log[start:] if "/shop/list/" in p]
    assert lists == [f"/shop/list/{n}.html" for n in range(5, 11)]
    assert not (tmp_path / "progress.json").exists()


def test_progress_survives_interrupted_save(tmp_path, monkeypatch):
    """바꿔 끼우기 전에 끊겨도 앞 기록이 온전히 남는다."""
    point_products(monkeypatch, collect_products, "http://x", tmp_path)
    collect_products.save_progress(4, "http://x/shop/list/5.html")
    assert not (tmp_path / "progress.tmp").exists()

    def interrupted(self, target):
        raise KeyboardInterrupt

    monkeypatch.setattr(Path, "replace", interrupted)
    with pytest.raises(KeyboardInterrupt):
        collect_products.save_progress(5, "http://x/shop/list/6.html")
    assert collect_products.load_progress() == (
        4, "http://x/shop/list/5.html")


def test_new_run_clears_old_raw(site, tmp_path, monkeypatch, capsys):
    base, _ = site
    raw = tmp_path / "raw"
    raw.mkdir()
    (raw / "list-11.html").write_text("지난 실행의 남은 파일")
    run_final(monkeypatch, base, tmp_path)
    assert not (raw / "list-11.html").exists()
    assert "중복을 빼면 115개" in capsys.readouterr().out


# --- 책 코드 규칙 ---

BOOK_FILES = [CH07 / "collect_products.py", CH07 / "collect_reviews.py",
              CH07 / "practice_books.py", STEP01, STEP_RANGE]
AI_FILES = [CH07 / "ai_reviews.py", CH07 / "check.py", CH07 / "chart.py"]


def test_book_code_lines_within_72_chars():
    for path in BOOK_FILES + AI_FILES:
        lines = path.read_text(encoding="utf-8").splitlines()
        for number, line in enumerate(lines, start=1):
            assert len(line) <= 72, f"{path.name}:{number}"


def test_constants_match_earlier_chapters():
    for path in BOOK_FILES:
        module = load(path, "const_" + path.stem)
        assert module.USER_AGENT == (
            "my-crawler/1.0 (+https://example.com/contact)")
        assert module.TIMEOUT == 10
        assert module.PAUSE == 1
    assert collect_products.START_URL == (
        "https://crawlingstudy-dd3c9.web.app/shop/list/1.html")
    assert collect_products.MAX_PAGES == 30


def test_practice_books_changes_only_site_parts():
    books = load(CH07 / "practice_books.py", "books_template")
    same = ["read_robots", "load_progress", "save_progress", "crawl",
            "text_of", "read_raw", "main"]
    for name in same:
        assert (inspect.getsource(getattr(books, name))
                == inspect.getsource(getattr(collect_products, name)))


def test_nothing_collected_does_not_overwrite_csv(tmp_path, monkeypatch):
    site = tmp_path / "site"
    write_list(site / "shop/list/1.html", [], "2.html")  # 첫 쪽부터 빈 쪽
    out = tmp_path / "out"
    out.mkdir()
    (out / "products.csv").write_text("지난 결과", encoding="utf-8")
    with serve(site) as (base, _):
        with pytest.raises(SystemExit, match="빈 쪽 / 받은 상품 없음"):
            run_final(monkeypatch, base, out)
    assert (out / "products.csv").read_text(encoding="utf-8") == "지난 결과"
