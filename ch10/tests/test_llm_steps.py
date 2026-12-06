"""LLM 단계(regen_schema.py, ai_reactions.py)와 그 검수·차트.

실제 Gemini 대신 litellm을 가짜 응답으로 바꿔 끼운다(RUN_LLM=1일 때만
진짜 호출). 가짜 응답의 반응 값은 물음표 규칙으로 만든 것이라 '정답'이
아니다 — 실제 결과는 _output/llm/에.
"""
import asyncio
import json
import re
from types import SimpleNamespace

import litellm
import pandas as pd
import pytest

from conftest import CH10
from test_collect_check import out

TRAP = CH10 / "tests" / "data" / "trap_schema.json"


def reply(content):
    return litellm.ModelResponse(
        choices=[{"message": {"role": "assistant", "content": content}}],
        usage={"prompt_tokens": 100, "completion_tokens": 10,
               "total_tokens": 110})


def prompt_of(kwargs):
    return " ".join(str(m["content"]) for m in kwargs["messages"])


# ---- regen_schema.py ----

@pytest.fixture
def regen(folder, monkeypatch):
    import regen_schema
    monkeypatch.setattr(regen_schema, "ENV_FILE", folder / "no.env")
    monkeypatch.setattr(regen_schema, "HTML_PATH",
                        folder / "raw" / "list-1.html")
    monkeypatch.setattr(regen_schema, "SCHEMA_PATH",
                        folder / "schema_ai.json")
    monkeypatch.setenv("GEMINI_API_KEY", "fake-key-for-test")
    return regen_schema


