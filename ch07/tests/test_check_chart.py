"""check.py·chart.py: 키 없는 독자용 결과(llm/run3)로 검수 보고·차트 숫자."""
import json
import shutil
from typing import get_args

import pandas as pd
import pytest

import ai_reviews
import chart
import check
from conftest import CH07, OUTPUT_DIR, STEP_RANGE, load

KEYLESS = OUTPUT_DIR / "llm" / "run3" / "reviews.csv"  # 원고 출력의 입력
BASE_COPY = CH07 / "data" / "products.csv"
INFO = {"멈춘이유": "다음 링크 없음", "쪽": 10,
        "총개수": "총 115개 상품 · 등록순"}


def output_lines(name):
    text = (OUTPUT_DIR / name).read_text(encoding="utf-8")
    return text.splitlines()[1:]


def css_from_base():
    """data/products.csv를 css.csv 모양(화면 글자)으로 되돌린다."""
    base = pd.read_csv(BASE_COPY, encoding="utf-8-sig")
    return pd.DataFrame({
        "상품번호": base["상품번호"],
        "상품명": base["상품명"],
        "판매가": base["판매가"].map(lambda won: f"{won:,}원"),
        "평점": base["평점"].map(lambda score: f"★ {score}",
                                na_action="ignore"),  # 리뷰 0개는 빈칸
        "리뷰수": base["리뷰수"].map(lambda count: f"리뷰 {count}"),
    })


@pytest.fixture
def lab(tmp_path, monkeypatch):
    """ch07 폴더 흉내: products.csv·css.csv·css_info.json·reviews.csv"""
    folder = tmp_path / "ch07"
    folder.mkdir()
    shutil.copy(BASE_COPY, folder / "products.csv")
    css_from_base().to_csv(folder / "css.csv", index=False,
                           encoding="utf-8-sig")
    (folder / "css_info.json").write_text(
        json.dumps(INFO, ensure_ascii=False), encoding="utf-8")
    shutil.copy(KEYLESS, folder / "reviews.csv")
    monkeypatch.setattr(check, "BASE_PATHS", [folder / "products.csv",
                                              BASE_COPY])
    monkeypatch.setattr(check, "CSS_PATH", folder / "css.csv")
    monkeypatch.setattr(check, "CSS_INFO", folder / "css_info.json")
    monkeypatch.setattr(check, "REVIEWS_PATH", folder / "reviews.csv")
    monkeypatch.setattr(chart, "CHART_PATH", folder / "chart.png")
    return folder


def test_css_copy_matches_css_head():
    """테스트용 css.csv가 실제 CSS 결과와 같은 모양인지"""
    text = css_from_base().head(3).to_csv(index=False)
    assert text.splitlines() == [line.lstrip("﻿") for line
                                 in output_lines("css-head.txt")]


def test_check_report_keyless(lab, capsys):
    check.main()
    assert capsys.readouterr().out.splitlines() == output_lines(
        "check.txt")


def test_check_without_reviews(lab, capsys):
    (lab / "reviews.csv").unlink()
    check.main()
    assert capsys.readouterr().out.splitlines() == output_lines(
        "check-nollm.txt")


def test_check_uses_data_copy(lab, capsys):
    (lab / "products.csv").unlink()
    check.main()
    lines = capsys.readouterr().out.splitlines()
    assert lines == output_lines("check-data-copy.txt")
    assert lines[0] == "기준값: data/products.csv 115행 / css.csv 115행"


def test_compare_finds_changed_price():
    base = pd.read_csv(BASE_COPY, encoding="utf-8-sig")
    css = css_from_base()
    css.loc[0, "판매가"] = "1,000원"
    css.loc[1, "상품명"] = None
    counts, problems = check.compare(css, base)
    assert counts == {"일치": 458, "불일치": 1, "빈칸": 1}
    assert problems[0] == "p001 판매가 불일치: 기준 39000 / AI 1000"
    good = check.passed_products(css, base)
    assert len(good) == 113 and good["판매가"].dtype == "int64"


def review_frame(rows):
    columns = ["리뷰id", "별점", "감정", "단점", "오류"]
    return pd.DataFrame(rows, columns=columns)


