"""실전 상자(공공데이터포털)와 책에 싣는 코드의 모양·비밀값."""
import os
import re
import subprocess
import sys
import unicodedata

import pytest

import public_api
from conftest import CH09, stub_server

BOOK_FILES = ["login_once.py", "collect_jobs.py", "ai_jobs.py",
              "check.py", "chart.py", "public_api.py",
              "_steps/02-no-check/collect_jobs.py"]
SECRET = "test-key-should-never-be-printed"

# 2026-12-05 실제 응답(틀린 키, 상태 코드 403)의 본문 그대로
KEY_ERROR = """<?xml version="1.0" encoding="UTF-8"?>
<OpenAPI_ServiceResponse>
<cmmMsgHeader>
  <errMsg>SERVICE_KEY_IS_NOT_REGISTERED_ERROR</errMsg>
  <returnAuthMsg>등록되지 않은 서비스키</returnAuthMsg>
  <returnReasonCode>30</returnReasonCode>
</cmmMsgHeader>
</OpenAPI_ServiceResponse>
"""
# 정상 응답의 모양만 흉내 낸 가짜(칸 이름은 실제 응답으로 확인 전)
NORMAL = """<?xml version="1.0" encoding="UTF-8"?>
<response><header><resultCode>000</resultCode><resultMsg>OK</resultMsg>
</header><body><items>
<item><aptNm>가나아파트</aptNm><dealAmount>95,000</dealAmount></item>
<item><aptNm>다라아파트</aptNm><dealAmount>120,500</dealAmount></item>
</items><numOfRows>100</numOfRows><pageNo>1</pageNo>
<totalCount>2</totalCount></body></response>
"""


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setattr(public_api, "ENV_FILE", tmp_path / ".env")
    monkeypatch.setenv("DATA_GO_KR_KEY", SECRET)
    return public_api


def test_without_key_stops(api, monkeypatch):
    monkeypatch.delenv("DATA_GO_KR_KEY")
    with pytest.raises(SystemExit) as stopped:
        api.main()
    assert str(stopped.value) == (
        "DATA_GO_KR_KEY가 없습니다. ch09/.env를 보세요.")


def test_key_error_comes_in_the_body(api, monkeypatch, capsys):
    with stub_server(403, KEY_ERROR) as (url, seen):
        monkeypatch.setattr(api, "API_URL", url + "/getRTMS")
        with pytest.raises(SystemExit) as stopped:
            api.main()
    assert stopped.value.code == 1
    out = capsys.readouterr().out
    assert out.splitlines() == ["상태 코드: 403",
                                "결과 코드: 30 등록되지 않은 서비스키"]
    assert SECRET in seen[0]  # 키는 serviceKey로 보내되
    assert SECRET not in out  # 화면에는 찍지 않는다
    assert "LAWD_CD=11110" in seen[0] and "DEAL_YMD=202609" in seen[0]


def test_normal_shape(api, monkeypatch, capsys):
    with stub_server(200, NORMAL) as (url, seen):
        monkeypatch.setattr(api, "API_URL", url + "/getRTMS")
        api.main()
    lines = capsys.readouterr().out.splitlines()
    assert lines[:4] == ["상태 코드: 200", "결과 코드: 000 OK",
                         "202609 거래 2건 중 2건", "칸: aptNm, dealAmount"]
    assert "가나아파트" in lines[5]


def test_connection_error_hides_the_url(api, monkeypatch, capsys):
    monkeypatch.setattr(api, "API_URL", "http://127.0.0.1:9/getRTMS")
    with pytest.raises(SystemExit) as stopped:
        api.main()
    assert str(stopped.value) == "요청 실패: ConnectionError"
    assert SECRET not in capsys.readouterr().out


@pytest.mark.network
def test_real_api_with_wrong_key(tmp_path):
    env = dict(os.environ, DATA_GO_KR_KEY="0000-wrong-key-for-test")
    for _ in range(3):  # 검증 환경에서 가끔 ReadTimeout이 났다
        result = subprocess.run(
            [sys.executable, str(CH09 / "public_api.py")],
            capture_output=True, text=True, env=env, cwd=tmp_path,
            timeout=60)
        if "요청 실패" not in result.stderr:
            break
    else:
        pytest.skip("공공데이터포털에 닿지 않음: " + result.stderr.strip())
    assert result.returncode == 1
    assert result.stdout.splitlines()[-1] == (
        "결과 코드: 30 등록되지 않은 서비스키")


@pytest.mark.parametrize("name", BOOK_FILES)
def test_lines_fit_the_page(name):
    for number, line in enumerate(
            (CH09 / name).read_text(encoding="utf-8").splitlines(), 1):
        width = sum(2 if unicodedata.east_asian_width(c) in "WF" else 1
                    for c in line)
        assert len(line) <= 80, f"{name}:{number}"
        assert width <= 90, f"{name}:{number}"


def test_no_credentials_anywhere_in_ch09():
    from mock_server.jobs import pages
    for path in CH09.rglob("*"):
        if not path.is_file() or path.suffix not in {
                ".py", ".md", ".csv", ".txt", ".json", ".example"}:
            continue
        if "tests" in path.parts:  # 테스트는 모의 서버 코드에서 읽는다
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        assert pages.DEMO_PASSWORD not in text, path
        # 키 값이 붙은 주소가 남지 않았는지(설명 글의 `serviceKey=…`는 됨)
        assert not re.search(r"serviceKey=[\w%]", text), path


def test_secrets_are_ignored_by_git():
    ignored = (CH09 / ".gitignore").read_text(encoding="utf-8").split()
    for name in [".env", "auth.json", "/progress.json", "/raw/",
                 "/jobs_hand.csv", "/jobs.csv"]:
        assert name in ignored
    example = (CH09 / ".env.example").read_text(encoding="utf-8")
    assert "GEMINI_API_KEY=\n" in example
    assert "DATA_GO_KR_KEY=\n" in example
    assert "PASSWORD" not in example.upper()


def test_login_once_has_no_credentials():
    code = (CH09 / "login_once.py").read_text(encoding="utf-8")
    assert "fill(" not in code  # 칸은 사람이 채운다
    assert "headless=False" in code