def test_regen_without_key(regen, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY")
    with pytest.raises(SystemExit) as stop:
        regen.main()
    assert stop.value.code == "GEMINI_API_KEY가 없습니다. .env를 확인하세요."


def test_regen_saves_schema_and_counts(regen, run, v2, folder,
                                       monkeypatch, capsys):
    run("v1", v2)  # 깨진 날의 목록 1쪽을 raw/에
    out(capsys)
    trap = json.loads(TRAP.read_text("utf-8"))
    sent = []

    async def fake(**kwargs):
        sent.append(prompt_of(kwargs))
        return reply(json.dumps(trap))

    monkeypatch.setattr(litellm, "acompletion", fake)
    regen.main()
    lines = out(capsys)
    assert json.loads((folder / "schema_ai.json").read_text("utf-8")) \
        == trap
    assert "이 쪽에서 뽑힌 항목: 12건 → schema_ai.json" in lines
    assert lines[-1] == ("토큰: 입력 100 / 출력 10 "
                         "(gemini/gemini-3.5-flash-lite)")
    assert len(sent) == 1  # 검증(validate=True)이 건수를 안 봐 한 번에 통과
    assert "count-info" in sent[0] and '"제목"' in sent[0]


def test_regen_reports_quota_error(regen, run, v2, monkeypatch, capsys):
    run("v1", v2)

    async def quota(**kwargs):
        raise litellm.RateLimitError(
            "You exceeded your current quota", llm_provider="gemini",
            model="gemini-3.5-flash-lite")

    monkeypatch.setattr(litellm, "acompletion", quota)
    monkeypatch.setattr(asyncio, "sleep", _no_wait)
    with pytest.raises(SystemExit) as stop:
        regen.main()
    assert str(stop.value.code).startswith("스키마를 만들지 못했습니다:")
    assert "quota" in str(stop.value.code)


async def _no_wait(seconds):
    return None


# ---- ai_reactions.py ----

@pytest.fixture
def reactions(folder, monkeypatch):
    import ai_reactions
    monkeypatch.setattr(ai_reactions, "LLM_PAUSE", 0)
    monkeypatch.setattr(ai_reactions, "ENV_FILE", folder / "no.env")
    monkeypatch.setattr(ai_reactions, "COMMENTS_PATH",
                        folder / "comments.csv")
    monkeypatch.setattr(ai_reactions, "REACTIONS_PATH",
                        folder / "reactions.csv")
    return ai_reactions


def fake_result(success=True, content="[]", status=200, message=""):
    return SimpleNamespace(success=success, extracted_content=content,
                           status_code=status, error_message=message)


BATCH = [{"기사id": "n001", "댓글id": "c001", "글": "좋아요 <정말>"},
         {"기사id": "n001", "댓글id": "c002", "글": "향은 뭐가 있나요?"}]


def test_batch_page_escapes_text(reactions):
    page = reactions.batch_page(BATCH)
    assert page.startswith("raw:<html>")
    assert "<h2>c001</h2><p>좋아요 &lt;정말&gt;</p>" in page


def test_batch_rows(reactions):
    good = json.dumps([{"댓글id": "c001", "반응": "긍정", "error": False}])
    rows = reactions.batch_rows(fake_result(content=good), BATCH)
    assert rows == [
        {"기사id": "n001", "댓글id": "c001", "반응": "긍정", "오류": None},
        {"기사id": "n001", "댓글id": "c002", "반응": None,
         "오류": "AI 결과에 없음"}]
    hidden = json.dumps([{"error": True, "content": "429 quota"}])
    rows = reactions.batch_rows(fake_result(content=hidden), BATCH)
    assert [row["오류"] for row in rows] == ["429 quota", "429 quota"]
    failed = fake_result(False, content=None, status=500, message="boom")
    rows = reactions.batch_rows(failed, BATCH)
    assert rows[0]["오류"] == "500 boom"


def test_reactions_without_key(reactions, monkeypatch, folder, capsys):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    asyncio.run(reactions.main())
    assert out(capsys) == [
        "GEMINI_API_KEY가 없어 LLM 단계를 건너뜁니다.",
        "예제의 실행 결과 파일(_output/llm/)로 검수만 따라 하세요."]
    assert not (folder / "reactions.csv").exists()


def by_question_mark(kwargs):
    """가짜 LLM: 프롬프트 속 댓글마다 물음표면 질문, 아니면 긍정."""
    # 댓글 부분만(뒤의 스키마 설명에도 물음표가 있다)
    text = prompt_of(kwargs).split("</url_content>")[0]
    # Crawl4AI는 HTML을 마크다운으로 바꿔 넘긴다: '## c069 글 ## c068 …'
    pairs = re.findall(r"## (c\d{3}) ([^#]+)", text)
    items = [{"댓글id": cid, "반응": "질문" if "?" in body else "긍정"}
             for cid, body in pairs]
    content = json.dumps(items, ensure_ascii=False)
    return reply(f"<blocks>{content}</blocks>")  # Crawl4AI가 바라는 꼴


@pytest.fixture
def fake_llm(monkeypatch):
    calls = []

    def sync(**kwargs):
        calls.append(kwargs)
        return by_question_mark(kwargs)

    async def coro(**kwargs):
        return sync(**kwargs)

    monkeypatch.setattr(litellm, "completion", sync)
    monkeypatch.setattr(litellm, "acompletion", coro)
    monkeypatch.setenv("GEMINI_API_KEY", "fake-key-for-test")
    return calls


def test_reactions_pipeline(reactions, run, v1, folder, fake_llm, capsys):
    run("v1", v1)
    out(capsys)
    asyncio.run(reactions.main())
    lines = out(capsys)
    assert lines[0] == "LLM: 댓글 55개를 3묶음으로, 0초 간격"  # 테스트는 쉬지 않음
    assert lines[1].startswith("LLM: 55행 → reactions.csv (오류 0건)"
                               " / 호출 3번")
    assert len(fake_llm) == 3
    sent = " ".join(prompt_of(kw) for kw in fake_llm)
    assert "***" not in sent  # 닉네임은 LLM에 가지 않는다
    df = pd.read_csv(folder / "reactions.csv", encoding="utf-8-sig")
    assert list(df.columns) == ["기사id", "댓글id", "반응", "오류"]
    assert (df["반응"] == "질문").sum() == 15


def test_llm_failure_hides_in_success(reactions, run, v1, folder,
                                      monkeypatch, capsys):
    run("v1", v1)

    def broken(**kwargs):
        raise RuntimeError("fake 503: model is experiencing high demand")

    async def abroken(**kwargs):
        broken(**kwargs)

    monkeypatch.setattr(litellm, "completion", broken)
    monkeypatch.setattr(litellm, "acompletion", abroken)
    monkeypatch.setenv("GEMINI_API_KEY", "fake-key-for-test")
    asyncio.run(reactions.main())
    df = pd.read_csv(folder / "reactions.csv", encoding="utf-8-sig")
    assert len(df) == 55 and df["오류"].notna().all()


# ---- check_reactions.py · chart.py ----

@pytest.fixture
def judged(reactions, run, v1, folder, fake_llm, monkeypatch, capsys):
    """가짜 LLM 결과 + 일부러 고친 두 행(검수가 잡는지 보려고)."""
    run("v1", v1)
    asyncio.run(reactions.main())
    path = folder / "reactions.csv"
    df = pd.read_csv(path, encoding="utf-8-sig", dtype=str)
    df.loc[df["댓글id"] == "c068", "반응"] = "부정"  # 물음표 있는 댓글
    df.loc[df["댓글id"] == "c069", "반응"] = "중립"  # 목록 밖 값
    df.to_csv(path, index=False, encoding="utf-8-sig")
    import chart
    import check_reactions
    for module in (check_reactions, chart):
        for name in ["COMMENTS_PATH", "REACTIONS_PATH", "REVIEW_PATH"]:
            if hasattr(module, name):
                path = getattr(module, name)
                monkeypatch.setattr(module, name, folder / path.name)
    monkeypatch.setattr(chart, "NEWS_PATH", folder / "news.csv")
    monkeypatch.setattr(chart, "CHART_PATH", folder / "chart.png")
    out(capsys)
    return check_reactions, chart


def test_reaction_field_sends_rhetorical_rule(reactions):
    """반어 의문은 질문이 아니라 뜻대로(편집장 기본값)."""
    schema = reactions.Reaction.model_json_schema()
    text = schema["properties"]["반응"]["description"]
    assert "답을 구하는 물음만" in text and "반어" in text


def test_check_reactions(judged, folder, capsys):
    check_reactions, _ = judged
    check_reactions.main()
    lines = out(capsys)
    assert lines[0] == "댓글 55개 · LLM 오류 0건 · 목록 밖 값 1건"
    assert lines[1] == "긍정 39 · 부정 1 · 질문 14"
    assert lines[2] == "물음표 대조: 틀림 후보 1건"
    assert lines[3] == "  c068 부정: 채용 공고는 언제 나오나요?"
    assert lines[4] == "표본 5건(원문과 눈으로 대조):"
    assert lines[-2:] == ["사람 확인 1건 → reactions_review.csv",
                          "차트에 쓸 행 54/55개(틀림 후보도 포함)"]
    review = pd.read_csv(folder / "reactions_review.csv",
                         encoding="utf-8-sig", dtype=str)
    assert list(review.columns) == ["기사id", "댓글id", "반응", "글"]
    assert review["댓글id"].tolist() == ["c068"]


def test_review_file_is_rewritten_each_run(judged, folder, capsys):
    check_reactions, _ = judged
    check_reactions.main()
    path = folder / "reactions.csv"
    df = pd.read_csv(path, encoding="utf-8-sig", dtype=str)
    df.loc[df["댓글id"] == "c068", "반응"] = "질문"  # 사람이 고침
    df.to_csv(path, index=False, encoding="utf-8-sig")
    check_reactions.main()
    assert "사람 확인 0건 → reactions_review.csv" in out(capsys)
    review = pd.read_csv(folder / "reactions_review.csv",
                         encoding="utf-8-sig")
    assert review.empty  # 지난 후보가 남지 않음


def test_review_candidates_are_not_verdicts():
    """고정 표본: 반어 의문(부정)과 물음표 없는 질문도 후보로 걸린다."""
    import check_reactions
    df = pd.DataFrame({
        "글": ["이게 최선인가요?", "어디서 파는지 아시는 분",
              "리필 언제 나오나요?", "향이 좋아요"],
        "반응": ["부정", "질문", "질문", "긍정"]})
    candidates = check_reactions.review_candidates(df)
    assert candidates["글"].tolist() == ["이게 최선인가요?",
                                        "어디서 파는지 아시는 분"]
    assert len(check_reactions.valid_reactions(
        df.assign(오류=None))) == 4  # 후보도 차트에는 남는다


def test_na_text_stays_text(judged, folder, capsys):
    check_reactions, _ = judged
    path = folder / "comments.csv"
    df = pd.read_csv(path, encoding="utf-8-sig", dtype=str)
    df.loc[df["댓글id"] == "c069", "글"] = "NA"
    df.to_csv(path, index=False, encoding="utf-8-sig")
    check_reactions.main()
    assert out(capsys)[0].startswith("댓글 55개")


def test_chart(judged, folder, capsys):
    _, chart = judged
    chart.main()
    assert out(capsys) == [
        "기사 20건(새록 언급 10건), 날짜 5일",
        "댓글 반응: 54/55개로 그립니다.",
        "  뺀 행 1건(LLM 오류·목록 밖 값)",
        "저장: chart.png"]
    assert (folder / "chart.png").stat().st_size > 10_000


def test_chart_counts_review_candidates(judged, folder):
    """틀림 후보(c068 부정)도 차트 표에 들어간다."""
    _, chart = judged
    news = pd.read_csv(chart.NEWS_PATH, encoding="utf-8-sig", dtype=str)
    news["브랜드"] = news["브랜드"] == "True"
    shares, totals = chart.read_reactions(news)
    assert totals.sum() == 54


def test_daily_tables(judged):
    _, chart = judged
    news = pd.read_csv(chart.NEWS_PATH, encoding="utf-8-sig", dtype=str)
    news["브랜드"] = news["브랜드"] == "True"
    articles = chart.daily_articles(news)
    assert articles.to_dict() == {
        "전체": {"11-30": 3, "12-01": 4, "12-02": 4, "12-03": 4,
               "12-04": 5},
        "새록 언급": {"11-30": 1, "12-01": 3, "12-02": 2, "12-03": 2,
                  "12-04": 2}}


def test_no_reactions_file_stops_with_message(judged, folder):
    check_reactions, _ = judged
    (folder / "reactions.csv").unlink()
    with pytest.raises(SystemExit) as stop:
        check_reactions.main()
    assert str(stop.value.code).startswith("reactions.csv가 없습니다.")


def out_lines_without_reactions():
    return ["기사 20건(새록 언급 10건), 날짜 5일",
            "reactions.csv가 없어 반응 칸은 비웠습니다. ai_reactions.py를 "
            "먼저 실행하세요(키가 없으면 예제의 실행 결과 파일을 복사).",
            "저장: chart.png"]


def test_chart_without_reactions_draws_left(judged, folder, capsys):
    _, chart = judged
    (folder / "reactions.csv").unlink()
    chart.main()  # 멈추지 않음(종료 코드 0)
    assert out(capsys) == out_lines_without_reactions()
    recorded = (CH10 / "_output" / "chart-noreactions.txt").read_text(
        "utf-8").splitlines()  # 8810 실행 기록과 같은지
    assert recorded[1:-1] == out_lines_without_reactions()
    assert recorded[-1] == "[종료 코드 0]"
    assert (folder / "chart.png").stat().st_size > 10_000


@pytest.mark.llm
def test_real_gemini_one_batch(reactions, run, v1, folder, monkeypatch):
    """실제 Gemini로 댓글 한 묶음(20개). RUN_LLM=1일 때만."""
    run("v1", v1)
    comments = pd.read_csv(folder / "comments.csv", encoding="utf-8-sig")
    comments.head(20).to_csv(folder / "comments.csv", index=False,
                             encoding="utf-8-sig")
    asyncio.run(reactions.main())
    df = pd.read_csv(folder / "reactions.csv", encoding="utf-8-sig")
    assert len(df) == 20


def test_saved_runs_have_no_key():
    for path in (CH10 / "_output").rglob("*"):
        if path.is_file() and path.suffix in {".txt", ".jsonl", ".csv"}:
            text = path.read_text("utf-8", errors="ignore")
            assert "AIza" not in text, path  # Gemini 키 앞머리
            assert not re.search(r"key=[\w-]{10,}", text), path


def test_trap_schema_file_is_labelled():
    trap = json.loads(TRAP.read_text("utf-8"))
    assert "AI 결과 아님" in trap["name"]