def test_mismatches_and_passed_reviews():
    llm = review_frame([
        ["r1", 5, "부정", "색상", None],   # 4점 이상인데 부정
        ["r2", 2, "긍정", None, None],     # 3점 이하인데 긍정
        ["r3", 3, "섞임", "사이즈", None],
        ["r4", 4, "석림", "사이즈", None],  # 스키마에 없는 값
        ["r5", 1, None, None, "503"],      # 오류 행
        ["r6", 4, "긍정", None, None],
    ])
    assert list(check.mismatches(llm)["리뷰id"]) == ["r1", "r2"]
    assert list(check.passed_reviews(llm)["리뷰id"]) == ["r3", "r6"]


def test_odd_complaints_counted_and_left_out_of_chart():
    llm = review_frame([
        ["r1", 2, "부정", "사이즈, 핏", None],   # 목록 밖 값 '핏'
        ["r2", 2, "부정", '"사이즈"', None],     # 목록이 아니었던 칸
        ["r3", 2, "부정", "사이즈, 색상", None],
        ["r4", 2, "부정", None, None],           # 불만 없음
    ])
    odd = check.odd_complaints(llm)
    assert sorted(set(odd)) == ['"사이즈"', "핏"]
    assert odd.index.nunique() == 2
    reviews = check.passed_reviews(llm)
    assert list(reviews["리뷰id"]) == ["r3", "r4"]
    assert dict(chart.top_complaints(reviews)) == {"사이즈": 1, "색상": 1}


def test_complaints_same_as_schema():
    assert check.COMPLAINTS == list(get_args(ai_reviews.COMPLAINTS))


def test_chart_numbers_keyless(lab, capsys):
    chart.main()
    assert capsys.readouterr().out.splitlines() == output_lines(
        "chart.txt")
    assert (lab / "chart.png").stat().st_size > 10_000


def test_price_bands_left_closed():
    prices = pd.DataFrame({"판매가": [19_900, 20_000, 30_000, 39_900]})
    bands = chart.price_bands(prices)
    assert dict(bands) == {"1만": 1, "2만": 1, "3만": 2, "4만": 0,
                           "5만": 0, "6만": 0}


def test_price_bands_right_closed_would_move_30000():
    """right=True(기본값)라면 30,000원 상품이 2만 원대로 간다."""
    base = pd.read_csv(BASE_COPY, encoding="utf-8-sig")
    assert (base["판매가"] == 30_000).sum() == 1
    wrong = pd.cut(base["판매가"], bins=chart.BINS, labels=chart.LABELS)
    right = chart.price_bands(base)
    assert right["2만"] == 15 and right["3만"] == 38
    assert wrong.value_counts()["2만"] == 16
    assert wrong.value_counts()["3만"] == 37


def test_top_complaints_splits_and_ties_keep_first_seen():
    reviews = pd.DataFrame({"단점": ["색상, 사이즈", "사이즈", None,
                                   "배송·포장", "색상"]})
    top = chart.top_complaints(reviews, n=2)
    assert dict(top) == {"색상": 2, "사이즈": 2}
    assert list(top.index) == ["색상", "사이즈"]  # 동률은 먼저 나온 순


def test_range_trap_step_collects_108(site, tmp_path, monkeypatch,
                                      capsys):
    base, _ = site
    step = load(STEP_RANGE, "box_range")
    monkeypatch.setattr(step, "LIST_URL", base + "/shop/list/{}.html")
    monkeypatch.setattr(step, "PAUSE", 0)
    monkeypatch.setattr(step, "CSV_PATH", tmp_path / "products.csv")
    step.main()
    lines = capsys.readouterr().out.splitlines()
    assert lines == output_lines("box-range.txt")
    saved = pd.read_csv(tmp_path / "products.csv", encoding="utf-8-sig")
    assert len(saved) == 108


def test_chart_without_reviews_stops(lab, capsys):
    (lab / "reviews.csv").unlink()
    with pytest.raises(SystemExit) as stopped:
        chart.main()
    assert str(stopped.value) == output_lines("error-no-reviews.txt")[-1]
    assert not (lab / "chart.png").exists()
