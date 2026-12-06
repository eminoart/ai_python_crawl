"""ai_jobs.py: 로그인 상태(storage_state)로 받기, 로그인 확인, LLM 단계.

Crawl4AI는 진짜로 돌린다(Playwright Chromium). 서버는 요청 제한을
넉넉히 두고, 상세 요청 하나에 가짜 시계를 1초 돌린다(roomy_base).
로그인 유지 20초면 상세 19건까지 받고 20번째(j011)에서 풀린다.
LLM은 Crawl4AI가 부르는 함수를 가짜로 바꿔 Gemini를 부르지 않는다.
"""
import asyncio
import json
import os
from types import SimpleNamespace

import crawl4ai.utils
import pandas as pd
import pytest
from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig

import ai_jobs
from conftest import CH09, LOGIN, log_in, save_raw, truth_rows

REAL_KEY = os.environ.get("GEMINI_API_KEY")  # RUN_LLM=1일 때만 씀
PATHS = ["AUTH_FILE", "RAW_DIR", "CSS_PATH", "LOG_PATH", "LLM_PATH",
         "ENV_FILE"]


@pytest.fixture
def ai(roomy_base, tmp_path, monkeypatch):
    monkeypatch.setattr(ai_jobs, "BASE_URL", roomy_base + "/jobs/")
    for name in PATHS:
        path = getattr(ai_jobs, name)
        monkeypatch.setattr(ai_jobs, name, tmp_path / path.name)
    monkeypatch.setattr(ai_jobs, "PAUSE", 0)
    monkeypatch.setattr(ai_jobs, "LLM_PAUSE", 0)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    return ai_jobs


def test_logged_in_run_checks_every_detail(ai, roomy_base, tmp_path,
                                           capsys):
    log_in(roomy_base, tmp_path / "auth.json")
    asyncio.run(ai.main())
    lines = capsys.readouterr().out.splitlines()
    assert lines[0].startswith("CSS 스키마: 30행 → jobs_css.csv "
                               "(오류 0건) / 호출 2번, 약 ")
    assert lines[1] == "로그인 확인 30번 · 풀림 0번"
    assert lines[2:] == [
        "GEMINI_API_KEY가 없어 LLM 단계를 건너뜁니다.",
        "예제의 실행 결과 파일(_output/llm/)로 검수만 따라 하세요."]
    log = json.loads((tmp_path / "login_log.json").read_text("utf-8"))
    assert log == {"로그인 확인": 30, "풀림": 0}
    assert len(list((tmp_path / "raw").glob("posting-*.html"))) == 30
    css = pd.read_csv(tmp_path / "jobs_css.csv", encoding="utf-8-sig")
    assert list(css.columns) == ["공고번호", "제목", "회사", "경력", "마감"]
    assert list(css["공고번호"]) == [f"j{n:03d}" for n in range(30, 0, -1)]
    assert css.iloc[0]["회사"] == "모닥불푸드"
    assert not (tmp_path / "jobs.csv").exists()


@pytest.mark.parametrize("ttl", [20])
def test_stops_when_login_runs_out(ai, roomy_base, tmp_path, capsys):
    log_in(roomy_base, tmp_path / "auth.json")
    with pytest.raises(SystemExit) as stopped:
        asyncio.run(ai.main())
    assert stopped.value.code == 1
    lines = capsys.readouterr().out.splitlines()
    assert lines[1] == ("멈춤: 상세 19/30 받음 (login_once.py로 다시 "
                        "로그인한 뒤 처음부터)")
    # Crawl4AI: success=True, url은 요청한 주소, redirected_url이 로그인 화면
    assert lines[2].endswith(
        "/jobs/login?next=/jobs/posting/j011&reason=expired")
    assert lines[3] == "로그인 확인 20번 · 풀림 1번"
    assert len(list((tmp_path / "raw").glob("posting-*.html"))) == 19
    log = json.loads((tmp_path / "login_log.json").read_text("utf-8"))
    assert log == {"로그인 확인": 20, "풀림": 1}


def test_without_auth_file_says_what_to_do(ai):
    with pytest.raises(SystemExit) as stopped:
        asyncio.run(ai.main())
    assert str(stopped.value) == (
        "auth.json이 없습니다. login_once.py를 먼저 실행하세요.")


def test_storage_state_is_a_browser_setting():
    # 0.9.6: 실행 설정(CrawlerRunConfig)에는 storage_state가 없다
    with pytest.raises(TypeError):
        CrawlerRunConfig(storage_state="auth.json")
    assert BrowserConfig(storage_state="auth.json").storage_state


def fake_response(content):
    usage = SimpleNamespace(prompt_tokens=100, completion_tokens=10,
                            total_tokens=110,
                            completion_tokens_details=None,
                            prompt_tokens_details=None)
    choice = SimpleNamespace(message=SimpleNamespace(content=content),
                             finish_reason="stop")
    return SimpleNamespace(usage=usage, choices=[choice])


@pytest.fixture
def fake_llm(monkeypatch):
    """정답표를 공고번호 순서대로 돌려주는 가짜 LLM. 받은 글을 모은다."""
    answers = truth_rows()
    prompts = []

    async def fake_completion(provider, prompt, token, **options):
        prompts.append(prompt)
        row = answers.pop(0)
        row.pop("공고번호")
        return fake_response(
            "<blocks>" + json.dumps([row], ensure_ascii=False) + "</blocks>")

    monkeypatch.setattr(crawl4ai.utils, "aperform_completion_with_backoff",
                        fake_completion)
    return prompts


