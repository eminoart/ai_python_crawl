"""완성본 collect_quotes.py: 간격·재시도·멈춤·캐시·요청 로그·거래일 폴더."""
from collections import Counter

import pandas as pd
import pytest

from conftest import burst, running, stub_server
from mock_server.app import MockApp
from mock_server.limiter import RateLimiter
from mock_server.stock import StockSite

TOP10 = ["VS130", "VS099", "VS033", "VS076", "VS048",
         "VS065", "VS035", "VS071", "VS114", "VS018"]
DISCLOSURES = {"VS130": "d021 d001", "VS099": "d032", "VS033": "d030",
               "VS076": "d040 d023", "VS048": "d039 d022",
               "VS065": "d037", "VS114": "d038 d024"}
DAY = "2026-12-04"  # 모의 서버 시세표의 거래일
NORMAL_RUN = [
    f"거래일 {DAY}: raw/{DAY}/에 저장",
    "시세표: 5개 중 새로 받음 4",  # 1쪽은 거래일을 읽으며 받음
    "시세표 150종목 중 거래량 상위 10",
    "상세: 10개 중 새로 받음 10",
    "공시: 11개 중 새로 받음 11",
    "요청 로그: 200 26번",
]


def output_lines(capsys):
    return capsys.readouterr().out.splitlines()


def read_csv(path):
    return pd.read_csv(path, encoding="utf-8-sig", keep_default_na=False)


def test_one_second_pause_gets_only_200(quotes, sleeps, tmp_path,
                                        capsys):
    quotes.main()
    lines = output_lines(capsys)
    assert lines[:6] == NORMAL_RUN
    assert lines[6].startswith("quotes.csv에 10행 저장 (약 ")
    assert sleeps == [1] * 26  # 요청마다 1초, 재시도 없음
    assert [p.name for p in (tmp_path / "raw").iterdir()] == [DAY]
    assert len(list((tmp_path / "raw" / DAY).iterdir())) == 26


def test_quotes_csv_is_top10_with_disclosures(quotes, sleeps, tmp_path):
    quotes.main()
    df = read_csv(tmp_path / "quotes.csv")
    assert list(df["종목코드"]) == TOP10
    assert list(df.columns) == ["종목코드", "종목명", "종가", "등락률(%)",
                                "거래량", "거래대금(백만 원)", "공시"]
    first = df.iloc[0].to_dict()
    assert first == {"종목코드": "VS130", "종목명": "너나들이디스플레이",
                     "종가": 195000, "등락률(%)": -29.98,
                     "거래량": 16176540, "거래대금(백만 원)": 3882370,
                     "공시": "d021 d001"}
    found = {code: ids for code, ids in zip(df["종목코드"], df["공시"])
             if ids}
    assert found == DISCLOSURES
    assert df["거래량"].is_monotonic_decreasing


def test_disclosure_bodies_saved_for_next_step(quotes, sleeps, tmp_path):
    quotes.main()
    raw = tmp_path / "raw" / DAY
    ids = " ".join(DISCLOSURES.values()).split()
    for doc_id in ids:
        html = (raw / f"disclosure-{doc_id}.html").read_text("utf-8")
        assert 'class="disclosure"' in html
        assert 'class="body"' in html


def test_retry_after_is_obeyed(quotes, sleeps, session, base, capsys):
    assert burst(session, base, 20) == [200] * 20  # 한도까지 채움
    quotes.main()
    lines = output_lines(capsys)
    assert lines[0] == "  429: 10.0초 쉬고 다시 보냄"
    assert lines[-2] == "요청 로그: 429 1번 · 200 26번"
    assert sleeps[:3] == [1, 10, 1]  # 간격 → Retry-After → 간격


def test_stops_on_first_403(quotes, sleeps, session, base, tmp_path,
                            capsys):
    burst(session, base, 26)  # 첫 시도처럼 403까지
    with pytest.raises(SystemExit) as stopped:
        quotes.main()
    assert stopped.value.code == 1
    lines = output_lines(capsys)
    assert lines[0] == "멈춤: 시세표 0/5 받음 (다시 돌리면 그다음부터)"
    assert lines[1].startswith("이유: 403 Forbidden · ")
    assert lines[1].endswith(" · " + base + "/stock/quotes?page=1")
    assert lines[2] == "요청 로그: 403 1번"
    assert len(lines) == 3
    assert not (tmp_path / "quotes.csv").exists()
    assert list((tmp_path / "raw").iterdir()) == []  # 막힌 응답은 저장 안 함


def test_stops_after_three_429_in_a_row(quotes, frozen_sleeps, session,
                                        base, capsys):
    burst(session, base, 20)
    with pytest.raises(SystemExit):
        quotes.main()  # 기다려도 시간이 가지 않아 429가 계속됨
    lines = output_lines(capsys)
    assert lines[:2] == ["  429: 10.0초 쉬고 다시 보냄",
                         "  429: 10.0초 쉬고 다시 보냄"]
    assert lines[2] == "멈춤: 시세표 0/5 받음 (다시 돌리면 그다음부터)"
    assert lines[3].startswith("이유: 429 Too Many Requests · ")
    assert lines[4] == "요청 로그: 429 3번"


