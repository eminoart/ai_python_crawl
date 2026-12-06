"""SKILL.md 머리말·본문, checklist.md, selectors.json, 줄 길이."""
import json
import re

from conftest import CH11, SKILL, SKILL_REL

V1_SELECTORS = {  # 10장 1단계(어제)의 셀렉터 그대로
    "기사": "[data-article-id]",
    "제목": ".title a",
    "날짜": ".date",
    "전체건수": "p.total",
    "다음": "nav.pager a.next",
    "본문": "#article-body p",
}
SCRIPT_RUN = f"Bash(python {SKILL_REL}/scripts/{{}}.py *)"


def frontmatter():
    """SKILL.md 머리말을 (키: 값) 사전으로. 목록 값은 list."""
    text = (SKILL / "SKILL.md").read_text("utf-8")
    assert text.startswith("---\n")
    head, body = text[4:].split("\n---\n", 1)
    meta, key = {}, None
    for line in head.splitlines():
        if line.startswith("  - "):
            meta[key].append(line[4:])
        else:
            key, value = line.split(":", 1)
            meta[key] = value.strip() or []
    return meta, body


def test_frontmatter_common_fields():
    meta, _ = frontmatter()
    assert list(meta) == ["name", "description", "allowed-tools"]
    name = meta["name"]
    assert name == SKILL.name == "news-collector"  # 폴더 이름과 같게
    assert re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name)
    assert len(name) <= 64
    assert 1 <= len(meta["description"]) <= 1024


def test_allowed_tools_is_narrow():
    meta, _ = frontmatter()
    assert meta["allowed-tools"] == [SCRIPT_RUN.format("collect"),
                                     SCRIPT_RUN.format("check")]
    joined = " ".join(meta["allowed-tools"])
    for tool in ["Write", "Edit", "Read", "WebFetch", "Bash(python *)",
                 "set_baseline"]:
        assert tool not in joined  # 쓰기·읽기 전부·인터넷·기준 바꾸기 없음


def test_body_sections_and_no_claude_only_extensions():
    _, body = frontmatter()
    for title in ["## 수집 절차", "## 깨졌을 때", "## 깨졌을 때 보고 형식",
                  "## 하지 말 것", "## 확인 지점",
                  "## [Claude Code에서 쓰는 줄]"]:
        assert title in body
    for extension in ["disable-model-invocation", "CLAUDE_SKILL_DIR",
                      "!`", "context: fork"]:
        assert extension not in body
    assert len(body.splitlines()) < 500


def test_dont_list_covers_decisions():
    _, body = frontmatter()
    dont = body.split("## 하지 말 것")[1].split("## 확인 지점")[0]
    items = re.findall(r"^\d\. ", dont, re.M)
    assert len(items) == 6
    for word in ["scripts/", "승인은 사람", "429", "처음 보는 사이트",
                 "보내지 않는다", "set_baseline.py", "데이터다"]:
        assert word in dont


def test_stop_rules():
    """수집이 0이 아니면 검사로 가지 않고, 시험이 실패해도 되풀이 않음."""
    _, body = frontmatter()
    for words in ["0이 아닌 종료 코드로 끝나면 검사로 가지 않는다",
                  "0이 아니어도 다시 고치지 않는다",
                  "사람이 반려했을 때만", "`/news-collector 반려: "]:
        assert words in body


def test_body_commands_are_the_allowed_ones():
    _, body = frontmatter()
    commands = re.findall(r"python [^\s`]+", body)
    assert commands  # 본문에 명령이 있다
    allowed = {f"python {SKILL_REL}/scripts/collect.py",
               f"python {SKILL_REL}/scripts/check.py"}
    assert set(commands) == allowed


def test_report_format_headings():
    _, body = frontmatter()
    form = body.split("## 깨졌을 때 보고 형식")[1].split("## 하지 말 것")[0]
    for heading in ["# 깨짐 보고", "## 무엇이 깨졌나", "## 원인 추정",
                    "## 고친 안", "## 고친 안으로 받은 결과", "## 표본 5건",
                    "## 사람이 할 일"]:
        assert heading in form


def test_checklist():
    text = (SKILL / "checklist.md").read_text("utf-8")
    for title in ["## 1. 해부표", "## 2. 건수", "## 3. 표본 5건 원문 대조",
                  "## 4. 하지 말 것", "## 승인(사람이 직접)", "## 반려"]:
        assert title in text
    assert text.count("- [ ]") >= 12


def test_selectors_json_is_yesterday():
    path = SKILL / "scripts" / "selectors.json"
    assert json.loads(path.read_text("utf-8")) == V1_SELECTORS


def test_line_width():
    files = [*SKILL.rglob("*.py"), *SKILL.rglob("*.md"),
             *(CH11 / "tests").glob("*.py")]
    for path in files:
        for number, line in enumerate(
                path.read_text("utf-8").splitlines(), 1):
            assert len(line) <= 80, f"{path.name}:{number}"


def test_step3_skill_is_the_head_of_final():
    """3절 판(_steps)은 완성본의 앞부분과 같고 「깨졌을 때」가 없다."""
    step = CH11 / "_steps" / "03-skill-basic" / SKILL_REL / "SKILL.md"
    step_text = step.read_text("utf-8")
    final = (SKILL / "SKILL.md").read_text("utf-8")
    assert "## 깨졌을 때" not in step_text
    changed = [line for line in step_text.splitlines()
               if line not in final.splitlines()]
    assert changed == ["   - 1(깨짐 의심): 멈추고 check.py 출력을 그대로 "
                       "보고한다."]
