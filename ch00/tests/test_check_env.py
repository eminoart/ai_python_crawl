import sys
from pathlib import Path

import pytest

import check_env


def test_check_python_prints_version(capsys):
    check_env.check_python()
    out = capsys.readouterr().out
    assert "파이썬 버전: " + sys.version.split()[0] in out
    assert sys.executable in out


def test_check_python_warns_other_version(monkeypatch, capsys):
    monkeypatch.setattr(check_env.sys, "version_info", (3, 12, 0))
    check_env.check_python()
    assert "3.13에서 확인" in capsys.readouterr().out


def test_check_packages_lists_all(capsys):
    check_env.check_packages()
    out = capsys.readouterr().out
    for name in check_env.PACKAGES:
        assert name in out


def test_requirements_match_packages():
    # requirements.txt와 점검 목록이 어긋나지 않게
    path = Path(__file__).parent.parent / "requirements.txt"
    lines = path.read_text(encoding="utf-8").splitlines()
    names = [line.split("==")[0] for line in lines if "==" in line]
    assert names == check_env.PACKAGES


def test_check_site_local(monkeypatch, capsys, local_site):
    monkeypatch.setattr(check_env, "PRACTICE_URL", local_site)
    check_env.check_site()
    assert "연습 사이트 응답: 200" in capsys.readouterr().out


@pytest.mark.browser
def test_check_browser_local(monkeypatch, capsys, local_site):
    monkeypatch.setattr(check_env, "PRACTICE_URL", local_site)
    check_env.check_browser()
    assert "브라우저 창 제목: 로컬 연습" in capsys.readouterr().out


@pytest.mark.network
def test_check_site_real(capsys):
    check_env.check_site()
    assert "연습 사이트 응답: 200" in capsys.readouterr().out


@pytest.mark.network
@pytest.mark.browser
def test_main_real(capsys):
    check_env.main()
    out = capsys.readouterr().out
    assert "브라우저 창 제목: 크롤링 연습사이트 01" in out
    assert out.rstrip().endswith("작업대 준비 끝")