def test_stop_in_detail_stage_reports_n_of_total(quotes, sleeps, session,
                                                 base, tmp_path, capsys,
                                                 monkeypatch):
    quotes.main()  # 한 번 다 받은 뒤
    raw = tmp_path / "raw" / DAY
    for name in ["item-VS076.html", "item-VS048.html"]:
        (raw / name).unlink()  # 상세 둘을 지우고
    capsys.readouterr()
    real_fetch = quotes.fetch

    def fetch_then_block(*args):
        response = real_fetch(*args)
        if response.url.endswith("quotes?page=1"):
            burst(session, base, 26)  # 거래일을 읽은 직후 막힘
        return response

    monkeypatch.setattr(quotes, "fetch", fetch_then_block)
    with pytest.raises(SystemExit):
        quotes.main()
    lines = output_lines(capsys)
    assert lines[:3] == [f"거래일 {DAY}: raw/{DAY}/에 저장",
                         "시세표: 5개 중 새로 받음 0",
                         "시세표 150종목 중 거래량 상위 10"]
    assert lines[3] == "멈춤: 상세 3/10 받음 (다시 돌리면 그다음부터)"
    assert lines[4].endswith("/stock/item/VS076")


def test_second_run_uses_cache(quotes, sleeps, capsys):
    quotes.main()
    capsys.readouterr()
    sleeps.clear()
    quotes.main()
    lines = output_lines(capsys)
    assert lines[1] == "시세표: 5개 중 새로 받음 0"
    assert lines[5] == "요청 로그: 200 1번"  # 거래일을 보는 1쪽만
    assert lines[6].startswith("quotes.csv에 10행 저장")
    assert sleeps == [1]


def test_resume_gets_only_missing(quotes, sleeps, tmp_path, capsys):
    quotes.main()
    raw = tmp_path / "raw" / DAY
    (raw / "quotes-3.html").unlink()
    (raw / "disclosure-d001.html").unlink()
    capsys.readouterr()
    quotes.main()
    lines = output_lines(capsys)
    assert lines[1] == "시세표: 5개 중 새로 받음 1"
    assert lines[4] == "공시: 11개 중 새로 받음 1"
    assert lines[5] == "요청 로그: 200 3번"  # 1쪽 + 지운 둘


def test_new_trade_day_gets_own_folder(quotes, sleeps, clock, tmp_path,
                                       monkeypatch):
    """다음 거래일에 돌려도 전날 폴더는 그대로 남는다."""
    old = tmp_path / "raw" / "2026-12-03"
    old.mkdir(parents=True)
    (old / "quotes-1.html").write_text("전날 원본", encoding="utf-8")
    quotes.main()  # 2026-12-04
    site = StockSite(limiter=RateLimiter(clock=clock))
    site.date = "2026-12-07"  # 다음 거래일(월)
    with running(MockApp([site])) as url:
        monkeypatch.setattr(quotes, "BASE_URL", url + "/stock/")
        quotes.main()
    raw = tmp_path / "raw"
    assert sorted(p.name for p in raw.iterdir()) == [
        "2026-12-03", DAY, "2026-12-07"]
    assert (old / "quotes-1.html").read_text("utf-8") == "전날 원본"
    assert len(list((raw / DAY).iterdir())) == 26
    assert len(list((raw / "2026-12-07").iterdir())) == 26


def test_log_text():
    log = Counter([200, 200, 429, 200, 403])
    assert quotes_log_text(log) == "200 3번 · 429 1번 · 403 1번"


def quotes_log_text(log):
    import collect_quotes
    return collect_quotes.log_text(log)


def test_5xx_backoff_then_give_up(sleeps, capsys, monkeypatch, tmp_path):
    import collect_quotes as quotes

    monkeypatch.setattr(quotes.random, "uniform", lambda a, b: 0.5)
    with stub_server([(503, {})] * 4) as (url, seen):
        with quotes.requests.Session() as session:
            log = Counter()
            ok = quotes.download(session, "시세표",
                                 [(tmp_path / "a.html", url + "/a")], log)
    assert ok is False
    assert len(seen) == 4  # 첫 요청 + 재시도 3번
    assert sleeps == [1, 1.5, 1, 2.5, 1, 4.5, 1]  # 간격과 1→2→4(+0.5)
    lines = output_lines(capsys)
    assert lines[:3] == ["  503: 1.5초 쉬고 다시 보냄",
                         "  503: 2.5초 쉬고 다시 보냄",
                         "  503: 4.5초 쉬고 다시 보냄"]
    assert lines[3] == "멈춤: 시세표 0/1 받음 (다시 돌리면 그다음부터)"
    assert lines[4].startswith("이유: 503 Service Unavailable · ")
    assert log == Counter({503: 4})


def test_date_retry_after_over_http(sleeps, monkeypatch, tmp_path):
    import collect_quotes as quotes

    when = "Sun, 06 Dec 2099 00:00:00 GMT"  # 아주 먼 날짜
    soon = {"Retry-After": "3"}
    with stub_server([(429, soon), (429, {"Retry-After": when})]) \
            as (url, seen):
        with quotes.requests.Session() as session:
            log = Counter()
            ok = quotes.download(session, "상세",
                                 [(tmp_path / "a.html", url + "/a")], log)
    assert ok is False  # MAX_WAIT(60초)보다 길어 멈춤
    assert sleeps == [1, 3, 1]
    assert log == Counter({429: 2})


def test_404_is_skipped_not_stopped(sleeps, capsys, monkeypatch,
                                    tmp_path):
    import collect_quotes as quotes

    with stub_server([(404, {}), (200, {})]) as (url, seen):
        with quotes.requests.Session() as session:
            jobs = [(tmp_path / "a.html", url + "/a"),
                    (tmp_path / "b.html", url + "/b")]
            ok = quotes.download(session, "공시", jobs, Counter())
    assert ok is True
    lines = output_lines(capsys)
    assert lines[0] == f"건너뜀: 404 {url}/a"
    assert lines[1] == "공시: 2개 중 새로 받음 1"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["b.html"]
