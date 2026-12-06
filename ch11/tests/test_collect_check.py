"""collect.py·check.py: 어제(v1) → 깨진 날(v2) → 고친 안 → 승인."""
import hashlib
import json
import shutil

import pandas as pd
import pytest

from conftest import DATA, running

V1_RUN = [
    "셀렉터: .claude/skills/news-collector/scripts/selectors.json",
    "목록 3쪽: 기사 20건",
    "기사 쪽 20건 중 '새록' 언급 10건",
    "댓글 55개('새록' 기사만, 닉네임은 받지 않음)",
    "요청 로그: 200 37번",
]
BROKEN = ["  - 제목 빈 값 급증", "  - 날짜 빈 값 급증",
          "  - 목록 머리의 전체 건수를 못 읽음"]
PROPOSAL = "proposals/2026-12-06"


def out(capsys):
    return capsys.readouterr().out.splitlines()


def csv(path):
    return pd.read_csv(path, encoding="utf-8-sig", dtype=str,
                       keep_default_na=False)


def fingerprint(folder):
    """폴더 안 파일 내용의 지문(__pycache__ 빼고)."""
    return {path.name: hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(folder.iterdir()) if path.is_file()}


def propose(project, name):
    """tests/data의 셀렉터 안을 proposals/<날짜>/selectors.json으로."""
    folder = project / PROPOSAL
    folder.mkdir(parents=True)
    shutil.copy(DATA / name, folder / "selectors.json")
    return folder


@pytest.fixture
def yesterday(run, v1, capsys):
    """어제(v1) 수집과 첫 검사(기준 저장)."""
    assert run("collect", v1) == 0
    assert run("check") == 0
    capsys.readouterr()


def test_yesterday(run, v1, project, sleeps, capsys):
    assert run("collect", v1) == 0
    lines = out(capsys)
    assert lines[:5] == V1_RUN
    assert lines[5].startswith("저장: data/ news.csv 20행 · "
                               "comments.csv 55행 · sample.csv 5행")
    assert sleeps == [1] * 37
    news = csv(project / "data" / "news.csv")
    sample = csv(project / "data" / "sample.csv")
    assert len(news) == 20 and len(sample) == 5
    assert sample.merge(news).shape == (5, 5)  # 표본은 결과의 행
    assert run("check") == 0
    assert out(capsys)[-1] == ("결과: 기준 저장(data/news.csv → "
                               "data/baseline.json)")


def test_broken_day(yesterday, run, v2, project, capsys):
    assert run("collect", v2) == 0  # 수집은 조용히 끝난다
    assert out(capsys)[1] == "목록 1쪽: 기사 8건"
    assert run("check") == 1
    lines = out(capsys)
    assert "  기사 20 → 8" in lines  # 건수는 참고로만
    start = lines.index("결과: 깨짐 의심(3가지)")
    assert lines[start + 1:start + 4] == BROKEN
    assert lines[start + 5].startswith("다음 할 일: data/news.csv를")
    assert any("data-article-id" in line for line in lines)  # HTML 표본


def test_proposal_runs_outside_data(yesterday, run, v2, project,
                                    scripts, capsys):
    run("collect", v2)
    out(capsys)
    broken = (project / "data" / "news.csv").read_bytes()
    before = fingerprint(scripts)
    folder = propose(project, "selectors-v2-human.json")
    code = run("collect", v2, "--selectors", f"{PROPOSAL}/selectors.json",
               "--out", PROPOSAL)
    assert code == 0
    lines = out(capsys)
    assert lines[0] == f"셀렉터: {PROPOSAL}/selectors.json"
    assert lines[1:5] == V1_RUN[1:]
    assert {p.name for p in folder.iterdir()} == {
        "selectors.json", "news.csv", "comments.csv", "news_log.json",
        "sample.csv", "raw"}
    assert (project / "data" / "news.csv").read_bytes() == broken
    assert fingerprint(scripts) == before  # scripts/는 그대로
    assert run("check", None, "--news", f"{PROPOSAL}/news.csv") == 0
    lines = out(capsys)
    assert "목록이 밝힌 전체 건수: 20" in lines
    assert lines[-1] == "결과: 통과"


def test_proposal_news_equals_yesterday(yesterday, run, v1, v2, project):
    yesterday_news = csv(project / "data" / "news.csv")
    propose(project, "selectors-v2-human.json")
    run("collect", v2, "--selectors", f"{PROPOSAL}/selectors.json",
        "--out", PROPOSAL)
    today = csv(project / PROPOSAL / "news.csv")
    port1, port2 = v1.split(":")[2][:5], v2.split(":")[2][:5]
    today["주소"] = today["주소"].str.replace(port2, port1)
    assert today.equals(yesterday_news)


def test_trap_proposal_is_caught(yesterday, run, v2, project, capsys):
    """관련 기사까지 잡는 셀렉터(사람이 쓴 흉내, AI 결과 아님)."""
    propose(project, "selectors-v2-trap-not-ai.json")
    run("collect", v2, "--selectors", f"{PROPOSAL}/selectors.json",
        "--out", PROPOSAL)
    assert out(capsys)[1] == "목록 3쪽: 기사 32건"
    assert run("check", None, "--news", f"{PROPOSAL}/news.csv") == 1
    lines = out(capsys)
    assert "  기사 20 → 32" in lines
    assert "  - 주소 빈 값 급증" in lines
    assert "  - 전체 20건과 모은 32건이 다름" in lines
    sample = csv(project / PROPOSAL / "sample.csv")
    assert (sample["기사id"] == "").any()  # 표본에 관련 기사가 섞임


