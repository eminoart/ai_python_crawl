"""run_daily.py: 날짜 폴더, 원본 HTML 보관, 실행 기록, 종료 코드."""
import json
from datetime import datetime

import pandas as pd
import pytest

import collect_products
import run_daily
from conftest import APPENDIX, CH07, break_names, copy_site, serve

DAY1 = datetime(2026, 12, 7, 8, 0, 0)
DAY2 = datetime(2026, 12, 8, 8, 0, 0)


def point(monkeypatch, base, folder, when=DAY1):
    """주소·저장 위치·날짜를 테스트용으로 바꾼다."""
    shop = run_daily.shop
    monkeypatch.setattr(shop, "START_URL", base + "/shop/list/1.html")
    monkeypatch.setattr(shop, "ROBOTS_URL", base + "/robots.txt")
    monkeypatch.setattr(shop, "PAUSE", 0)
    monkeypatch.setattr(shop, "RAW_DIR", shop.RAW_DIR)  # 끝나면 되돌림
    monkeypatch.setattr(shop, "PROGRESS_FILE", shop.PROGRESS_FILE)
    monkeypatch.setattr(run_daily, "HERE", folder)
    monkeypatch.setattr(run_daily, "DATA_DIR", folder / "data")
    monkeypatch.setattr(run_daily, "LOG_PATH",
                        folder / "logs" / "run_log.csv")
    set_day(monkeypatch, when)


def set_day(monkeypatch, when):
    class Fixed(datetime):
        @classmethod
        def now(cls, tz=None):
            return when

    monkeypatch.setattr(run_daily, "datetime", Fixed)


def read_log(folder):
    return pd.read_csv(folder / "logs" / "run_log.csv",
                       encoding="utf-8-sig", dtype=str,
                       keep_default_na=False)


def test_uses_chapter7_file_unchanged():
    copied = (APPENDIX / "collect_products.py").read_bytes()
    assert copied == (CH07 / "collect_products.py").read_bytes()
    assert run_daily.shop is collect_products


def test_pass_day(site, tmp_path, monkeypatch):
    base, _ = site
    point(monkeypatch, base, tmp_path)
    assert run_daily.main() == 0
    day = tmp_path / "data" / "2026-12-07"
    raw = sorted(p.name for p in (day / "raw").iterdir())
    assert raw == [f"list-{n:02d}.html" for n in range(1, 11)]
    assert not (day / "progress.json").exists()
    saved = (day / "products.csv").read_bytes()
    assert saved == (CH07 / "data" / "products.csv").read_bytes()
    log = read_log(tmp_path)
    assert list(log.columns) == run_daily.LOG_COLUMNS
    row = log.iloc[0].to_dict()
    assert row == {
        "시작": "2026-12-07 08:00:00", "끝": "2026-12-07 08:00:00",
        "폴더": "2026-12-07", "받은 쪽": "10",
        "멈춘 이유": "다음 링크 없음", "상태 코드": "200 11번",
        "상품": "115",
        "페이지 총": "115", "상품명 빈 값": "0%", "평점 빈 값": "14%",
        "결과": "통과", "메모": ""}


def test_pass_output_lines(site, tmp_path, monkeypatch, capsys):
    base, _ = site
    point(monkeypatch, base, tmp_path)
    run_daily.main()
    lines = capsys.readouterr().out.splitlines()
    assert lines[:10] == [f"목록 {n}쪽: 상품 12개" for n in range(1, 10)] + [
        "목록 10쪽: 상품 7개"]
    assert lines[10:] == [
        "저장: data/2026-12-07/products.csv",
        "결과: 통과 / 상품 115, 페이지 총 115, 상품명 빈 값 0%, "
        "평점 빈 값 14%",
        "상태 코드: 200 11번",  # robots.txt 1 + 목록 10
        "기록: logs/run_log.csv / 종료 코드 0",
    ]


@pytest.fixture
def broken_site(tmp_path):
    """6쪽 카드만 상품명 클래스가 바뀐 /shop/ 사본."""
    folder = copy_site(tmp_path / "site")
    break_names(folder, 6)
    with serve(folder) as served:
        yield served


