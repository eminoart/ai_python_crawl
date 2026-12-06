"""clean_save.py와 첫 시도(_steps/04-first-clean): 정제·저장·집계."""
import ast
import importlib.util
import shutil

import pandas as pd
import pytest

import clean_save
from conftest import CH03

FIRST_TRY = CH03 / "_steps" / "04-first-clean" / "clean_save.py"
FINAL = CH03 / "clean_save.py"


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("text, expected", [
    ("4억 5,000만 원", 450_000_000),
    ("5억 원", 500_000_000),
    ("3억 9,800만원", 398_000_000),
    ("6억1,200만 원", 612_000_000),
    ("7,500만 원", 75_000_000),
    ("분양가 문의", None),
    ("문의", None),
    ("", None),
])
def test_parse_price(text, expected):
    assert clean_save.parse_price(text) == expected


@pytest.mark.parametrize("text, expected", [
    ("1,204세대", 1204), ("856 세대", 856), ("1,190 세대", 1190),
])
def test_parse_households(text, expected):
    assert clean_save.parse_households(text) == expected


@pytest.mark.parametrize("text, expected", [
    ("2027년 3월", "2027-03"),
    ("2027.09", "2027-09"),
    ("2027. 12.", "2027-12"),
    ("2028년 상반기", "2028-H1"),
    ("2027년 하반기", "2027-H2"),
])
def test_parse_move_in(text, expected):
    assert clean_save.parse_move_in(text) == expected


@pytest.mark.parametrize("text", [
    "4.5억 원", "4억 5천만 원", "1억2천만원", "4억~5억 원",
    "4억 원 5억 원", "억 원", "가격 미정", "450000000",
])
def test_parse_price_stops_outside_rules(text):
    with pytest.raises(ValueError, match="분양가 규칙 밖"):
        clean_save.parse_price(text)


@pytest.mark.parametrize("text", [
    "세대", "", "1,204세대(일반분양 800)", "약 1,200세대",
])
def test_parse_households_stops_outside_rules(text):
    with pytest.raises(ValueError, match="세대수 규칙 밖"):
        clean_save.parse_households(text)


@pytest.mark.parametrize("text", [
    "2027년 1분기", "27년 3월", "2027년 3~4월", "2027년 초", "미정",
    "", "2027", "2027년", "2027-03",
])
def test_parse_move_in_stops_outside_rules(text):
    with pytest.raises(ValueError, match="입주 시기 규칙 밖"):
        clean_save.parse_move_in(text)


@pytest.mark.parametrize("text", ["2027년 13월", "2027.00", "2027. 0."])
def test_parse_move_in_checks_month(text):
    with pytest.raises(ValueError, match="입주 월 규칙 밖"):
        clean_save.parse_move_in(text)


def test_every_practice_value_is_inside_rules():
    # /03/ 상세 24쪽의 원문이 모두 규칙 안(멈추지 않음)
    detail_dir = CH03.parent / "practice-site" / "03" / "apt"
    for path in sorted(detail_dir.glob("a*.html")):
        clean_save.read_listing(path)


def run(module, raw_dir, tmp_path, monkeypatch, capsys):
    csv_path = tmp_path / "listings.csv"
    monkeypatch.setattr(module, "RAW_DIR", raw_dir)
    monkeypatch.setattr(module, "CSV_PATH", csv_path)
    module.main()
    return csv_path, capsys.readouterr().out.splitlines()