def test_approve_then_pass(yesterday, run, v2, project, scripts, capsys):
    run("collect", v2)
    folder = propose(project, "selectors-v2-human.json")
    shutil.copy(folder / "selectors.json", scripts / "selectors.json")
    assert run("collect", v2) == 0  # 승인 뒤: 기본 명령 그대로
    assert run("check") == 0
    assert out(capsys)[-1] == "결과: 통과"


def test_missing_selector_key(run, v2, project, capsys):
    folder = project / PROPOSAL
    folder.mkdir(parents=True)
    (folder / "selectors.json").write_text(
        json.dumps({"기사": "[data-article-id]"}), encoding="utf-8")
    code = run("collect", v2, "--selectors", f"{PROPOSAL}/selectors.json",
               "--out", PROPOSAL)
    assert code == 1
    assert "selectors.json에 없는 칸: ['제목'" in capsys.readouterr().err


def test_stops_on_non_200(run, project, capsys):
    with running(None) as base:  # /news/ 무대가 없는 서버
        code = run("collect", base)
    assert code == 1
    captured = capsys.readouterr()
    assert "요청 로그: 404 1번" in captured.out
    assert captured.err.startswith("멈춤: 404 ")


def test_stops_when_server_is_off(run, project, capsys):
    code = run("collect", "http://127.0.0.1:9")
    assert code == 1
    captured = capsys.readouterr()
    assert "요청 로그: 연결 실패 1번" in captured.out
    assert captured.err.strip() == ("멈춤: 연결 실패 "
                                    "http://127.0.0.1:9/news/")


def test_check_without_results(run, project, capsys):
    assert run("check") == 2
    assert capsys.readouterr().err.strip() == (
        "data/news.csv 파일이 없습니다. 수집이 끝까지 돌았는지 보세요.")


def test_broken_first_run_is_not_baseline(run, v2, project, capsys):
    run("collect", v2)
    assert run("check") == 1
    assert not (project / "data" / "baseline.json").exists()


def test_set_baseline_refuses_broken_day(yesterday, run, v2, project,
                                         capsys):
    """사람이 set_baseline.py를 써도 깨진 날은 기준이 되지 않는다."""
    baseline = project / "data" / "baseline.json"
    before = baseline.read_bytes()
    run("collect", v2)
    assert run("set_baseline") == 1
    lines = out(capsys)
    head = [line for line in lines if line.startswith("기준:")]
    assert head[0].startswith("기준: 새로 정함(set_baseline.py, 기존 기준 ")
    assert "결과: 깨짐 의심(3가지)" in lines  # 빈 값은 기존 기준과 견줌
    assert baseline.read_bytes() == before


def test_set_baseline_on_good_day(yesterday, run, v1, project, capsys):
    run("collect", v1)
    assert run("set_baseline") == 0
    assert out(capsys)[-1] == ("결과: 기준 저장(data/news.csv → "
                               "data/baseline.json)")


def test_unexpected_error_is_code_2(yesterday, run, project, capsys):
    """검사 중 예상 못 한 오류는 깨짐 의심(1)이 아니라 2로."""
    (project / "data" / "baseline.json").write_text("{", encoding="utf-8")
    assert run("check") == 2
    assert capsys.readouterr().err.startswith(
        "검사 중 오류: JSONDecodeError: ")


@pytest.mark.parametrize("text, expected", [
    ("2026-12-04T17:55:00+09:00", "2026-12-04 17:55"),
    ("2026-12-04T08:55:00+0000", "2026-12-04 17:55"),  # UTC → 한국
    ("2026.12.04 17:55", "2026-12-04 17:55"),
    ("15시간 전", "15시간 전")])
def test_clean_date_in_korea_time(collect, text, expected):
    assert collect.clean_date(text) == expected


@pytest.mark.parametrize("args, message", [
    (["--selectors", "tests/x.json", "--out", PROPOSAL],
     "--selectors는 proposals/ 아래 파일만 받습니다"),
    (["--selectors", f"{PROPOSAL}/selectors.json"],
     "--selectors를 쓰면 --out도 proposals/<폴더>여야 합니다"),
    (["--selectors", f"{PROPOSAL}/selectors.json", "--out", "data"],
     "--selectors를 쓰면 --out도 proposals/<폴더>여야 합니다"),
    (["--selectors", f"{PROPOSAL}/selectors.json", "--out", "proposals"],
     "--selectors를 쓰면 --out도 proposals/<폴더>여야 합니다"),
    (["--out", ".claude/skills/news-collector"],
     "--out은 data나 proposals/<폴더>만 받습니다"),
    (["--out", f"{PROPOSAL}/../../.."],
     "--out은 data나 proposals/<폴더>만 받습니다"),
    (["--base-url", "http://example.com"], "unrecognized arguments")])
def test_collect_refuses_paths(run, project, sleeps, capsys, args,
                               message):
    """허락한 스크립트가 위험한 인자를 스스로 거절한다(요청 없음)."""
    assert run("collect", None, *args) == 2
    assert message in capsys.readouterr().err
    assert sleeps == [] and not (project / "data").exists()


def test_check_has_no_set_baseline(run, project, capsys):
    assert run("check", None, "--set-baseline") == 2
    assert "unrecognized arguments" in capsys.readouterr().err


@pytest.mark.parametrize("name, option", [("collect", "--selectors"),
                                          ("collect", "--out"),
                                          ("check", "--news"),
                                          ("set_baseline", "사람만")])
def test_help(run, name, option, capsys):
    assert run(name, None, "--help") == 0
    assert option in capsys.readouterr().out


def test_comments_have_no_nickname(run, v1, project):
    run("collect", v1)
    comments = csv(project / "data" / "comments.csv")
    assert len(comments) == 55
    assert "***" not in comments.to_csv()
