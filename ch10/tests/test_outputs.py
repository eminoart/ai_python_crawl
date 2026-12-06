"""_output/의 실행 기록이 지금 코드의 출력과 같은지(시각·걸린 초 줄 빼고).

_output/은 실제로 켠 모의 서버(8810)에서 README 순서로 돌린 기록이다.
여기서는 테스트 서버로 같은 순서를 다시 돌려 줄마다 견준다.
"""
import asyncio
import re
import sys

import pytest

from conftest import CH10
from test_collect_check import check_main, out

OUTPUT = CH10 / "_output"
VOLATILE = re.compile(r"약 \d+초|^기준: |^기준 저장: ")


def saved(name):
    """기록 파일의 줄들: 1행($ 명령)과 끝 줄([종료 코드])을 뺀다."""
    lines = (OUTPUT / name).read_text("utf-8").splitlines()
    assert lines[0].startswith("$ ") and lines[-1].startswith("[종료 코드")
    return lines[1:-1], int(lines[-1].split()[-1].rstrip("]"))


def same(name, lines, code=0):
    expected, saved_code = saved(name)
    assert saved_code == code
    keep = [line for line in expected if not VOLATILE.search(line)]
    assert [line for line in lines if not VOLATILE.search(line)] == keep


@pytest.fixture
def story(run, v1, v2, check, capsys):
    """README 순서: 어제(v1) 수집·검사 → 오늘(v2) 같은 코드 → ..."""
    def step(name, collector, base):
        run(collector, base)
        same(f"collect_news{name}.txt", out(capsys))
    return step


def test_story_outputs(story, v1, v2, check, capsys):
    story("-v1", "v1", v1)
    code = check_main(check)
    same("check-baseline.txt", out(capsys), code)
    story("-v2-broken", "v1", v2)
    code = check_main(check)
    same("check-broken.txt", out(capsys), code)
    story("-selectors-only", "selectors", v2)
    code = check_main(check)
    same("check-selectors-only.txt", out(capsys), code)
    story("", "final", v2)
    code = check_main(check)
    same("check-fixed.txt", out(capsys), code)


@pytest.mark.parametrize("layout", ["v1", "v2"])
def test_three_selectors_outputs(layout, request, monkeypatch, capsys):
    import three_selectors
    base = request.getfixturevalue(layout)
    monkeypatch.setattr(sys, "argv", ["three_selectors.py", "--base-url",
                                      base])
    three_selectors.main()
    same(f"three_selectors-{layout}.txt", out(capsys))


def test_ai_news_and_trap_outputs(run, v1, v2, check, folder, monkeypatch,
                                  capsys):
    import ai_news
    monkeypatch.setattr(ai_news, "PAUSE", 0)
    monkeypatch.setattr(ai_news, "CSS_PATH", folder / "news_css.csv")
    monkeypatch.setattr(ai_news, "LOG_PATH", folder / "news_css_log.json")
    run("v1", v1)
    check_main(check)
    run("final", v2)
    out(capsys)
    for args, name in [([], "ai_news.txt")]:
        monkeypatch.setattr(sys, "argv",
                            ["ai_news.py", *args, "--base-url", v2])
        asyncio.run(ai_news.main())
        same(name, out(capsys))
    code = check_main(check, "--news", str(folder / "news_css.csv"))
    same("check-css.txt", out(capsys), code)
    trap = CH10 / "tests" / "data" / "trap_schema.json"
    monkeypatch.setattr(sys, "argv",
                        ["ai_news.py", str(trap), "--base-url", v2])
    asyncio.run(ai_news.main())
    code = check_main(check, "--news", str(folder / "news_css.csv"))
    lines = out(capsys)
    text = (OUTPUT / "trap-demo-not-ai.txt").read_text("utf-8")
    recorded = [line for line in text.splitlines()
                if not line.startswith(("$ ", "[종료"))]
    keep = [line for line in recorded if not VOLATILE.search(line)]
    assert [line for line in lines if not VOLATILE.search(line)] == keep
    assert code == 1


def test_no_key_outputs(folder, monkeypatch, capsys):
    import ai_reactions
    import regen_schema
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setattr(ai_reactions, "ENV_FILE", folder / "no.env")
    monkeypatch.setattr(regen_schema, "ENV_FILE", folder / "no.env")
    asyncio.run(ai_reactions.main())
    same("ai_reactions-nokey.txt", out(capsys))
    with pytest.raises(SystemExit) as stop:
        regen_schema.main()
    expected, code = saved("regen_schema-nokey.txt")
    assert [stop.value.code] == expected and code == 1


def test_check_first_output(check, capsys):
    assert check_main(check) == 2
    expected, code = saved("error-check-first.txt")
    assert capsys.readouterr().err.splitlines() == expected and code == 2


def test_check_first_broken_output(run, v2, check, capsys):
    run("v1", v2)
    out(capsys)
    code = check_main(check)
    same("check-first-broken.txt", out(capsys), code)


def test_set_baseline_output(run, v1, v2, check, capsys):
    run("v1", v1)
    check_main(check)  # 첫 기준(어제)
    run("final", v2)
    out(capsys)
    code = check_main(check, "--set-baseline")
    same("check-set-baseline.txt", out(capsys), code)
