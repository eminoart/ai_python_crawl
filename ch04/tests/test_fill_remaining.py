"""fill_remaining.py와 첫 시도(_steps/02-first-fill): 잔여세대 채우기."""
import difflib

import pandas as pd
import pytest
import requests

import fill_remaining
from conftest import (CH04, DATA_DIR, FIRST_FILL, load, output_lines,
                      run_main)

REMAINING = {"a01": 37, "a09": 0, "a21": 0}


@pytest.fixture
def first_try():
    return load(FIRST_FILL, "first_fill")


def point_to(monkeypatch, module, site, csv_path,
             json_path="/03/remaining.json"):
    monkeypatch.setattr(module, "JSON_URL", site + json_path)
    monkeypatch.setattr(module, "LISTINGS_PATH", DATA_DIR / "listings.csv")
    monkeypatch.setattr(module, "CSV_PATH", csv_path)


@pytest.mark.parametrize("code, expected", [
    ("a01", 37), ("a09", 0), ("a21", 0), ("a99", None),
])
def test_remaining_of_keeps_zero(code, expected):
    assert fill_remaining.remaining_of(REMAINING, code) == expected


@pytest.mark.parametrize("value", ["37", "37세대", -1, 3.5, [], {}])
def test_remaining_of_stops_outside_rules(value):
    with pytest.raises(ValueError, match="잔여세대 규칙 밖"):
        fill_remaining.remaining_of({"a01": value}, "a01")


def test_first_try_turns_zero_into_blank(first_try):
    assert first_try.remaining_of(REMAINING, "a01") == 37
    assert first_try.remaining_of(REMAINING, "a09") is None
    assert first_try.remaining_of(REMAINING, "a99") is None


def test_first_try_differs_in_one_line_only():
    final = (CH04 / "fill_remaining.py").read_text(encoding="utf-8")
    first = FIRST_FILL.read_text(encoding="utf-8")
    changed = [line for line in difflib.ndiff(final.splitlines(),
                                              first.splitlines())
               if line[:2] in ("- ", "+ ")]
    assert changed == [
        "-     if value is None:  # 없는 것만 빈칸. 0은 값이다(완판)",
        "+     if not value:  # 값이 없으면 빈칸",
    ]


def test_fixture_is_chapter3_result():
    df = pd.read_csv(DATA_DIR / "listings.csv", encoding="utf-8-sig")
    assert list(df.columns) == ["단지코드", "단지명", "지역", "분양가_원",
                                "세대수", "입주", "잔여세대"]
    assert len(df) == 24
    assert df["잔여세대"].isna().sum() == 24


def test_final_fills_all_24(site, tmp_path, monkeypatch):
    csv_path = tmp_path / "filled.csv"
    point_to(monkeypatch, fill_remaining, site, csv_path)
    lines = run_main(fill_remaining)
    assert lines == output_lines("fill_remaining.txt")
    df = pd.read_csv(csv_path, encoding="utf-8-sig")
    assert df["잔여세대"].isna().sum() == 0
    by_code = dict(zip(df["단지코드"], df["잔여세대"]))
    assert by_code["a01"] == 37
    assert by_code["a09"] == 0 and by_code["a21"] == 0
    text = csv_path.read_text(encoding="utf-8-sig")
    assert text.splitlines()[1] == (
        "a01,가람 늘봄채 1단지,가람시 여울동,450000000,1204,2027-03,37")
    assert ",,418,2028-02,3" in text  # 분양가 빈칸은 그대로, 소수점 없음


def test_first_try_leaves_two_blanks(site, tmp_path, monkeypatch,
                                     first_try):
    csv_path = tmp_path / "first.csv"
    point_to(monkeypatch, first_try, site, csv_path)
    lines = run_main(first_try)
    assert lines == output_lines("step02-first-fill.txt")
    assert "잔여세대     2" in lines
    assert lines[-1] == "잔여세대가 빈칸인 단지: ['a09', 'a21']"
    df = pd.read_csv(csv_path, encoding="utf-8-sig")
    assert df["잔여세대"].isna().sum() == 2


def test_page_address_instead_of_json(site, tmp_path, monkeypatch):
    # 화면 주소를 넣으면 HTML이 와서 json()에서 멈춘다(README 오류 2)
    point_to(monkeypatch, fill_remaining, site, tmp_path / "x.csv",
             json_path="/03/apt/a01.html")
    with pytest.raises(requests.exceptions.JSONDecodeError):
        fill_remaining.main()


def test_wrong_json_address_stops(site, tmp_path, monkeypatch):
    point_to(monkeypatch, fill_remaining, site, tmp_path / "x.csv",
             json_path="/03/apt/remaining.json")
    with pytest.raises(requests.exceptions.HTTPError):
        fill_remaining.main()
