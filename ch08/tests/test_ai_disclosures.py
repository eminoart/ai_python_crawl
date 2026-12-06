"""ai_disclosures.py: 시세표 CSS 스키마(속도 제한 설정)와 LLM 단계."""
import asyncio
import json
import os
from types import SimpleNamespace

import pandas as pd
import pytest
from crawl4ai import AsyncWebCrawler, BrowserConfig

import ai_disclosures
from conftest import CH08, burst, running
from mock_server.app import MockApp
from mock_server.limiter import RateLimiter, Rules
from mock_server.stock import StockSite

REAL_KEY = os.environ.get("GEMINI_API_KEY")  # RUN_LLM=1일 때만 씀
DAY = "2026-12-04"  # collect_quotes.py가 만드는 거래일 폴더


@pytest.fixture
def ai(base, tmp_path, monkeypatch):
    monkeypatch.setattr(ai_disclosures, "BASE_URL", base + "/stock/")
    for name in ["RAW_DIR", "CSS_PATH", "LOG_PATH", "LLM_PATH"]:
        path = getattr(ai_disclosures, name)
        monkeypatch.setattr(ai_disclosures, name, tmp_path / path.name)
    monkeypatch.setattr(ai_disclosures, "ENV_FILE", tmp_path / ".env")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    return ai_disclosures


def test_css_reads_150_rows_with_request_log(ai, tmp_path, capsys):
    asyncio.run(ai.main())
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "요청 로그: 200 5번"
    assert lines[1].startswith("CSS 스키마: 150행 → quotes_css.csv "
                               "(오류 0건) / 호출 5번, 약 ")
    assert lines[2] == "raw/에 공시 원본이 없습니다. collect_quotes.py부터."
    css = pd.read_csv(tmp_path / "quotes_css.csv", encoding="utf-8-sig",
                      dtype=str)
    assert len(css) == 150
    first = css[css["종목코드"] == "VS130"].iloc[0].to_dict()
    assert first == {"종목코드": "VS130", "종목명": "너나들이디스플레이",
                     "종가": "195,000", "등락률": "-29.98%",
                     "거래량": "16,176,540"}
    log = json.loads((tmp_path / "css_log.json").read_text("utf-8"))
    assert log == {"200": 5}


def test_css_stops_when_screens_are_blocked(ai, session, base, tmp_path,
                                            capsys):
    burst(session, base, 26)  # 첫 시도처럼 403까지(가짜 시계라 계속 막힘)
    with pytest.raises(SystemExit) as stopped:
        asyncio.run(ai.main())
    assert "시세표를 다 받지 못했습니다" in str(stopped.value)
    assert capsys.readouterr().out.splitlines() == ["요청 로그: 403 5번"]
    assert not (tmp_path / "quotes_css.csv").exists()


def test_crawl4ai_429_is_not_success_and_not_retried(ai, session, base,
                                                     capsys):
    burst(session, base, 20)  # 한도를 채운 직후
    with pytest.raises(SystemExit):
        asyncio.run(ai.main())
    # 0.9.6: 429는 success=False, Retry-After를 읽지 않고 다음 주소로
    assert capsys.readouterr().out.splitlines() == ["요청 로그: 429 5번"]


async def statuses_with(urls, **options):
    browser = BrowserConfig(user_agent=ai_disclosures.USER_AGENT,
                            verbose=False)
    config = ai_disclosures.run_config(None)
    async with AsyncWebCrawler(config=browser) as crawler:
        results = await crawler.arun_many(urls, config=config, **options)
    return [result.status_code for result in results]


def strict_site():
    """1초 안에 두 번이면 429를 주는 서버(속도 제한 설정을 보려고)."""
    limiter = RateLimiter(rules=Rules(window=1.0, limit=1))
    return MockApp([StockSite(limiter=limiter)])


def test_dispatcher_keeps_one_page_at_a_time(monkeypatch):
    browser = BrowserConfig(verbose=False)

    async def go():
        async with AsyncWebCrawler(config=browser) as crawler:
            return await ai_disclosures.crawl_quotes(crawler)

    with running(strict_site()) as url:
        monkeypatch.setattr(ai_disclosures, "BASE_URL", url + "/stock/")
        rows, log = asyncio.run(go())
    assert dict(log) == {200: 5}  # 같은 서버라도 한 쪽씩 1~2초 쉬면 통과
    assert len(rows) == 150


def test_default_arun_many_is_too_fast_for_the_same_server():
    with running(strict_site()) as url:
        urls = [f"{url}/stock/quotes?page={n}" for n in range(1, 6)]
        codes = asyncio.run(statuses_with(urls))
    assert 429 in codes  # 설정 없이 기본값(동시 여럿, 0.1~0.4초)이면 걸림


def fake_result(success=True, content="[]", status=200, message=""):
    return SimpleNamespace(success=success, extracted_content=content,
                           status_code=status, error_message=message)


