"""가상 데이터가 스스로 맞는지: 시세 계산, 공시 금액 표기 = 정답."""
import json
import re

import pytest

from mock_server.stock import DATA_DIR, StockSite
from mock_server.stock import make_data

UNIT = {"(단위: 원)": 1, "(단위: 백만 원)": 1_000_000}
KOREAN = re.compile(
    r"(?:([\d,]+)조 ?)?(?:([\d,]+)억 ?)?(?:([\d,]+)만 ?)?원")


@pytest.fixture(scope="module")
def site():
    return StockSite()


def test_regenerating_gives_same_files(tmp_path, monkeypatch):
    monkeypatch.setattr(make_data, "OUT_DIR", tmp_path)
    make_data.main()
    for name in ["stocks.json", "disclosures.json"]:
        made = (tmp_path / name).read_bytes()
        assert made == (DATA_DIR / name).read_bytes()


def test_quote_arithmetic(site):
    for s in site.stocks:
        assert s["change"] == s["close"] - s["prev_close"]
        rate = round(s["change"] / s["prev_close"] * 100, 2)
        assert s["change_rate"] == rate
        assert s["low"] <= min(s["open"], s["close"])
        assert s["high"] >= max(s["open"], s["close"])
        assert s["lower_limit"] <= s["low"]
        assert s["high"] <= s["upper_limit"]
        for key in ["prev_close", "open", "high", "low", "close"]:
            assert s[key] % make_data.tick_size(s[key]) == 0


def test_limit_and_flat_stocks(site):
    upper = [s["code"] for s in site.stocks
             if s["close"] == s["upper_limit"]]
    lower = [s["code"] for s in site.stocks
             if s["close"] == s["lower_limit"]]
    flat = [s["code"] for s in site.stocks if s["change"] == 0]
    assert upper == ["VS048", "VS114"]
    assert lower == ["VS076", "VS130"]
    assert flat == ["VS009", "VS046", "VS120"]


def test_names_and_volumes_are_unique(site):
    assert len(site.stocks) == 150
    assert len({s["name"] for s in site.stocks}) == 150
    assert len({s["volume"] for s in site.stocks}) == 150


def test_top10_by_volume(site):
    top = sorted(site.stocks, key=lambda s: s["volume"], reverse=True)
    assert [s["code"] for s in top[:10]] == [
        "VS130", "VS099", "VS033", "VS076", "VS048",
        "VS065", "VS035", "VS071", "VS114", "VS018"]
    with_news = {d["code"] for d in site.disclosures}
    assert sum(s["code"] in with_news for s in top[:10]) == 7


def korean_to_won(text):
    jo, eok, man = (int(g.replace(",", "")) if g else 0
                    for g in KOREAN.fullmatch(text).groups())
    return jo * 10**12 + eok * 10**8 + man * 10**4


def shown_amount(disclosure):
    """본문 블록에서 정답 이름표의 금액을 원 단위로 다시 읽는다."""
    label = disclosure["amount"]["label"]
    for block in disclosure["blocks"]:
        if block["type"] == "table":
            for row in block["rows"]:
                if row[0] == label:  # 정정 표는 마지막 칸이 정정 후
                    value = int(row[-1].replace(",", ""))
                    return value * UNIT[block["unit"]]
        elif label in block["text"]:
            after = block["text"].split(label, 1)[1]
            found = re.search(r"[\d,]+(?:조|억|만)[\d,조억만 ]*원", after)
            if found:  # '정정 사유: 계약금액 단순 오기'처럼 없을 수 있다
                return korean_to_won(found.group())
    raise AssertionError(disclosure["id"])


def test_disclosure_amounts_match_answer(site):
    with_amount = [d for d in site.disclosures if d["amount"]]
    assert len(with_amount) == 32
    for d in with_amount:
        assert shown_amount(d) == d["amount"]["won"], d["id"]


def test_amount_styles(site):
    styles = {}
    for d in site.disclosures:
        if d["amount"]:
            style = d["amount"]["style"]
            styles[style] = styles.get(style, 0) + 1
    assert styles == {"won": 12, "million": 10, "text": 10}


def test_titles_and_links(site):
    titles = {}
    for d in site.disclosures:
        titles[d["title"]] = titles.get(d["title"], 0) + 1
    assert titles["단일판매·공급계약체결"] == 10
    assert titles["[기재정정]단일판매·공급계약체결"] == 2
    assert titles["단일판매·공급계약해지"] == 2
    links = {d["id"]: d["related_id"] for d in site.disclosures
             if d["related_id"]}
    assert links == {"d021": "d001", "d025": "d010", "d028": "d014"}


def test_submitted_times_are_unique(site):
    times = [d["submitted_at"] for d in site.disclosures]
    assert len(set(times)) == 40


def test_json_files_are_utf8_without_bom():
    for name in ["stocks.json", "disclosures.json"]:
        raw = (DATA_DIR / name).read_bytes()
        assert not raw.startswith(b"\xef\xbb\xbf")
        json.loads(raw.decode("utf-8"))