async def run_llm(ids):
    async with AsyncWebCrawler(config=BrowserConfig(verbose=False)) as c:
        await ai_jobs.run_llm(c, ids)


def test_llm_step_with_fake_answers(ai, roomy_base, session, tmp_path,
                                    fake_llm, monkeypatch, capsys):
    session.post(roomy_base + "/jobs/login", data=LOGIN, timeout=10)
    save_raw(roomy_base, session, tmp_path / "raw")
    monkeypatch.setenv("GEMINI_API_KEY", "not-a-real-key")
    ids = [f"j{n:03d}" for n in range(30, 0, -1)]
    asyncio.run(run_llm(ids))
    lines = capsys.readouterr().out.splitlines()
    assert lines[1].startswith("LLM: 30행 → jobs.csv (오류 0건) / "
                               "호출 30번, 약 ")
    assert lines[2] == ("토큰(응답 30번): 입력 3,000 / 출력 300 "
                        "(gemini/gemini-3.5-flash-lite)")
    df = pd.read_csv(tmp_path / "jobs.csv", encoding="utf-8-sig")
    assert list(df["공고번호"]) == sorted(ids)  # 공고번호 순서로 부름
    first = df.iloc[0]
    assert first["필수_기술"] == "파이썬, SQL, 엑셀"  # 목록 → 쉼표 글자
    assert first["연봉_기간"] == "연" and first["연봉_최소"] == 3600
    # css_selector: 본문 칸만 넘어가고 로그인 표시·회사 칸은 빠진다
    assert len(fake_llm) == 30
    assert not any("로그인 중" in prompt for prompt in fake_llm)
    assert "고래섬데이터" not in fake_llm[0]
    assert "자격 요건" in fake_llm[0]


def test_llm_error_goes_to_error_column(ai, tmp_path, monkeypatch,
                                        capsys):
    (tmp_path / "raw").mkdir()
    for job_id in ["j001", "j002"]:
        (tmp_path / "raw" / f"posting-{job_id}.html").write_text(
            '<section class="description"><p>SQL</p></section>',
            encoding="utf-8")

    async def quota(*args, **options):
        raise RuntimeError("429 RESOURCE_EXHAUSTED free_tier")

    monkeypatch.setattr(crawl4ai.utils, "aperform_completion_with_backoff",
                        quota)
    monkeypatch.setenv("GEMINI_API_KEY", "not-a-real-key")
    asyncio.run(run_llm(["j002", "j001"]))
    lines = capsys.readouterr().out.splitlines()
    assert lines[1].startswith("LLM: 2행 → jobs.csv (오류 2건)")
    df = pd.read_csv(tmp_path / "jobs.csv", encoding="utf-8-sig")
    assert df["오류"].str.contains("429").all()


def test_names_text():
    assert ai_jobs.names_text(["SQL", "Python"]) == "SQL, Python"
    assert ai_jobs.names_text([]) == ""
    assert ai_jobs.names_text(None) == ""
    assert ai_jobs.names_text("SQL") == '"SQL"'  # 목록이 아니면 따옴표째


def test_schema_fields():
    schema = ai_jobs.Posting.model_json_schema()
    assert list(schema["properties"]) == [
        "필수_기술", "우대_기술", "경력_최소", "경력_최대",
        "연봉_원문", "연봉_기간", "연봉_최소", "연봉_최대"]
    assert schema["required"] == ["연봉_기간"]
    for name in ["연봉_최소", "연봉_최대"]:  # 둘 다 같은 단위로
        assert "12를 곱함" in schema["properties"][name]["description"]


def test_llm_strategy_does_not_chunk(ai, tmp_path, monkeypatch):
    seen = []

    async def fake_crawl_each(crawler, ids, config, pause):
        seen.append((config, pause))
        return []

    monkeypatch.setattr(ai, "crawl_each", fake_crawl_each)
    monkeypatch.setenv("GEMINI_API_KEY", "not-a-real-key")
    asyncio.run(ai.run_llm(None, ["j001"]))
    config, pause = seen[0]
    assert config.extraction_strategy.apply_chunking is False
    assert config.css_selector == "section.description"
    assert pause == ai.LLM_PAUSE


def test_every_config_checks_robots():
    code = (CH09 / "ai_jobs.py").read_text(encoding="utf-8")
    assert code.count("CrawlerRunConfig(") == 1  # run_config 한 곳
    assert "check_robots_txt=True" in code
    for word in ["stealth", "user_agent_mode", "simulate_user",
                 "override_navigator", "magic", "proxy", "password"]:
        assert word not in code


@pytest.mark.llm
def test_real_llm_two_postings(ai, roomy_base, session, tmp_path,
                               monkeypatch):
    if not REAL_KEY:
        pytest.skip("GEMINI_API_KEY 없음")
    session.post(roomy_base + "/jobs/login", data=LOGIN, timeout=10)
    save_raw(roomy_base, session, tmp_path / "raw")
    monkeypatch.setenv("GEMINI_API_KEY", REAL_KEY)
    asyncio.run(run_llm(["j001", "j014"]))
    df = pd.read_csv(tmp_path / "jobs.csv", encoding="utf-8-sig")
    assert list(df["공고번호"]) == ["j001", "j014"]