def test_broken_day_keeps_html_not_csv(broken_site, tmp_path,
                                       monkeypatch, capsys):
    base, _ = broken_site
    lab = tmp_path / "lab"
    point(monkeypatch, base, lab)
    assert run_daily.main() == run_daily.BROKEN == 1
    lines = capsys.readouterr().out.splitlines()
    assert lines[10:] == [
        "결과: 깨짐 의심 / 상품 115, 페이지 총 115, 상품명 빈 값 10%, "
        "평점 빈 값 14%",
        "메모: 상품명이 빈 상품 있음",
        "상태 코드: 200 11번",
        "기록: logs/run_log.csv / 종료 코드 1",
    ]
    day = lab / "data" / "2026-12-07"
    assert not (day / "products.csv").exists()
    html = (day / "raw" / "list-06.html").read_text(encoding="utf-8")
    assert 'class="title"' in html  # 그날 화면을 나중에 열어 볼 수 있다
    row = read_log(lab).iloc[0]
    assert (row["결과"], row["상품명 빈 값"]) == ("깨짐 의심", "10%")


def test_broken_day_does_not_overwrite_good_csv(site, broken_site,
                                                tmp_path, monkeypatch):
    lab = tmp_path / "lab"
    point(monkeypatch, site[0], lab)
    assert run_daily.main() == 0
    csv_path = lab / "data" / "2026-12-07" / "products.csv"
    good = csv_path.read_bytes()
    point(monkeypatch, broken_site[0], lab)  # 같은 날 다시, 깨진 화면
    assert run_daily.main() == 1
    assert csv_path.read_bytes() == good
    day = csv_path.parent  # 첫 실행 원본은 raw-1로, 깨진 날 원본은 raw에
    assert len(list((day / "raw-1").glob("list-*.html"))) == 10
    html = (day / "raw" / "list-06.html").read_text(encoding="utf-8")
    assert 'class="title"' in html
    log = read_log(lab)
    assert list(log["결과"]) == ["통과", "깨짐 의심"]
    header = (lab / "logs" / "run_log.csv").read_text(encoding="utf-8-sig")
    assert header.count("시작,끝,폴더") == 1  # 머리줄은 한 번만


def test_price_shape_change_is_broken(tmp_path, monkeypatch, capsys):
    folder = copy_site(tmp_path / "site")
    path = folder / "shop" / "list" / "3.html"
    html = path.read_text(encoding="utf-8")
    path.write_text(html.replace('class="now"', 'class="sale"'),
                    encoding="utf-8")
    with serve(folder) as (base, _):
        point(monkeypatch, base, tmp_path / "lab")
        assert run_daily.main() == 1
    out = capsys.readouterr().out
    assert "결과: 깨짐 의심 / -" in out
    assert "메모: 카드를 못 읽음: 가격 규칙 밖: ''" in out


@pytest.fixture
def site_without_page3(tmp_path):
    folder = copy_site(tmp_path / "site")
    page3 = folder / "shop" / "list" / "3.html"
    kept = page3.read_bytes()
    page3.unlink()  # 3쪽만 404
    with serve(folder) as served:
        yield served, page3, kept


def test_failed_day_resumes_same_day(site_without_page3, tmp_path,
                                     monkeypatch, capsys):
    (base, log), page3, kept = site_without_page3
    lab = tmp_path / "lab"
    point(monkeypatch, base, lab)
    assert run_daily.main() == run_daily.FAILED == 2
    out = capsys.readouterr().out.splitlines()
    assert out[:2] == ["목록 1쪽: 상품 12개", "목록 2쪽: 상품 12개"]
    assert out[2] == "결과: 수집 못 함 / -"
    assert out[3] == f"메모: 404 File not found {base}/shop/list/3.html"
    assert out[4] == "상태 코드: 200 3번 · 404 1번"
    day = lab / "data" / "2026-12-07"
    progress = json.loads((day / "progress.json").read_text())
    assert progress == {"last_page": 2,
                        "next_url": base + "/shop/list/3.html"}
    page3.write_bytes(kept)  # 사이트가 돌아왔다
    start = len(log)
    assert run_daily.main() == 0  # 같은 날 다시: 3쪽부터 이어 받기
    out = capsys.readouterr().out.splitlines()
    assert out[0] == "목록 3쪽: 상품 12개"
    assert "상태 코드: 200 9번" in out  # 지난 실행 횟수는 섞이지 않음
    assert "/shop/list/1.html" not in log[start:]
    assert len(pd.read_csv(day / "products.csv")) == 115
    assert list(read_log(lab)["결과"]) == ["수집 못 함", "통과"]


