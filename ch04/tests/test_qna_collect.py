"""qna_collect.py와 목록만 받는 단계(_steps/04-questions-only)."""
import json
import re

import pytest

import qna_collect
from conftest import QUESTIONS_ONLY, SITE_DIR, load, output_lines, run_main

HANGUL = re.compile("[가-힣]")


@pytest.fixture
def questions_only():
    return load(QUESTIONS_ONLY, "questions_only")


def point_to(monkeypatch, module, site, json_path):
    monkeypatch.setattr(module, "API_URL", site + "/05/api/")
    monkeypatch.setattr(module, "JSON_PATH", json_path)
    monkeypatch.setattr(module, "PAUSE", 0)


def test_collect_joins_answers(site, tmp_path, monkeypatch):
    json_path = tmp_path / "qna.json"
    point_to(monkeypatch, qna_collect, site, json_path)
    lines = run_main(qna_collect)
    expected = output_lines("qna_collect.txt")
    # 걸린 시간 줄만 다르다(테스트는 PAUSE = 0)
    assert lines[13] == "요청 13번, 약 0초"
    assert expected[13] == "요청 13번, 약 13초"
    assert lines[:13] + lines[14:] == expected[:13] + expected[14:]

    text = json_path.read_text(encoding="utf-8")
    assert "\\u" not in text and HANGUL.search(text)  # 한글 그대로
    assert text.startswith("[\n  {\n")  # indent=2
    rows = json.loads(text)
    assert len(rows) == 12
    for row in rows:
        assert list(row) == qna_collect.FIELDS + ["answers"]
        assert len(row["answers"]) == row["answer_count"]
    assert sum(len(row["answers"]) for row in rows) == 15
    empty = [row["id"] for row in rows if row["answers"] == []]
    assert empty == ["q05", "q11"]
    assert "internal_id" not in text and "staff_memo" not in text


def test_report_finds_count_mismatch(capsys):
    rows = [{"id": "q01", "answer_count": 2, "answers": [{}]},
            {"id": "q02", "answer_count": 0, "answers": []}]
    qna_collect.print_report(rows, 2.4)
    assert capsys.readouterr().out.splitlines() == [
        "요청 3번, 약 2초",
        "질문 2건, 답변 1건",
        "답변 수가 목록과 다른 질문: ['q01']",
    ]


def test_questions_only_saves_escaped_hangul(site, tmp_path, monkeypatch,
                                             questions_only):
    json_path = tmp_path / "qna.json"
    point_to(monkeypatch, questions_only, site, json_path)
    lines = run_main(questions_only)
    assert lines == output_lines("step04-questions-only.txt")
    text = json_path.read_text(encoding="utf-8")
    assert not HANGUL.search(text)  # ensure_ascii 기본값: 한글이 \uXXXX
    assert "\\uc9c0\\ud558" in text  # '지하'
    assert text.isascii()
    # 그래도 올바른 JSON이라 읽으면 한글로 돌아온다
    saved = json.loads(text)
    source = json.loads((SITE_DIR / "05" / "api" / "questions.json")
                        .read_text(encoding="utf-8"))
    assert saved == source["questions"]


def test_saved_head_outputs_match(site, tmp_path, monkeypatch,
                                  questions_only):
    """_output의 파일 머리 부분이 지금 코드가 쓰는 파일과 같은지."""
    for module, name in [(questions_only, "step04-qna-head.txt"),
                         (qna_collect, "qna-head.txt")]:
        json_path = tmp_path / (name + ".json")
        point_to(monkeypatch, module, site, json_path)
        run_main(module)
        head = output_lines(name)
        written = json_path.read_text(encoding="utf-8").splitlines()
        assert written[:len(head)] == head
