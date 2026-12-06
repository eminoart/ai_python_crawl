"""collect_jobs.py: 첫 시도(조용히 빈 행)와 완성본(로그인 확인·멈춤·이어 받기).

가짜 시계: 요청마다 time.sleep(1)이 시계를 1초 돌린다. 로그인 유지
20초 서버에서 로그인(1000초) → 목록 1001·1002초 → 상세 k번째는
1002+k초. 1020초부터 만료이므로 상세 17건까지 받고 18번째에서 풀린다.
"""
import json

import pandas as pd
import pytest
import requests

import collect_jobs
from conftest import COOKIE_NAME, LOGIN, STEP2, load, log_in


def patch_paths(module, base, tmp_path, monkeypatch):
    monkeypatch.setattr(module, "BASE_URL", base + "/jobs/")
    monkeypatch.setattr(module, "AUTH_FILE", tmp_path / "auth.json")
    monkeypatch.setattr(module, "CSV_PATH", tmp_path / "jobs_hand.csv")
    if hasattr(module, "PROGRESS_FILE"):
        monkeypatch.setattr(module, "PROGRESS_FILE",
                            tmp_path / "progress.json")
    return module


@pytest.fixture
def final(base, tmp_path, monkeypatch):
    return patch_paths(collect_jobs, base, tmp_path, monkeypatch)


@pytest.fixture
def step2(base, tmp_path, monkeypatch):
    module = load(STEP2, "step2_collect")
    return patch_paths(module, base, tmp_path, monkeypatch)


def read_csv(tmp_path):
    return pd.read_csv(tmp_path / "jobs_hand.csv", encoding="utf-8-sig",
                       keep_default_na=False)


@pytest.mark.parametrize("ttl", [20])
def test_first_try_leaves_blank_rows_without_error(step2, base, tmp_path,
                                                   sleeps, capsys):
    log_in(base, tmp_path / "auth.json")
    step2.main()  # 오류 없이 끝난다
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "목록: 2쪽, 공고 30건"
    assert lines[1].startswith("jobs_hand.csv에 30행 저장 (약 ")
    df = read_csv(tmp_path)
    assert len(df) == 30  # 행 수는 맞다
    assert (df["제목"] != "").all()  # 목록 칸도 다 차 있다
    filled = list(df["본문"] != "")
    assert filled == [True] * 17 + [False] * 13  # 어느 행부터 빈다
    assert df["공고번호"][17] == "j013"  # 처음 빈 행
    assert set(df["업종"][17:]) == {""}


@pytest.mark.parametrize("ttl", [20])
def test_final_stops_with_two_lines(final, base, tmp_path, sleeps,
                                    capsys):
    log_in(base, tmp_path / "auth.json")
    with pytest.raises(SystemExit) as stopped:
        final.main()
    assert stopped.value.code == 1
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "목록: 2쪽, 공고 30건"
    assert lines[1] == ("멈춤: 상세 17/30 받음 (login_once.py로 다시 "
                        "로그인한 뒤 돌리면 그다음부터)")
    assert lines[2].startswith("이유: 로그인이 풀림 · ")
    assert lines[2].endswith(
        "/jobs/login?next=/jobs/posting/j013&reason=expired")
    assert lines[3] == "로그인 확인 18번 · 풀림 1번"
    assert not (tmp_path / "jobs_hand.csv").exists()
    rows = json.loads((tmp_path / "progress.json").read_text("utf-8"))
    assert len(rows) == 17 and rows[-1]["공고번호"] == "j014"
    assert all(row["본문"] for row in rows)  # 받은 행은 모두 차 있다


@pytest.mark.parametrize("ttl", [20])
def test_resume_after_logging_in_again(final, base, tmp_path, sleeps,
                                       capsys):
    log_in(base, tmp_path / "auth.json")
    with pytest.raises(SystemExit):
        final.main()
    capsys.readouterr()
    log_in(base, tmp_path / "auth.json")  # login_once.py를 다시
    final.main()
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "이어 받기: 상세 17건을 받은 기록이 있어 그다음부터"
    assert lines[2] == "로그인 확인 13번 · 풀림 0번"
    assert lines[3].startswith("jobs_hand.csv에 30행 저장 (약 ")
    df = read_csv(tmp_path)
    assert list(df["공고번호"]) == [f"j{n:03d}" for n in range(30, 0, -1)]
    assert (df["본문"] != "").all()
    assert not (tmp_path / "progress.json").exists()


def test_full_run_checks_every_detail(final, base, tmp_path, sleeps,
                                      capsys):
    log_in(base, tmp_path / "auth.json")
    final.main()
    lines = capsys.readouterr().out.splitlines()
    assert lines[1] == "로그인 확인 30번 · 풀림 0번"
    assert sleeps == [1] * 32  # 목록 2 + 상세 30, 모두 1초 쉼
    df = read_csv(tmp_path)
    assert len(df) == 30 and (df["본문"] != "").all()
    first = df[df["공고번호"] == "j001"].iloc[0]
    assert first["회사"] == "고래섬데이터"
    assert first["고용형태"] == "정규직"
    assert "파이썬" in first["본문"]


def test_without_auth_file_says_what_to_do(final, capsys):
    with pytest.raises(SystemExit) as stopped:
        final.main()
    assert str(stopped.value) == (
        "auth.json이 없습니다. login_once.py를 먼저 실행하세요.")


def test_server_restart_means_logged_out(final, base, site, tmp_path,
                                         sleeps, capsys):
    log_in(base, tmp_path / "auth.json")
    site.reset()  # 서버를 다시 켠 것과 같다
    with pytest.raises(SystemExit):
        final.main()
    lines = capsys.readouterr().out.splitlines()
    assert lines[1].startswith("멈춤: 상세 0/30 받음")
    assert lines[2].endswith("reason=required")


def test_cookie_with_domain_localhost_is_not_sent(base):
    """auth.json의 domain('localhost')까지 넣으면 쿠키가 가지 않는다."""
    url = base.replace("127.0.0.1", "localhost") + "/jobs/posting/j001"
    with requests.Session() as login:
        login.post(base + "/jobs/login", data=LOGIN, timeout=10)
        token = login.cookies[COOKIE_NAME]
    with requests.Session() as s:
        s.cookies.set(COOKIE_NAME, token, domain="localhost")
        assert "/jobs/login" in s.get(url, timeout=10).url
    with requests.Session() as s:
        s.cookies.set(COOKIE_NAME, token)  # 이 장의 방식: 이름과 값만
        response = s.get(url, timeout=10)
        assert response.url == url
        assert 'class="user"' in response.text
