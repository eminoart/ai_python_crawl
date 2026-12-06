"""check.py·chart.py: 정답표로 만든 jobs.csv(+일부러 넣은 틀림)로 검수.

AI가 다 맞혔을 때(truth_rows)와, 우대 기술을 필수에 섞고(j005 Spark)
월급을 12배 하지 않은(j014 350) 두 가지 틀림을 넣었을 때를 본다.
실제 Gemini 결과가 아니다(실제 결과는 _output/llm/).
"""
import json

import pandas as pd
import pytest

import chart
import check
import collect_jobs
from conftest import LOGIN, log_in, save_raw, truth_rows, write_jobs_csv
from mock_server.jobs.data import POSTINGS


def with_mistakes(rows):
    for row in rows:
        if row["공고번호"] == "j005":
            row["필수_기술"] = row["필수_기술"] + ["Spark"]  # 원문은 우대
        if row["공고번호"] == "j014":
            row["연봉_최소"] = row["연봉_최대"] = 350  # 월 350만 원 그대로
    return rows


@pytest.fixture
def lab(roomy_base, session, tmp_path, sleeps, monkeypatch, capsys):
    """collect_jobs.py 결과·raw/·CSS 결과·로그인 기록을 tmp_path에."""
    base = roomy_base  # 요청 제한을 넉넉히(raw/를 쉬지 않고 받음)
    for name, path in [("BASE_URL", base + "/jobs/"),
                       ("AUTH_FILE", tmp_path / "auth.json"),
                       ("PROGRESS_FILE", tmp_path / "progress.json"),
                       ("CSV_PATH", tmp_path / "jobs_hand.csv")]:
        monkeypatch.setattr(collect_jobs, name, path)
    log_in(base, tmp_path / "auth.json")
    collect_jobs.main()
    session.post(base + "/jobs/login", data=LOGIN, timeout=10)
    save_raw(base, session, tmp_path / "raw")
    hand = pd.read_csv(tmp_path / "jobs_hand.csv", encoding="utf-8-sig")
    hand[["공고번호", "제목", "회사", "경력", "마감"]].to_csv(
        tmp_path / "jobs_css.csv", index=False, encoding="utf-8-sig")
    (tmp_path / "login_log.json").write_text(
        json.dumps({"로그인 확인": 30, "풀림": 0}), encoding="utf-8")
    for name in ["BASE_PATH", "CSS_PATH", "LOG_PATH", "LLM_PATH",
                 "RAW_DIR"]:
        path = getattr(check, name)
        monkeypatch.setattr(check, name, tmp_path / path.name)
    monkeypatch.setattr(chart, "SKILLS_PATH", tmp_path / "chart_skills.png")
    monkeypatch.setattr(chart, "SALARY_PATH", tmp_path / "chart_salary.png")
    capsys.readouterr()
    return tmp_path


def test_side_of_matches_truth_for_all_30(lab):
    for job in POSTINGS:
        parts = check.parts_of(check.original(job["id"]))
        for name in job["skills"]:
            assert check.side_of(parts, name)[0] == "필수", job["id"]
        for name in job["preferred"]:
            assert check.side_of(parts, name)[0] == "우대", job["id"]


def test_check_without_llm(lab, capsys):
    check.main()
    lines = capsys.readouterr().out.splitlines()
    assert lines == [
        "로그인 확인(ai_jobs.py): 30번 · 풀림 0번 · raw/ 상세 30건",
        "기준값: jobs_hand.csv 30행(본문이 빈 행 0) / jobs_css.csv 30행",
        "일치 120 · 불일치 0 · 빈칸 0 · LLM 오류 세지 않음(jobs.csv 없음)"]


