"""_output/의 기록이 지금 코드의 출력과 같은지(시각·걸린 초 줄 빼고).

_output/은 실제로 켠 모의 서버(8831)에서 「구독 없이 따라 하는 길」
순서로 돌린 기록이다. 여기서는 테스트 서버로 같은 순서를 다시 돌린다.
"""
import re
import shutil
import subprocess
import sys

import pytest

from conftest import CH11, DATA

OUTPUT = CH11 / "_output"
VOLATILE = re.compile(r"약 \d+초|^기준: ")
SCRIPTS = ".claude/skills/news-collector/scripts"
PROPOSAL = "proposals/2026-12-06"


def saved(name):
    """기록 파일의 (명령, 줄들, 종료 코드)."""
    lines = (OUTPUT / name).read_text("utf-8").splitlines()
    assert lines[0].startswith("$ ") and lines[-1].startswith("[종료 코드")
    return lines[0][2:], lines[1:-1], int(lines[-1].split()[-1][:-1])


def replay(name, run, base, capsys):
    """기록의 명령을 다시 돌려 출력·종료 코드가 같은지 본다."""
    command, expected, code = saved(name)
    words = command.split()
    assert words[0] == "python" and words[1].startswith(SCRIPTS)
    script = words[1].rsplit("/", 1)[1].removesuffix(".py")
    assert run(script, base, *words[2:]) == code
    captured = capsys.readouterr()
    lines = captured.out.splitlines() + captured.err.splitlines()
    keep = [line for line in expected if not VOLATILE.search(line)]
    assert [line for line in lines if not VOLATILE.search(line)] == keep


def test_no_subscription_path(run, v1, v2, project, scripts, capsys,
                              monkeypatch):
    monkeypatch.setenv("COLUMNS", "80")  # --help 줄바꿈 폭
    for name in ["collect-help.txt", "check-help.txt",
                 "set-baseline-help.txt", "error-check-first.txt",
                 "error-selectors-without-out.txt"]:
        replay(name, run, None, capsys)
    replay("collect-v1.txt", run, v1, capsys)
    replay("check-baseline.txt", run, None, capsys)
    replay("collect-v2-broken.txt", run, v2, capsys)
    replay("check-broken.txt", run, None, capsys)
    replay("set-baseline-broken.txt", run, None, capsys)  # 거부
    (project / PROPOSAL).mkdir(parents=True)
    shutil.copy(DATA / "selectors-v2-human.json",
                project / PROPOSAL / "selectors.json")
    replay("collect-proposal.txt", run, v2, capsys)
    replay("check-proposal.txt", run, None, capsys)
    shutil.copy(project / PROPOSAL / "selectors.json", scripts)
    replay("collect-approved.txt", run, v2, capsys)
    replay("check-approved.txt", run, None, capsys)
    replay("set-baseline-approved.txt", run, None, capsys)


def test_trap_outputs(run, v1, v2, project, capsys):
    run("collect", v1)
    run("check")
    folder = project / "proposals" / "trap-not-ai"
    folder.mkdir(parents=True)
    shutil.copy(DATA / "selectors-v2-trap-not-ai.json",
                folder / "selectors.json")
    capsys.readouterr()
    replay("trap-collect-not-ai.txt", run, v2, capsys)
    replay("trap-check-not-ai.txt", run, None, capsys)


@pytest.mark.parametrize("name", ["proposal-selectors-json.txt"])
def test_human_proposal_is_test_data(name):
    text = (OUTPUT / name).read_text("utf-8").split("\n", 1)[1]
    assert text == (DATA / "selectors-v2-human.json").read_text("utf-8")


def test_outputs_have_no_secrets():
    for path in OUTPUT.rglob("*"):
        if path.is_file() and path.suffix in {".txt", ".md", ".json",
                                              ".jsonl"}:
            text = path.read_text("utf-8")
            assert "sk-ant" not in text and "GEMINI_API_KEY=" not in text
            assert not re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", text), path


ACCOUNT = ["rate_limit_event", "utilization", "overageStatus",
           "out_of_credits", "resetsAt", "memory_paths\":{\"auto\":\"/"]
ABSOLUTE = re.compile(r"(?<![\w.<])/(root|tmp|home|Users)/|[A-Z]:\\Users")


def test_outputs_have_no_account_or_paths():
    """계정 사용량 줄과 가리지 않은 실제 경로가 없는지(agent.jsonl도)."""
    for path in OUTPUT.rglob("*"):
        if path.is_file() and path.suffix in {".txt", ".md", ".jsonl"}:
            text = path.read_text("utf-8")
            for word in ACCOUNT:
                assert word not in text, (path, word)
            assert not ABSOLUTE.search(text), path


@pytest.mark.parametrize("run_name", [
    "run0", "run1", *(f"earlier/round2/run{n}" for n in range(4))])
def test_transcript_matches_jsonl(run_name):
    folder = OUTPUT / "agent" / run_name
    made = subprocess.run(
        [sys.executable, str(OUTPUT / "agent" / "transcript.py"),
         str(folder / "agent.jsonl")],
        capture_output=True, text=True, encoding="utf-8", check=True)
    assert made.stdout == (folder / "transcript.txt").read_text("utf-8")
