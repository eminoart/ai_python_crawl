"""collect_news.py 세 판(v1용·셀렉터만·완성본)과 check.py 깨짐 감지."""
import json
import sys
from pathlib import Path

import pandas as pd
import pytest

from conftest import CH10, point

V1_RUN = [
    "목록 3쪽: 기사 20건",
    "기사 쪽 20건 중 '새록' 언급 10건",
    "댓글 55개('새록' 기사만, 닉네임은 받지 않음)",
    "요청 로그: 200 37번",
]
BRAND_IDS = ["n018", "n016", "n015", "n012", "n011",
             "n008", "n007", "n006", "n004", "n001"]


def out(capsys):
    return capsys.readouterr().out.splitlines()


def csv(path):
    return pd.read_csv(path, encoding="utf-8-sig", dtype=str,
                       keep_default_na=False)


def test_v1_code_on_v1(run, v1, folder, sleeps, capsys):
    run("v1", v1)
    lines = out(capsys)
    assert lines[:4] == V1_RUN
    assert lines[4].startswith("news.csv 20행 · comments.csv 55행 저장")
    assert sleeps == [1] * 37  # 요청마다 1초
    news = csv(folder / "news.csv")
    assert list(news.columns) == ["기사id", "제목", "날짜", "주소", "브랜드"]
    assert (news[["제목", "날짜", "주소"]] != "").all().all()
    assert news.iloc[0]["날짜"] == "2026-12-04 17:55"
    assert list(news[news["브랜드"] == "True"]["기사id"]) == BRAND_IDS
    names = {p.name for p in (folder / "raw").iterdir()}
    assert {"list-1.html", "list-3.html", "article-n001.html"} <= names
    assert len(names) == 23  # 목록 3 + 기사 20(댓글 JSON은 저장 안 함)


def test_comments_have_no_nickname(run, v1, folder):
    run("v1", v1)
    comments = csv(folder / "comments.csv")
    assert list(comments.columns) == ["기사id", "댓글id", "작성시각", "글"]
    assert len(comments) == 55
    assert "***" not in comments.to_csv()


def test_v1_code_on_v2_is_silent(run, v2, folder, capsys):
    run("v1", v2)  # 예외 없이 끝난다
    lines = out(capsys)
    assert lines == ["목록 1쪽: 기사 8건",
                     "기사 쪽 8건 중 '새록' 언급 2건",
                     "댓글 10개('새록' 기사만, 닉네임은 받지 않음)",
                     "요청 로그: 200 12번", lines[4]]
    assert lines[4].startswith("news.csv 8행 · comments.csv 10행 저장")
    news = csv(folder / "news.csv")
    assert (news["제목"] == "").all() and (news["날짜"] == "").all()
    assert (news["주소"] != "").all()  # 주소는 기사 번호로 만든다
    log = json.loads((folder / "news_log.json").read_text("utf-8"))
    assert log["전체건수"] == "" and log["상태코드"] == {"200": 12}


def test_final_on_v2_equals_v1_on_v1(run, v1, v2, folder):
    run("v1", v1)
    yesterday = (folder / "news.csv").read_bytes()
    comments = (folder / "comments.csv").read_bytes()
    run("final", v2)
    news = (folder / "news.csv").read_bytes()
    # 주소의 포트만 다르다(테스트 서버 둘)
    port1, port2 = v1.split(":")[2][:5], v2.split(":")[2][:5]
    assert news.replace(port2.encode(), port1.encode()) == yesterday
    assert (folder / "comments.csv").read_bytes() == comments


def test_selectors_only_keeps_relative_dates(run, v2, folder):
    run("selectors", v2)
    news = csv(folder / "news.csv")
    assert len(news) == 20 and (news["제목"] != "").all()
    assert news.iloc[0]["날짜"] == "15시간 전"


def test_final_reads_v1_too(collectors):
    final = collectors["final"]
    assert final.clean_date("2026.12.04 17:55") == "2026-12-04 17:55"
    assert final.clean_date("2026-12-04T17:55:00+09:00") == \
        "2026-12-04 17:55"
    assert final.clean_date("15시간 전") == "15시간 전"