def test_first_item_reads_error_inside_success():
    content = json.dumps([{"error": True, "content": "503 high demand"}])
    assert ai_disclosures.first_item(fake_result(content=content)) == {
        "오류": "503 high demand"}
    good = json.dumps([{"회사": "아띠배터리", "error": False}])
    assert ai_disclosures.first_item(fake_result(content=good)) == {
        "회사": "아띠배터리", "오류": None}
    assert ai_disclosures.first_item(
        fake_result(success=False, status=403, message="robots")) == {
        "오류": "403 robots"}


def write_raw(tmp_path, base, session, ids, day=DAY):
    raw = tmp_path / "raw" / day
    raw.mkdir(parents=True, exist_ok=True)
    for doc_id in ids:
        html = session.get(f"{base}/stock/disclosures/{doc_id}",
                           timeout=10).content
        (raw / f"disclosure-{doc_id}.html").write_bytes(html)


def test_no_key_skips_llm(ai, tmp_path, base, session, capsys):
    write_raw(tmp_path, base, session, ["d022"])
    asyncio.run(ai.main())
    lines = capsys.readouterr().out.splitlines()
    assert lines[2:] == [
        "GEMINI_API_KEY가 없어 LLM 단계를 건너뜁니다.",
        "예제의 실행 결과 파일(_output/llm/)로 검수만 따라 하세요."]
    assert not (tmp_path / "disclosures.csv").exists()


def test_schema_has_amount_and_original_text():
    fields = ai_disclosures.Disclosure.model_json_schema()["properties"]
    assert list(fields) == ["회사", "공시종류", "금액_원", "금액_원문",
                            "공시일"]
    assert "원 단위 정수" in fields["금액_원"]["description"]
    # 설명이 '없으면 null·빈칸'인 두 칸은 기본값이 있다(필수 아님)
    required = ai_disclosures.Disclosure.model_json_schema()["required"]
    assert required == ["회사", "공시종류", "공시일"]
    assert fields["금액_원"]["default"] is None
    assert fields["금액_원문"]["default"] == ""


def test_every_config_checks_robots():
    code = (CH08 / "ai_disclosures.py").read_text(encoding="utf-8")
    assert code.count("CrawlerRunConfig(") == 1  # run_config 한 곳
    assert "check_robots_txt=True" in code
    for word in ["stealth", "user_agent_mode", "simulate_user",
                 "override_navigator", "magic", "proxy", "base_url"]:
        assert word not in code


def test_llm_strategy_does_not_chunk(ai, tmp_path, monkeypatch, capsys):
    """조각내면 한 공시를 동시에 여러 번 불러 LLM_PAUSE가 무시된다.
    crawl_each를 바꿔 끼워 Gemini는 부르지 않는다."""
    (tmp_path / "raw" / DAY).mkdir(parents=True)
    (tmp_path / "raw" / DAY / "disclosure-d022.html").write_text(
        "<p>공시</p>", encoding="utf-8")
    monkeypatch.setenv("GEMINI_API_KEY", "not-a-real-key")
    seen = []

    async def fake_crawl_each(crawler, files, config, pause):
        seen.append((config.extraction_strategy, pause))
        return []

    monkeypatch.setattr(ai, "crawl_each", fake_crawl_each)
    asyncio.run(ai.run_llm(None))
    strategy, pause = seen[0]
    assert strategy.apply_chunking is False
    assert pause == ai.LLM_PAUSE


def test_llm_reads_latest_trade_day_only(ai, tmp_path, base, session,
                                         monkeypatch):
    """전날 폴더가 남아 있어도 가장 최근 거래일 폴더만 LLM에 넘긴다."""
    write_raw(tmp_path, base, session, ["d001", "d021"], day="2026-12-03")
    write_raw(tmp_path, base, session, ["d022"])
    monkeypatch.setenv("GEMINI_API_KEY", "not-a-real-key")
    seen = []

    async def fake_crawl_each(crawler, files, config, pause):
        seen.extend(files)
        return []

    monkeypatch.setattr(ai, "crawl_each", fake_crawl_each)
    asyncio.run(ai.run_llm(None))
    assert seen == [tmp_path / "raw" / DAY / "disclosure-d022.html"]


@pytest.mark.llm
def test_real_llm_two_disclosures(ai, tmp_path, base, session,
                                  monkeypatch):
    if not REAL_KEY:
        pytest.skip("GEMINI_API_KEY 없음")
    monkeypatch.setenv("GEMINI_API_KEY", REAL_KEY)
    write_raw(tmp_path, base, session, ["d022", "d024"])
    asyncio.run(ai.main())
    df = pd.read_csv(tmp_path / "disclosures.csv", encoding="utf-8-sig")
    assert list(df["공시번호"]) == ["d022", "d024"]
    ok = df[df["오류"].isna()]  # 503(혼잡)이면 오류 행이 될 수 있다
    expected = {"d022": 184_200_000_000, "d024": 31_500_000_000}
    for doc_id, won in zip(ok["공시번호"], ok["금액_원"]):
        assert won == expected[doc_id]
