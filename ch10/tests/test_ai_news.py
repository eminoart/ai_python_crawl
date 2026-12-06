"""ai_news.py(Crawl4AI CSS 스키마)와 '관련 기사' 함정을 check.py가 잡는지.

실제 브라우저(Playwright Chromium)를 띄운다. 함정 스키마
(tests/data/trap_schema.json)는 사람이 쓴 흉내이고 AI 결과가 아니다.
"""
import asyncio
import json
import sys

import pandas as pd
import pytest

from conftest import CH10
from test_collect_check import check_main, out

TRAP = CH10 / "tests" / "data" / "trap_schema.json"


@pytest.fixture
def ai(folder, monkeypatch):
    import ai_news
    monkeypatch.setattr(ai_news, "PAUSE", 0)
    monkeypatch.setattr(ai_news, "CSS_PATH", folder / "news_css.csv")
    monkeypatch.setattr(ai_news, "LOG_PATH", folder / "news_css_log.json")
    return ai_news


def run_ai(ai, base, *args):
    old = sys.argv
    sys.argv = ["ai_news.py", *args, "--base-url", base]
    try:
        asyncio.run(ai.main())
    finally:
        sys.argv = old


def csv(path):
    return pd.read_csv(path, encoding="utf-8-sig", dtype=str,
                       keep_default_na=False)


def test_human_schema_matches_hand_collection(ai, run, v2, folder, capsys):
    run("final", v2)
    out(capsys)
    run_ai(ai, v2)
    lines = out(capsys)
    assert lines[:5] == [
        "스키마: schema.json (기준 셀렉터 [data-article-id])",
        "목록 1쪽: 8건", "목록 2쪽: 8건", "목록 3쪽: 4건",
        "요청 로그: 200 3번"]
    hand = csv(folder / "news.csv")
    css = csv(folder / "news_css.csv")
    assert list(css.columns) == ["기사id", "제목", "날짜", "주소"]
    assert css.equals(hand[["기사id", "제목", "날짜", "주소"]])
    log = json.loads((folder / "news_css_log.json").read_text("utf-8"))
    assert log["전체건수"] == "전체 기사 20건"


def test_trap_schema_is_caught_by_check(ai, run, v1, v2, check, folder,
                                        capsys):
    run("v1", v1)
    check_main(check)  # 어제 기준 저장
    run("final", v2)
    out(capsys)
    run_ai(ai, v2, str(TRAP))
    lines = out(capsys)
    assert lines[1:4] == ["목록 1쪽: 12건", "목록 2쪽: 12건", "목록 3쪽: 8건"]
    css = csv(folder / "news_css.csv")
    page1 = set(css["주소"][:12].str[-4:])
    assert {"n012", "n011", "n004", "n001"} <= page1  # 1쪽에 없는 기사
    code = check_main(check, "--news", str(folder / "news_css.csv"))
    lines = out(capsys)
    assert code == 1
    assert "결과: 깨짐 의심(3가지)" in lines  # 건수는 참고, 구조로 잡는다
    assert "  기사 20 → 32" in lines
    assert "  - 전체 20건과 모은 32건이 다름" in lines
    assert "  - 중복 주소 12건" in lines
    assert "  - 날짜 모양이 다른 값 32건(예: '15시간 전')" in lines


def test_server_off_stops_without_saving(ai, folder, capsys):
    """서버가 꺼져 있으면 지난 결과를 지운 채 저장 없이 종료 코드 1."""
    import socket
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        base = f"http://127.0.0.1:{sock.getsockname()[1]}"
    (folder / "news_css.csv").write_text("어제 결과", encoding="utf-8")
    with pytest.raises(SystemExit) as stop:
        run_ai(ai, base)
    assert stop.value.code == f"멈춤: 연결 실패 {base}/news/"
    assert out(capsys)[-1] == "요청 로그: 연결 실패 1번"
    assert not (folder / "news_css.csv").exists()
    assert not (folder / "news_css_log.json").exists()


def test_missing_schema_is_usage_error(ai, v2, capsys):
    with pytest.raises(SystemExit) as stop:
        run_ai(ai, v2, "ch10/schema_ai.json")
    assert stop.value.code == 2
    assert "ch10/schema_ai.json 파일이 없습니다(ch10 폴더 기준)." \
        in capsys.readouterr().err


def test_missing_schema_removes_old_result(ai, v2, check, folder, capsys,
                                           monkeypatch):
    """키 없는 날: regen_schema 실패 → 없는 스키마 → 검사가 지난 결과를
    '통과'시키지 않고 파일 없음(종료 코드 2)으로 멈춘다."""
    # 8단계를 돌린 ch10/에 진짜 schema_ai.json이 있어도 '없는 날'이 되게
    monkeypatch.setattr(ai, "HERE", folder)
    (folder / "news_css.csv").write_text("기사id\n", encoding="utf-8")
    (folder / "news_css_log.json").write_text("{}", encoding="utf-8")
    with pytest.raises(SystemExit) as stop:
        run_ai(ai, v2, "schema_ai.json")
    assert stop.value.code == 2
    assert not (folder / "news_css.csv").exists()
    assert not (folder / "news_css_log.json").exists()
    capsys.readouterr()
    assert check_main(check, "--news", str(folder / "news_css.csv")) == 2
    assert capsys.readouterr().err.startswith("news_css.csv 파일이 없습니다.")