def test_utc_time_becomes_korean_time(collectors):
    final = collectors["final"]
    assert final.clean_date("2026-12-04T08:55:00Z") == "2026-12-04 17:55"
    assert final.clean_date("2026-12-04T20:30:00+00:00") == \
        "2026-12-05 05:30"  # 밤 기사는 한국 날짜로 하루 뒤


def test_server_off_stops_in_one_line(collectors, folder, monkeypatch,
                                      capsys):
    import socket
    with socket.socket() as sock:  # 비어 있는 포트 하나를 얻고 닫는다
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    module = point(collectors["final"], folder, monkeypatch)
    monkeypatch.setattr(sys, "argv", ["collect_news.py", "--base-url",
                                      f"http://127.0.0.1:{port}"])
    with pytest.raises(SystemExit) as stop:
        module.main()
    assert stop.value.code == \
        f"멈춤: 연결 실패 http://127.0.0.1:{port}/news/"
    assert out(capsys) == ["요청 로그: 연결 실패 1번"]
    assert not (folder / "news.csv").exists()


def test_help_does_not_collect(collectors, folder, monkeypatch, capsys):
    module = point(collectors["final"], folder, monkeypatch)
    monkeypatch.setattr(sys, "argv", ["collect_news.py", "--help"])
    with pytest.raises(SystemExit) as stop:
        module.main()
    assert stop.value.code == 0
    assert "--base-url" in capsys.readouterr().out
    assert not (folder / "raw").exists()


def test_only_selectors_and_date_lines_differ():
    final = (CH10 / "collect_news.py").read_text("utf-8").splitlines()
    step = (CH10 / "_steps" / "01-v1" / "collect_news.py").read_text(
        "utf-8").splitlines()
    changed = [line for line in final if line not in step]
    # 셀렉터 4줄 + 날짜 형식 2줄 + datetime 2줄 + 시간대 5줄
    # (import·KST·clean_date 설명·바꾸는 2줄)
    assert len(changed) == 13


def check_main(check, *args):
    old = sys.argv
    sys.argv = ["check.py", *args]
    try:
        check.main()
        return None  # main은 늘 SystemExit로 끝난다
    except SystemExit as stop:
        return stop.code
    finally:
        sys.argv = old


def test_first_check_saves_baseline(run, v1, check, folder, capsys):
    run("v1", v1)
    out(capsys)
    assert check_main(check) == 0
    lines = out(capsys)
    assert lines[:2] == ["응답 판정: 정상 37번", "상태 코드: 200 37번"]
    assert lines[2].startswith("기준: 없음(통과하면 오늘을 기준으로)")
    assert lines[3:8] == ["건수(기준 → 오늘, 참고):", "  기사 - → 20",
                          "  새록 기사 - → 10", "  댓글 - → 55",
                          "빈 값 비율(기준 → 오늘):"]
    assert lines[-1] == "결과: 기준 저장(news.csv → baseline.json)"
    base = json.loads((folder / "baseline.json").read_text("utf-8"))
    assert base["건수"] == {"기사": 20, "새록 기사": 10, "댓글": 55}
    assert base["빈 값"] == {"제목": 0.0, "날짜": 0.0, "주소": 0.0}
    assert 'class="news-item"' in "\n".join(base["HTML 표본"])


@pytest.fixture
def baseline(run, v1, check, capsys):
    run("v1", v1)
    check_main(check)
    out(capsys)


def test_broken_day_is_caught(baseline, run, v2, check, folder, capsys):
    run("v1", v2)
    out(capsys)
    assert check_main(check) == 1
    lines = out(capsys)
    assert lines[:2] == ["응답 판정: 정상 12번", "상태 코드: 200 12번"]
    assert lines[3:22] == [
        "건수(기준 → 오늘, 참고):",
        "  기사 20 → 8",
        "  새록 기사 10 → 2",
        "  댓글 55 → 10",
        "빈 값 비율(기준 → 오늘):",
        "  제목 0% → 100% 급증",
        "  날짜 0% → 100% 급증",
        "  주소 0% → 0%",
        "목록이 밝힌 전체 건수: 못 읽음",
        "날짜 모양이 다른 값: 0건",
        "중복 주소: 0건",
        "결과: 깨짐 의심(3가지)",
        "  - 제목 빈 값 급증",
        "  - 날짜 빈 값 급증",
        "  - 목록 머리의 전체 건수를 못 읽음",
        "원인 추정: (사람이 채움 — 아래 HTML 표본과 개발자도구로)",
        "다음 할 일: news.csv를 쓰지 말고, 바뀐 곳을 찾아 셀렉터를 고친 뒤"
        " 다시 수집·검사",
        "HTML 표본(collect_news.py가 받은 raw/list-1.html, <main> 앞 16줄):",
        "  <div class=\"feed-wrap\">",
    ]
    text = "\n".join(lines)
    assert 'class="card" data-article-id="n020"' in text  # HTML 표본
    assert 'datetime="2026-12-04T17:55:00+09:00"' in text
    history = csv(folder / "check_log.csv")
    assert list(history["결과"]) == ["기준 저장", "깨짐 의심"]
    assert (folder / "check_log.csv").read_bytes().count(
        "﻿".encode()) == 1  # BOM은 맨 앞 한 번


