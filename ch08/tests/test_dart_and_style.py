"""실전 상자(OpenDART)와 책에 싣는 코드의 모양."""
import os
import subprocess
import sys
import unicodedata

import pytest

import dart_list
from conftest import CH08

BOOK_FILES = ["first_try.py", "collect_quotes.py", "collect_async.py",
              "openapi_quotes.py",
              "dart_list.py", "ai_disclosures.py", "check.py", "chart.py",
              "_steps/01-no-delay/first_try.py",
              "_steps/03-pause/first_try.py"]


def test_dart_without_key_stops(tmp_path, monkeypatch):
    monkeypatch.setattr(dart_list, "ENV_FILE", tmp_path / ".env")
    monkeypatch.delenv("DART_API_KEY", raising=False)
    with pytest.raises(SystemExit) as stopped:
        dart_list.main()
    assert "DART_API_KEY가 없습니다" in str(stopped.value)


@pytest.mark.network
def test_dart_wrong_key_is_200_with_error_status(tmp_path):
    # 실제 키 없이: 상태 코드 200인데 본문 status가 010
    env = dict(os.environ, DART_API_KEY="0" * 40)
    result = subprocess.run(
        [sys.executable, str(CH08 / "dart_list.py")],
        capture_output=True, text=True, env=env, cwd=tmp_path,
        timeout=60)
    assert result.returncode == 1
    assert result.stdout.splitlines() == [
        "상태 코드: 200", "본문 status: 010 등록되지 않은 인증키입니다."]


@pytest.mark.parametrize("name", BOOK_FILES)
def test_lines_fit_the_page(name):
    for number, line in enumerate(
            (CH08 / name).read_text(encoding="utf-8").splitlines(), 1):
        width = sum(2 if unicodedata.east_asian_width(c) in "WF" else 1
                    for c in line)
        assert len(line) <= 80, f"{name}:{number}"
        assert width <= 90, f"{name}:{number}"


@pytest.mark.parametrize("name", BOOK_FILES)
def test_no_real_keys_in_code(name):
    text = (CH08 / name).read_text(encoding="utf-8")
    assert "demo-key" not in text
    assert "crtfc_key=" not in text