def test_check_all_right(lab, capsys):
    write_jobs_csv(lab / "jobs.csv", truth_rows())
    check.main()
    out = capsys.readouterr().out
    assert "  맞음 92 · 반대 쪽에 있음 0 · 원문에 없는 이름 0" in out
    assert "  맞음 47 · 반대 쪽에 있음 0 · 원문에 없는 이름 0" in out
    assert "경력 대조(목록 글자 → 최소 연수): 같음 30 · 다름 0" in out
    assert "  통과 23 · 숫자 없음 7" in out
    assert ("표기 통일(skills_alias.csv): 필수 기술 이름 24가지 → 16가지"
            in out)
    assert "  Python: Python 15 · 파이썬 7 · Python3 1 · python 1 → 24" in out
    assert "  사전에 없는 이름: 없음" in out


def test_check_finds_the_two_mistakes(lab, capsys):
    write_jobs_csv(lab / "jobs.csv", with_mistakes(truth_rows()))
    check.main()
    out = capsys.readouterr().out
    assert "  j005 Spark: 반대 쪽에 있음 '(우대) Spark 경험'" in out
    assert "  맞음 92 · 반대 쪽에 있음 1 · 원문에 없는 이름 0" in out
    assert "  j014 이상값: '월 350만 원' → 월 350~350" in out
    assert "  통과 22 · 숫자 없음 7 · 이상값 1" in out


def test_check_finds_names_not_in_the_text(lab, capsys):
    rows = truth_rows()
    rows[0]["필수_기술"] = rows[0]["필수_기술"] + ["Rust"]  # 지어낸 이름
    write_jobs_csv(lab / "jobs.csv", rows)
    check.main()
    out = capsys.readouterr().out
    assert "  j001 Rust: 원문에 없는 이름 ''" in out
    assert "  사전에 없는 이름: Rust" in out


def test_blank_rows_are_counted(lab, capsys):
    hand = pd.read_csv(lab / "jobs_hand.csv", encoding="utf-8-sig")
    hand.loc[17:, "본문"] = ""  # 첫 시도처럼 뒤쪽 본문이 빈 표
    hand.to_csv(lab / "jobs_hand.csv", index=False, encoding="utf-8-sig")
    check.main()
    line = capsys.readouterr().out.splitlines()[1]
    assert line == ("기준값: jobs_hand.csv 30행(본문이 빈 행 13) / "
                    "jobs_css.csv 30행")


def test_chart_counts_only_checked_names(lab, capsys):
    write_jobs_csv(lab / "jobs.csv", with_mistakes(truth_rows()))
    chart.main()
    lines = capsys.readouterr().out.splitlines()
    assert lines == [
        "요구 기술(원문과 같은 쪽만, 이름 통일): 공고 30건",
        "필수 상위 10: SQL 25 · Python 24 · Excel 9 · Airflow 5 · "
        "Spark 4 · Tableau 4 · AWS 3 · Kafka 3 · PyTorch 3 · R 3",
        "우대에만 나오는 기술(필수로 요구한 공고 0건): "
        "GA4 6 · Kubernetes 6 · Looker 3",
        "연봉(검수 통과 22건, 숫자 없음 7건 · 검수에 걸림 1건 제외):",
        "  신입 2,640~4,500만 원(5건) · 1~2년 3,360~5,500만 원(5건) · "
        "3~4년 4,200~7,000만 원(9건) · 5년 이상 6,000~12,000만 원(3건)",
        "저장: chart_skills.png chart_salary.png"]
    assert (lab / "chart_skills.png").stat().st_size > 10_000
    assert (lab / "chart_salary.png").stat().st_size > 10_000


def test_chart_needs_jobs_csv(lab):
    with pytest.raises(SystemExit) as stopped:
        chart.main()
    assert str(stopped.value) == (
        "jobs.csv가 없습니다. ai_jobs.py를 먼저 실행하세요. 키가 없으면 "
        "_output/llm/run1/jobs.csv를 ch09/에 복사합니다.")


def test_alias_file_is_tidy():
    alias = pd.read_csv(check.ALIAS_PATH, encoding="utf-8-sig")
    assert list(alias.columns) == ["표기", "통일"]
    assert not alias["표기"].duplicated().any()
    names = dict(zip(alias["표기"], alias["통일"]))
    for unified in set(alias["통일"]):
        assert names.get(unified) == unified  # 통일 이름은 자기 자신으로