def test_selectors_only_is_caught_by_date_shape(baseline, run, v2, check,
                                                capsys):
    run("selectors", v2)
    out(capsys)
    assert check_main(check) == 1
    lines = out(capsys)
    assert "결과: 깨짐 의심(1가지)" in lines
    assert "  - 날짜 모양이 다른 값 20건(예: '15시간 전')" in lines


def test_fixed_code_passes(baseline, run, v2, check, folder, capsys):
    run("final", v2)
    out(capsys)
    assert check_main(check) == 0
    lines = out(capsys)
    assert lines[-1] == "결과: 통과"
    assert "목록이 밝힌 전체 건수: 20" in lines
    base = json.loads((folder / "baseline.json").read_text("utf-8"))
    assert 'class="news-item"' in "\n".join(base["HTML 표본"])  # 안 바뀜


def test_set_baseline(baseline, run, v2, check, folder, capsys):
    run("final", v2)
    out(capsys)
    assert check_main(check, "--set-baseline") == 0
    lines = out(capsys)
    assert lines[2].startswith("기준: 새로 정함(--set-baseline, 기존 기준 ")
    assert "  제목 0% → 0%" in lines
    assert lines[-1] == "결과: 기준 저장(news.csv → baseline.json)"
    base = json.loads((folder / "baseline.json").read_text("utf-8"))
    assert 'class="card"' in "\n".join(base["HTML 표본"])


def test_extra_column_problems(check):
    news = pd.DataFrame({"제목": ["가", "나", "다"],
                         "날짜": ["2026-12-04 17:55", "", "어제"],
                         "주소": ["a", "a", ""]})
    log = {"상태코드": {"200": 3, "429": 1}, "전체건수": "총 3건"}
    lines, problems = check.inspect(news, log)
    assert lines == ["목록이 밝힌 전체 건수: 3",
                     "날짜 모양이 다른 값: 1건", "중복 주소: 1건"]
    assert problems == ["날짜 모양이 다른 값 1건(예: '어제')",
                        "중복 주소 1건", "정상이 아닌 응답 1번"]


def test_verdict_names(check):
    codes = (200, 301, 404, 429, 503, "200", "None", "연결 실패")
    assert [check.verdict(code) for code in codes] \
        == ["정상", "이동함", "거부·없음", "너무 많이 요청함",
            "서버 오류·응답 없음", "정상", "서버 오류·응답 없음",
            "서버 오류·응답 없음"]


def test_stated_total_reads_commas(check):
    totals = ["총 20건 · 최신순", "전체 기사 20건", "총 1,234건", "", "건"]
    assert [check.stated_total({"전체건수": text}) for text in totals] \
        == [20, 20, 1234, None, None]


def test_missing_column_counts_as_empty(check):
    news = pd.DataFrame({"제목": ["가"]})
    today = check.measure(news, pd.DataFrame())
    assert today["빈 값"] == {"제목": 0.0, "날짜": 1.0, "주소": 1.0}


def test_content_counts_are_not_judged(baseline, run, v1, check, folder,
                                       capsys):
    """뉴스가 적은 날: 새록 기사·댓글이 줄어도 구조가 맞으면 통과."""
    run("v1", v1)
    news = csv(folder / "news.csv")
    news["브랜드"] = "False"
    news.to_csv(folder / "news.csv", index=False, encoding="utf-8-sig")
    (folder / "comments.csv").write_text("기사id,댓글id,작성시각,글\n",
                                         encoding="utf-8-sig")
    out(capsys)
    assert check_main(check) == 0
    lines = out(capsys)
    assert "  새록 기사 10 → 0" in lines and "  댓글 55 → 0" in lines
    assert lines[-1] == "결과: 통과"


