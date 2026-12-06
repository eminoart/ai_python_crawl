"""login_once.py: 창에서 로그인 → auth.json → requests로 옮겨 상세 받기.

사람 대신 _output/auto_login.py가 로그인 화면의 실습 계정을 읽어
칸을 채운다. 테스트에서는 창 없이(headless) 띄운다.
"""
import json

import pytest
from playwright.sync_api import BrowserType, Page

import collect_jobs
import login_once
from conftest import CH09, load


@pytest.fixture
def robot_login(base, tmp_path, monkeypatch):
    original_launch = BrowserType.launch

    def launch_headless(self, *args, **options):
        return original_launch(self, *args, **{**options,
                                               "headless": True})

    monkeypatch.setattr(BrowserType, "launch", launch_headless)
    monkeypatch.setattr(Page, "goto", Page.goto)  # 끝나면 되돌리게
    load(CH09 / "_output" / "auto_login.py", "auto_login").patch_goto()
    monkeypatch.setattr(login_once, "LOGIN_URL", base + "/jobs/login")
    monkeypatch.setattr(login_once, "AUTH_FILE", tmp_path / "auth.json")
    return login_once


def test_login_once_saves_cookie(robot_login, tmp_path, capsys):
    robot_login.main()
    assert capsys.readouterr().out.splitlines() == [
        "열린 창에서 아이디와 비밀번호를 직접 넣고 로그인하세요.",
        "로그인 상태를 저장했습니다: auth.json"]
    state = json.loads((tmp_path / "auth.json").read_text("utf-8"))
    assert state["origins"] == []
    [cookie] = state["cookies"]
    assert cookie["name"] == "jobs_session"
    assert cookie["path"] == "/jobs/"
    assert cookie["httpOnly"] is True
    assert cookie["expires"] == -1  # 브라우저를 닫으면 사라지는 쿠키


def test_requests_can_use_the_saved_cookie(robot_login, base, tmp_path,
                                           sleeps, monkeypatch, capsys):
    robot_login.main()
    for name, value in [("BASE_URL", base + "/jobs/"),
                        ("AUTH_FILE", tmp_path / "auth.json"),
                        ("PROGRESS_FILE", tmp_path / "progress.json"),
                        ("CSV_PATH", tmp_path / "jobs_hand.csv")]:
        monkeypatch.setattr(collect_jobs, name, value)
    collect_jobs.main()
    out = capsys.readouterr().out
    assert "로그인 확인 30번 · 풀림 0번" in out