def test_next_day_starts_fresh(site_without_page3, tmp_path,
                               monkeypatch, capsys):
    (base, _), page3, kept = site_without_page3
    lab = tmp_path / "lab"
    point(monkeypatch, base, lab, DAY1)
    assert run_daily.main() == 2  # 어제는 2쪽에서 끊김
    page3.write_bytes(kept)
    point(monkeypatch, base, lab, DAY2)
    capsys.readouterr()
    assert run_daily.main() == 0
    out = capsys.readouterr().out.splitlines()
    assert out[0] == "목록 1쪽: 상품 12개"  # 어제 기록에 이어 붙지 않음
    assert (lab / "data" / "2026-12-07" / "progress.json").exists()
    today = lab / "data" / "2026-12-08"
    assert len(list((today / "raw").glob("list-*.html"))) == 10
    assert list(read_log(lab)["폴더"]) == ["2026-12-07", "2026-12-08"]


def test_server_down_is_failed(tmp_path, monkeypatch, capsys):
    with serve(tmp_path) as (base, _):
        pass  # 서버를 바로 닫아 연결이 거부되는 주소를 만든다
    point(monkeypatch, base, tmp_path / "lab")
    assert run_daily.main() == 2
    out = capsys.readouterr().out
    assert "결과: 수집 못 함 / -" in out
    assert f"메모: 연결 실패(ConnectionError) {base}/robots.txt" in out
    assert "상태 코드: 응답 없음" in out


def test_failed_rerun_keeps_earlier_html(site, tmp_path, monkeypatch):
    lab = tmp_path / "lab"
    point(monkeypatch, site[0], lab)
    assert run_daily.main() == 0
    with serve(tmp_path) as (base, _):
        pass  # 서버를 바로 닫아 연결이 거부되는 주소를 만든다
    point(monkeypatch, base, lab)
    assert run_daily.main() == 2
    day = lab / "data" / "2026-12-07"
    assert len(list((day / "raw-1").glob("list-*.html"))) == 10
    assert list((day / "raw").iterdir()) == []
    assert (day / "products.csv").exists()


def test_rerun_after_raw1_deleted(site, tmp_path, monkeypatch):
    """raw-1만 지우고 raw-2를 남겨도 다음 실행이 멈추지 않는다(C2)."""
    lab = tmp_path / "lab"
    point(monkeypatch, site[0], lab)
    assert run_daily.main() == 0
    day = lab / "data" / "2026-12-07"
    kept = day / "raw-2"  # raw-1은 독자가 지웠다
    kept.mkdir()
    (kept / "list-01.html").write_text("지난 원본", encoding="utf-8")
    assert run_daily.main() == 0
    assert (kept / "list-01.html").read_text(encoding="utf-8") == "지난 원본"
    assert len(list((day / "raw-3").glob("list-*.html"))) == 10
    assert not (day / "raw-1").exists()
    assert list(read_log(lab)["결과"]) == ["통과", "통과"]


@pytest.mark.network
def test_deployed_site(tmp_path, monkeypatch):
    """배포된 /shop/에 원고 주소 그대로(배포 뒤에만 통과)."""
    monkeypatch.setattr(run_daily, "HERE", tmp_path)
    monkeypatch.setattr(run_daily, "DATA_DIR", tmp_path / "data")
    monkeypatch.setattr(run_daily, "LOG_PATH",
                        tmp_path / "logs" / "run_log.csv")
    shop = run_daily.shop
    monkeypatch.setattr(shop, "RAW_DIR", shop.RAW_DIR)
    monkeypatch.setattr(shop, "PROGRESS_FILE", shop.PROGRESS_FILE)
    assert run_daily.main() == 0