def test_broken_first_run_is_not_saved(run, v2, check, folder, capsys):
    run("v1", v2)  # 기준이 없는 첫 실행부터 깨져 있다
    out(capsys)
    assert check_main(check) == 1
    lines = out(capsys)
    assert "결과: 깨짐 의심(3가지)" in lines
    assert "기준은 저장하지 않았습니다(깨진 결과가 기준이 되지 않게)." in lines
    assert not (folder / "baseline.json").exists()
    assert list(csv(folder / "check_log.csv")["결과"]) == ["깨짐 의심"]


def test_set_baseline_refuses_broken_day(baseline, run, v2, check, folder,
                                         capsys):
    run("v1", v2)
    out(capsys)
    assert check_main(check, "--set-baseline") == 1
    lines = out(capsys)
    assert lines[2].startswith("기준: 새로 정함(--set-baseline, 기존 기준 ")
    assert "  제목 0% → 100% 급증" in lines  # 기존 기준과 견줌('많음' 아님)
    base = json.loads((folder / "baseline.json").read_text("utf-8"))
    assert base["건수"]["기사"] == 20  # 어제 기준 그대로


@pytest.mark.parametrize("missing", ["news.csv", "news_log.json"])
def test_missing_input_exits_2(run, v1, check, folder, missing, capsys):
    run("v1", v1)
    (folder / missing).unlink()
    out(capsys)
    assert check_main(check) == 2
    assert capsys.readouterr().err.startswith(f"{missing} 파일이 없습니다.")


def test_usage_error_exits_2(check, capsys):
    assert check_main(check, "--wrong") == 2


def test_news_path_is_relative_to_ch10(check, monkeypatch):
    seen = []
    monkeypatch.setattr(check, "report",
                        lambda path, set_baseline: seen.append(path) or 0)
    check_main(check, "--news", "news_css.csv")
    check_main(check, "--news", "/tmp/elsewhere.csv")
    assert seen == [CH10 / "news_css.csv", Path("/tmp/elsewhere.csv")]


def test_news_path_with_folder_name_also_works(check, folder,
                                               monkeypatch):
    """'ch10/news_css.csv'처럼 폴더 이름을 붙여 적어도 찾는다."""
    seen = []
    monkeypatch.setattr(check, "report",
                        lambda path, set_baseline: seen.append(path) or 0)
    monkeypatch.setattr(check, "HERE", folder / "ch10")
    (folder / "ch10").mkdir()
    (folder / "ch10" / "news_css.csv").write_text("", encoding="utf-8")
    monkeypatch.chdir(folder)
    check_main(check, "--news", "ch10/news_css.csv")
    assert seen == [folder / "ch10" / "news_css.csv"]


def test_unexpected_error_exits_2_not_1(baseline, check, folder, capsys):
    """검사 자체가 실패하면 깨짐 의심(1)이 아니라 2."""
    (folder / "baseline.json").write_text("{깨진 파일", encoding="utf-8")
    assert check_main(check) == 2
    err = capsys.readouterr().err
    assert err.startswith("검사 중 오류: JSONDecodeError")


def test_empty_csv_and_no_response_are_broken(baseline, check, folder,
                                              capsys):
    """ai_news.py가 예전처럼 빈 파일과 None 상태를 남긴 경우."""
    (folder / "news_css.csv").write_text("", encoding="utf-8-sig")
    log = {"실행시각": "2026-12-05 23:00:00",
           "상태코드": {"200": 1, "None": 1}, "전체건수": ""}
    (folder / "news_css_log.json").write_text(json.dumps(log),
                                               encoding="utf-8")
    code = check_main(check, "--news", str(folder / "news_css.csv"))
    lines = out(capsys)
    assert code == 1
    assert lines[:2] == ["응답 판정: 정상 1번 · 서버 오류·응답 없음 1번",
                         "상태 코드: 200 1번 · None 1번"]
    assert "  - 모은 기사가 0건" in lines
    assert "  - 정상이 아닌 응답 1번" in lines
    assert not any(line.startswith("  댓글") for line in lines)
