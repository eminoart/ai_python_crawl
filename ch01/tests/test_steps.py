"""단계 파일(_steps)과 완성본이 본문 순서대로 이어지는지 확인한다.

독자는 ch01/fetch.py 한 파일을 7·8·9단계에서 키운다. 단계마다 본문은
'함수를 통째로 더하거나 바꾸는' 블록만 싣으므로, 그 밖의 부분은
앞 단계와 글자까지 같아야 한다.
"""
import ast
import importlib.util
import sys
from pathlib import Path

import pytest

CH01 = Path(__file__).parent.parent
STEP07 = CH01 / "_steps" / "07-fetch-one" / "fetch.py"
STEP08 = CH01 / "_steps" / "08-judge" / "fetch.py"
FINAL = CH01 / "fetch.py"


def parts(path):
    """맨 위 문장을 (이름, 소스) 목록으로. 함수가 아니면 이름은 소스."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    result = []
    for node in tree.body:
        source = ast.unparse(node)
        name = node.name if isinstance(node, ast.FunctionDef) else source
        result.append((name, source))
    return result


def function_names(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return [node.name for node in tree.body
            if isinstance(node, ast.FunctionDef)]


def without(path, skip):
    return [part for part in parts(path) if part[0] not in skip]


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_function_order():
    assert function_names(STEP07) == ["fetch", "main"]
    assert function_names(STEP08) == ["fetch", "judge", "main"]
    assert function_names(FINAL) == [
        "fetch", "judge", "read_urls", "code_chain",
        "print_row", "print_summary", "main",
    ]
    main_guard = "if __name__ == '__main__':\n    main()"
    for path in [STEP07, STEP08, FINAL]:
        assert parts(path)[-1][0] == main_guard


def test_step08_changes_only_fetch_judge_main():
    # 8단계: fetch를 바꾸고 judge를 더하고 main을 바꾼다
    changed = {"fetch", "judge", "main"}
    assert without(STEP07, changed) == without(STEP08, changed)


def test_final_keeps_fetch_and_judge_from_step08():
    step = dict(parts(STEP08))
    final = dict(parts(FINAL))
    for name in ["fetch", "judge"]:
        assert step[name] == final[name]


def test_final_changes_only_header_new_functions_main():
    # 9단계: 파일 맨 위(import·상수)를 바꾸고 함수 넷을 더하고 main을 바꾼다
    step = [p for p in parts(STEP08)
            if p[0] in {"fetch", "judge"} or p[0].startswith("if ")]
    final = [p for p in parts(FINAL)
             if p[0] in {"fetch", "judge"} or p[0].startswith("if ")]
    assert step == final
    assert parts(STEP08)[0] == parts(FINAL)[0]  # 모듈 설명 같음


def test_step07_main(monkeypatch, capsys, local_server):
    step = load(STEP07, "fetch_step07")
    monkeypatch.setattr(sys, "argv", ["fetch.py", local_server + "/moved"])
    step.main()
    out = capsys.readouterr().out
    assert out == (f"상태 코드: [301, 200]\n"
                   f"도착 주소: {local_server}/ok\n")


@pytest.mark.parametrize("path, verdict", [
    ("/moved", "이동함"),
    ("/429", "너무 많이 요청함"),
    ("/loop", "거부·없음"),
])
def test_step08_main(monkeypatch, capsys, local_server, path, verdict):
    step = load(STEP08, "fetch_step08")
    monkeypatch.setattr(sys, "argv", ["fetch.py", local_server + path])
    step.main()
    assert f"판정: {verdict}\n" in capsys.readouterr().out


def test_step08_bad_url(monkeypatch, capsys):
    step = load(STEP08, "fetch_step08")
    monkeypatch.setattr(sys, "argv", ["fetch.py", "www.example.com/page"])
    step.main()
    out = capsys.readouterr().out
    assert out.startswith("상태 코드: bad-url\n")
    assert out.endswith("판정: 거부·없음\n")


@pytest.mark.parametrize("path, name", [
    (STEP07, "fetch_step07"), (STEP08, "fetch_step08"),
])
def test_steps_without_argument_print_usage(monkeypatch, capsys,
                                            path, name):
    step = load(path, name)
    monkeypatch.setattr(sys, "argv", ["fetch.py"])
    with pytest.raises(SystemExit) as exit_info:
        step.main()
    assert exit_info.value.code == 1
    assert capsys.readouterr().out == "사용법: python ch01/fetch.py <주소>\n"
