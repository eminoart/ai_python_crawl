"""check.py(네 숫자 + 금액 원문 대조)와 chart.py(분석 한 장면)."""
import shutil

import pandas as pd
import pytest

import chart
import check
from conftest import CH08

RUN1 = CH08 / "_output" / "llm" / "run1"


@pytest.fixture
def folder(quotes, sleeps, tmp_path, monkeypatch):
    """collect_quotes.py 결과 + _output/llm/run1의 AI 결과를 둔 폴더."""
    quotes.main()  # quotes.csv와 raw/2026-12-04/(가짜 시계라 안 기다림)
    for name in ["quotes_css.csv", "css_log.json", "disclosures.csv"]:
        shutil.copy(RUN1 / name, tmp_path / name)
    for module in (check, chart):
        for name in ["BASE_PATH", "CSS_PATH"]:
            path = getattr(module, name)
            monkeypatch.setattr(module, name, tmp_path / path.name)
    monkeypatch.setattr(check, "RAW_DIR", tmp_path / "raw")
    monkeypatch.setattr(check, "LOG_PATH", tmp_path / "css_log.json")
    monkeypatch.setattr(check, "LLM_PATH", tmp_path / "disclosures.csv")
    monkeypatch.setattr(chart, "CHART_PATH", tmp_path / "chart.png")
    return tmp_path


def lines_of(capsys):
    return capsys.readouterr().out.splitlines()


def test_check_output_is_saved_output(folder, capsys):
    lines_of(capsys)
    check.main()
    saved = (CH08 / "_output" / "check.txt").read_text("utf-8")
    assert lines_of(capsys) == saved.splitlines()[1:]


def test_check_four_numbers_and_log_first(folder, capsys):
    lines_of(capsys)
    check.main()
    lines = lines_of(capsys)
    assert lines[0] == "요청 로그(ai_disclosures.py): 200 5번"
    assert lines[1] == "기준값: quotes.csv 10행 / quotes_css.csv 150행"
    assert lines[2] == "일치 40 · 불일치 0 · 빈칸 0 · LLM 오류 0건"
    assert lines[-1] == ("같음 7 · 다름 0 · 원문에 없는 표기 1 · "
                         "금액 없음 3")


def test_check_catches_unit_slip(folder, capsys):
    path = folder / "disclosures.csv"
    df = pd.read_csv(path, encoding="utf-8-sig", dtype={"금액_원": "Int64"})
    wrong = df["공시번호"] == "d022"
    df.loc[wrong, "금액_원"] = 184_200  # '백만 원'을 빠뜨린 값
    df.loc[df["공시번호"] == "d001", "공시일"] = "2026-12-01"  # 결의일
    df.to_csv(path, index=False, encoding="utf-8-sig")
    lines_of(capsys)
    check.main()
    lines = lines_of(capsys)
    assert ("  d001 공시일 다름: 원문 2026-12-02 / AI 2026-12-01"
            in lines)
    assert ("  d022 '184,200'(백만 원) → 184,200,000,000"
            " / AI 184,200 다름") in lines
    assert lines[-1].startswith("같음 6 · 다름 1 · ")


def test_check_catches_amount_without_original(folder, capsys):
    path = folder / "disclosures.csv"
    df = pd.read_csv(path, encoding="utf-8-sig", dtype={"금액_원": "Int64"})
    df.loc[df["공시번호"] == "d022", "금액_원문"] = ""  # 근거만 지움
    df.loc[df["공시번호"] == "d038", "금액_원"] = 5_000_000_000
    df.to_csv(path, index=False, encoding="utf-8-sig")
    lines_of(capsys)
    check.main()
    lines = lines_of(capsys)
    assert "  d022 원문 표기 없음 / AI 184,200,000,000 다름" in lines
    assert "  d038 원문 표기 없음 / AI 5,000,000,000 다름" in lines
    assert lines[-1] == ("같음 6 · 다름 2 · 원문에 없는 표기 1 · "
                         "금액 없음 2")


def test_check_csv_mismatch_is_listed(folder, capsys):
    path = folder / "quotes_css.csv"
    css = pd.read_csv(path, encoding="utf-8-sig", dtype=str)
    css.loc[css["종목코드"] == "VS033", "거래량"] = ""
    css.loc[css["종목코드"] == "VS130", "등락률"] = "+29.98%"
    css.to_csv(path, index=False, encoding="utf-8-sig")
    lines_of(capsys)
    check.main()
    lines = lines_of(capsys)
    assert lines[2] == "일치 38 · 불일치 1 · 빈칸 1 · LLM 오류 0건"
    assert "  VS130 등락률 불일치: 기준 -29.98 / AI 29.98" in lines
    assert "  VS033 거래량 빈칸: 기준 6316585 / AI None" in lines


@pytest.mark.parametrize("text, unit, won", [
    ("184,200", "백만 원", 184_200_000_000),
    ("2,500", "백만 원", 2_500_000_000),
    ("449,600,000,000", "원", 449_600_000_000),
    ("315억 원", "원", 31_500_000_000),
    ("1,842억 원", "원", 184_200_000_000),
    ("529억 4,000만 원", "원", 52_940_000_000),
    ("96,000백만 원", "원", 96_000_000_000),
    ("약 300억", "원", None),
])
def test_to_won(text, unit, won):
    assert check.to_won(text, unit) == won


def test_read_original_unit_and_date(folder):
    original = check.read_original("d022")
    assert original["단위"] == "백만 원"
    assert original["제출일"] == "2026-12-04"
    assert "184,200" in original["본문"]
    assert check.read_original("d024")["단위"] == "원"  # 문장 표기


def test_chart_uses_passed_rows_and_trade_date(folder, capsys):
    lines_of(capsys)
    chart.main()
    assert lines_of(capsys) == [
        "거래일: 2026-12-04(금) 장 마감 기준(가상 데이터)",
        "검수 통과 10/10행으로 그립니다.",
        "저장: chart.png",
    ]
    assert (folder / "chart.png").stat().st_size > 10_000


def test_latest_folder_is_newest_trade_day(folder):
    (folder / "raw" / "2026-12-03").mkdir()  # 전날 폴더가 남아 있어도
    assert check.latest_folder() == folder / "raw" / "2026-12-04"


def test_chart_drops_rows_that_failed_check(folder, capsys):
    path = folder / "quotes_css.csv"
    css = pd.read_csv(path, encoding="utf-8-sig", dtype=str)
    css.loc[css["종목코드"] == "VS018", "거래량"] = "2,770,158"
    css.to_csv(path, index=False, encoding="utf-8-sig")
    lines_of(capsys)
    chart.main()
    assert lines_of(capsys)[1] == "검수 통과 9/10행으로 그립니다."


def test_saved_runs_have_no_key():
    for log in (CH08 / "_output" / "llm").glob("*/gemini-log.jsonl"):
        text = log.read_text(encoding="utf-8")
        assert "key=" not in text and "dummy-key" not in text