def test_final_csv_and_report(collected, tmp_path, monkeypatch, capsys):
    raw_dir, _ = collected
    csv_path, lines = run(clean_save, raw_dir, tmp_path, monkeypatch,
                          capsys)
    assert csv_path.read_bytes()[:3] == b"\xef\xbb\xbf"  # utf-8-sig
    df = pd.read_csv(csv_path, encoding="utf-8-sig")
    assert list(df.columns) == ["단지코드", "단지명", "지역", "분양가_원",
                                "세대수", "입주", "잔여세대"]
    assert len(df) == 24 and df["단지코드"].is_unique
    assert df["잔여세대"].isna().all()  # 4장으로 넘기는 빈 열
    assert df["분양가_원"].isna().sum() == 2
    assert df["입주"].str.fullmatch(r"\d{4}-(\d\d|H[12])").all()
    assert lines[1].split() == ["가람", "늘봄채", "1단지", "450000000",
                                "1204", "2027-03"]
    assert "행 수: 24 (링크 25 - 중복 1)" in lines
    blanks = lines[lines.index("빈칸 수:") + 1:lines.index("중복 수: 1")]
    counts = {line.split()[0]: int(line.split()[1]) for line in blanks}
    assert counts == {"단지코드": 0, "단지명": 0, "지역": 0, "분양가_원": 2,
                      "세대수": 0, "입주": 0, "잔여세대": 24}
    assert lines[-1] == ("분양가: 최솟값 315,000,000원, "
                         "최댓값 735,000,000원")


def test_first_try_silently_wrong(collected, tmp_path, monkeypatch,
                                  capsys):
    raw_dir, _ = collected
    first_try = load(FIRST_TRY, "clean_save_first_try")
    assert first_try.to_number("4억 5,000만 원") == 45000
    assert first_try.to_number("분양가 문의") == 0
    csv_path, lines = run(first_try, raw_dir, tmp_path, monkeypatch,
                          capsys)
    df = pd.read_csv(csv_path, encoding="utf-8-sig")
    assert len(df) == 24
    assert df["분양가_원"].isna().sum() == 0  # '문의'가 0으로 들어감
    assert (df["분양가_원"] == 0).sum() == 2
    assert any(line.split() == ["분양가_원", "0"] for line in lines)
    assert lines[-1] == "분양가: 최솟값 0원, 최댓값 73,500원"


def test_empty_string_trap():
    # isna()는 빈 문자열을 세지 않는다 → clean_save가 None으로 바꿈
    df = pd.DataFrame({"잔여세대": ["", ""]})
    assert df.isna().sum()["잔여세대"] == 0
    assert df.replace("", None).isna().sum()["잔여세대"] == 2


def test_missing_raw_file_shows_in_row_count(collected, tmp_path,
                                             monkeypatch, capsys):
    raw_dir = tmp_path / "raw"
    shutil.copytree(collected[0], raw_dir)
    (raw_dir / "a05.html").unlink()  # 못 받은 상세 하나
    _, lines = run(clean_save, raw_dir, tmp_path, monkeypatch, capsys)
    assert "행 수: 23 (링크 25 - 중복 1)" in lines


def parts(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    result = []
    for node in tree.body:
        source = ast.unparse(node)
        name = node.name if isinstance(node, ast.FunctionDef) else source
        result.append((name, source))
    return result


def test_first_try_differs_only_in_cleaning_block():
    # 첫 시도 20~38행(to_number, read_listing)을
    # 완성본 20~77행(shape_of, parse_*, read_listing)으로 통째로 바꾸면 완성본
    first = [p for p in parts(FIRST_TRY)
             if p[0] not in {"to_number", "read_listing"}]
    final = [p for p in parts(FINAL)
             if p[0] not in {"shape_of", "parse_price",
                             "parse_households", "parse_move_in",
                             "read_listing"}]
    assert first == final
    first_lines = FIRST_TRY.read_text(encoding="utf-8").splitlines()
    final_lines = FINAL.read_text(encoding="utf-8").splitlines()
    assert first_lines[:19] == final_lines[:19]
    assert first_lines[19].startswith("def to_number")
    assert final_lines[19].startswith("def shape_of")
    assert first_lines[37] == final_lines[76] == "    }"  # read_listing 끝
    assert first_lines[38:] == final_lines[77:]
    assert len(first_lines) == 66 and len(final_lines) == 105
