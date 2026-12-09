"""6장 예제를 로컬 서빙한 /03/에 돌려 출력·CSV·검수 보고를 확인한다."""
import asyncio
import io
import json
import os
import re
import subprocess
import sys
from contextlib import redirect_stdout
from types import SimpleNamespace

import pandas as pd
import pytest

import ai_extract
import check
import crawl_template
import practice_books
from conftest import CH06, DEPLOYED, OUTPUT_DIR, STEPS_DIR, load_module

STEP04 = STEPS_DIR / "04-css-no-wait" / "ai_extract.py"
STEP05 = STEPS_DIR / "05-css" / "ai_extract.py"
# 키 없는 독자가 복사하는 실행 결과(스키마 수정 뒤 3회 중 2회째)
KEYLESS_LLM = OUTPUT_DIR / "llm" / "after-fix-run2" / "llm.csv"
BASE_COPY = CH06 / "data" / "listings_filled.csv"


def output_lines(name):
    """_output 파일의 출력 줄($ 명령 줄 뺌)."""
    text = (OUTPUT_DIR / name).read_text(encoding="utf-8")
    return text.splitlines()[1:]


def no_seconds(lines):
    return [re.sub(r"약 \d+초", "약 N초", line) for line in lines]


def point(module, monkeypatch, site, tmp_path):
    monkeypatch.setattr(module, "BASE_URL", site + "/03/")
    monkeypatch.setattr(module, "PAUSE", 0)  # 내 PC 서빙이라 쉬지 않음
    monkeypatch.setattr(module, "CSS_PATH", tmp_path / "css.csv")
    if hasattr(module, "LLM_PATH"):
        monkeypatch.setattr(module, "LLM_PATH", tmp_path / "llm.csv")
        monkeypatch.setattr(module, "ENV_FILE", tmp_path / "no.env")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)


@pytest.fixture(scope="session")
def css_csv(site, tmp_path_factory):
    """완성본(키 없음)을 한 번 돌려 만든 css.csv와 출력."""
    folder = tmp_path_factory.mktemp("css")
    with pytest.MonkeyPatch.context() as monkeypatch:
        point(ai_extract, monkeypatch, site, folder)
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            asyncio.run(ai_extract.main())
    return folder / "css.csv", buffer.getvalue().splitlines()


# --- 크롤링 틀·async 절 ---------------------------------------------

def test_template_prints_markdown(site, monkeypatch, capsys):
    monkeypatch.setattr(crawl_template, "URL", site + "/03/apt/a01.html")
    asyncio.run(crawl_template.main())
    out = capsys.readouterr().out.replace(site, DEPLOYED)
    expected = output_lines("crawl_template.txt")
    start = expected.index("가상 분양 소식 · 실습용")
    lines = out.splitlines()
    assert lines[-len(expected[start:]):] == expected[start:]
    # 잔여 세대는 1초 뒤에 채워지므로 기본 설정(기다리지 않음)으로는 빈칸
    assert lines[lines.index("잔여 세대") + 1] == ""
    assert "세대\n## 단지 소개" not in out
    # 홈 버튼(닫힌 섀도 DOM)은 마크다운에 들어오지 않는다
    assert "연습 사이트 홈" not in out


def test_template_respects_robots(site, monkeypatch, capsys):
    monkeypatch.setattr(crawl_template, "URL",
                        site + "/private/agents.html")
    asyncio.run(crawl_template.main())
    assert (capsys.readouterr().out.splitlines()[-1]
            == "실패: 403 Access denied by robots.txt")


def test_sync_and_async_print_same(site, monkeypatch, capsys):
    for name in ["sync_page", "async_page"]:
        module = load_module(STEPS_DIR / "02-sync-async" / f"{name}.py",
                             name)
        monkeypatch.setattr(module, "URL", site + "/03/apt/a01.html")
        result = module.main()
        if asyncio.iscoroutine(result):
            asyncio.run(result)
        assert capsys.readouterr().out == "가람 늘봄채 1단지\n"


@pytest.mark.parametrize("step, last_line", [
    ("03-no-await",
     "<sys>:0: RuntimeWarning: coroutine 'AsyncWebCrawler.arun' "
     "was never awaited"),
    ("03-no-asyncio-run",
     "RuntimeWarning: Enable tracemalloc to get the object allocation "
     "traceback"),
])
def test_missing_await_warns(step, last_line, tmp_path):
    script = STEPS_DIR / step / "crawl_template.py"
    done = subprocess.run([sys.executable, str(script)], cwd=tmp_path,
                          capture_output=True, text=True, timeout=120)
    lines = done.stderr.splitlines()
    assert lines[-1] == last_line
    assert "was never awaited" in done.stderr
    assert done.stdout.strip() in ("", "[INIT].... → Crawl4AI 0.9.6")


# --- CSS 스키마(키 없이) ---------------------------------------------

def test_css_24_rows_and_sold_out_zero(css_csv):
    path, lines = css_csv
    assert no_seconds(lines) == no_seconds(
        output_lines("ai_extract-nokey.txt"))
    raw = path.read_bytes()
    assert raw.startswith(b"\xef\xbb\xbf")  # utf-8-sig
    df = pd.read_csv(path, encoding="utf-8-sig")
    assert list(df.columns) == ["단지코드", "단지명", "분양가", "세대수",
                                "입주", "잔여세대", "소개", "오류"]
    assert len(df) == 24 and df["단지코드"].is_unique
    assert df["잔여세대"].notna().all()
    sold_out = df.loc[df["잔여세대"] == "0세대", "단지코드"]
    assert list(sold_out) == ["a09", "a21"]  # 완판 두 곳은 0(빈칸 아님)
    assert df["오류"].isna().all()
    assert df.loc[0, "분양가"] == "4억 5,000만 원"


def test_css_head_matches_output(css_csv):
    path, _ = css_csv
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    expected = output_lines("css-head.txt")
    picked = lines[:4] + [line for line in lines
                          if line.startswith(("a09,", "a21,"))]
    assert picked == expected


def run_css_step(path, site, tmp_path, monkeypatch):
    module = load_module(path, "step_" + path.parent.name.split("-")[0])
    point(module, monkeypatch, site, tmp_path)
    asyncio.run(module.main())
    return pd.read_csv(tmp_path / "css.csv", encoding="utf-8-sig")


# 상세 페이지는 1초 뒤에 잔여 세대를 채운다(배포 사이트와 같은 파일).
# 완성본(wait_for 있음)이 다 채우는 것은 test_css_24_rows_and_sold_out_zero.

def test_no_wait_misses_remaining(site, tmp_path, monkeypatch):
    df = run_css_step(STEP04, site, tmp_path, monkeypatch)
    assert len(df) == 24
    assert df["잔여세대"].isna().sum() == 24  # 그려지기 전에 읽음


def test_wait_for_fills_remaining(site, tmp_path, monkeypatch):
    df = run_css_step(STEP05, site, tmp_path, monkeypatch)
    assert df["잔여세대"].notna().all()
    sold_out = df.loc[df["잔여세대"] == "0세대", "단지코드"]
    assert list(sold_out) == ["a09", "a21"]


def test_step_outputs_match_check_txt():
    """4단계 대조는 빈칸 24(a01~a24), 5단계는 120 일치."""
    step04 = output_lines("step04-check.txt")
    assert step04[1] == ("일치 96 · 불일치 0 · 빈칸 24 · "
                         "LLM 오류 세지 않음(llm.csv 없음)")
    blanks = [line.split()[0] for line in step04[2:]]
    assert blanks == [f"a{n:02d}" for n in range(1, 25)]
    step05 = output_lines("step05-check.txt")
    assert step05[1].startswith("일치 120 · 불일치 0 · 빈칸 0")


def test_steps_differ_only_where_planned():
    step04 = STEP04.read_text(encoding="utf-8").splitlines()
    step05 = STEP05.read_text(encoding="utf-8").splitlines()
    final = (CH06 / "ai_extract.py").read_text(encoding="utf-8")
    wait_line = ('WAIT_FOR = "css:.remaining:not(:empty)"  '
                 "# 잔여 세대가 채워질 때까지")
    assert [line for line in step05 if line not in step04] == [
        wait_line,
        "        config = run_config(strategy, wait_for=WAIT_FOR)",
    ]
    assert [line for line in step04 if line not in step05] == [
        "        config = run_config(strategy)",
    ]
    final_lines = final.splitlines()
    missing = [line for line in step05[1:] if line not in final_lines]
    assert missing == ["                      JsonCssExtractionStrategy)"]


# --- LLM ------------------------------------------------------------

def test_intro_schema_allows_blanks():
    """지시문의 '없으면 빈칸'과 스키마가 맞는다: 필수 칸 없음."""
    schema = ai_extract.Intro.model_json_schema()
    assert "required" not in schema
    fields = schema["properties"]
    assert list(fields) == ["역", "교통", "분", "학교", "시설"]
    for name, field in fields.items():
        end = "없으면 null" if name == "분" else "없으면 빈칸"
        assert field["description"].endswith(end), name
        assert field["default"] == (None if name == "분" else "")
    assert ai_extract.Intro().model_dump() == {
        "역": "", "교통": "", "분": None, "학교": "", "시설": ""}


def test_no_key_skips_llm(site, tmp_path, monkeypatch, capsys):
    point(ai_extract, monkeypatch, site, tmp_path)

    def must_not_build(*args, **kwargs):
        raise AssertionError("키가 없는데 LLM 전략을 만들었다")

    monkeypatch.setattr(ai_extract, "LLMExtractionStrategy",
                        must_not_build)
    asyncio.run(ai_extract.run_llm(None, []))
    assert capsys.readouterr().out.splitlines() == [
        "GEMINI_API_KEY가 없어 LLM 단계를 건너뜁니다.",
        "예제의 실행 결과 파일(_output/llm/)로 검수만 따라 하세요.",
    ]
    assert not (tmp_path / "llm.csv").exists()


def test_llm_failure_hides_in_success(site, tmp_path, monkeypatch,
                                      capsys):
    """LLM 호출이 실패해도 result.success는 True, 오류는 내용 안에."""
    import litellm

    async def broken(**kwargs):
        raise RuntimeError("fake 503: model is experiencing high demand")

    monkeypatch.setattr(litellm, "acompletion", broken)
    point(ai_extract, monkeypatch, site, tmp_path)
    monkeypatch.setattr(ai_extract, "LLM_PAUSE", 0)
    monkeypatch.setenv("GEMINI_API_KEY", "fake-key-for-test")
    seen = []
    first_item = ai_extract.first_item

    def spy(result):
        seen.append(result.success)
        return first_item(result)

    monkeypatch.setattr(ai_extract, "first_item", spy)
    urls = [site + "/03/apt/a01.html", site + "/03/apt/a02.html"]
    asyncio.run(run_llm_with_crawler(urls))
    assert seen == [True, True]  # 도구는 '성공'이라고 한다
    df = pd.read_csv(tmp_path / "llm.csv", encoding="utf-8-sig")
    assert df["오류"].str.contains("fake 503").all()
    out = capsys.readouterr().out
    assert "LLM: 2행 → llm.csv (오류 2건)" in out


async def run_llm_with_crawler(urls):
    from crawl4ai import AsyncWebCrawler, BrowserConfig
    browser = BrowserConfig(verbose=False)
    async with AsyncWebCrawler(config=browser) as crawler:
        await ai_extract.run_llm(crawler, urls)


def fake_result(success=True, content=None, status=200, message=""):
    return SimpleNamespace(success=success, extracted_content=content,
                           status_code=status, error_message=message)


def test_first_item_cases():
    error_block = json.dumps([{"index": 0, "error": True,
                               "tags": ["error"], "content": "503"}])
    assert ai_extract.first_item(fake_result(content=error_block)) == {
        "오류": "503"}
    blocked = fake_result(False, status=403,
                          message="Access denied by robots.txt")
    assert ai_extract.first_item(blocked) == {
        "오류": "403 Access denied by robots.txt"}
    assert ai_extract.first_item(fake_result(content="[]")) == {
        "오류": "뽑은 항목 없음"}
    good = json.dumps([{"역": "여울역", "error": False}])
    assert ai_extract.first_item(fake_result(content=good)) == {
        "역": "여울역", "오류": None}


@pytest.mark.llm
def test_real_llm_two_pages(site, tmp_path, monkeypatch, capsys):
    key = os.environ["GEMINI_API_KEY"]
    point(ai_extract, monkeypatch, site, tmp_path)
    monkeypatch.setenv("GEMINI_API_KEY", key)
    urls = [site + "/03/apt/a01.html", site + "/03/apt/a02.html"]
    asyncio.run(run_llm_with_crawler(urls))
    df = pd.read_csv(tmp_path / "llm.csv", encoding="utf-8-sig")
    assert len(df) == 2
    assert "토큰(응답" in capsys.readouterr().out


# --- 검수 보고(check.py) ----------------------------------------------

def frame(rows):
    columns = ["단지코드", "단지명", "분양가", "세대수", "입주", "잔여세대"]
    return pd.DataFrame(rows, columns=columns)


def base_frame():
    base = pd.read_csv(BASE_COPY, encoding="utf-8-sig",
                       dtype={"분양가_원": "Int64", "잔여세대": "Int64"})
    return base[base["단지코드"].isin(["a01", "a05", "a09"])]


def test_compare_counts_four_kinds():
    css = frame([
        ["a01", "가람 늘봄채 1단지", "4억 5,000만 원", "1,204세대",
         "2027년 3월", "37세대"],
        ["a05", "물빛 다온숲 리버", "분양가 문의", "418세대", "2028.02",
         None],  # 잔여세대 빈칸
        ["a09", "별빛 물푸레", "5억 3,000만 원", "734세대", "2028년 4월",
         "2세대"],  # 완판 0인데 2
    ])
    counts, problems = check.compare(css, base_frame())
    assert counts == {"일치": 13, "불일치": 1, "빈칸": 1}
    assert problems == [
        "a05 잔여세대 빈칸: 기준 3 / AI None",
        "a09 잔여세대 불일치: 기준 0 / AI 2",
    ]


def test_compare_both_blank_is_match():
    """'분양가 문의'는 기준값도 빈칸이다. 빈칸이 정답인 칸."""
    css = frame([["a05", "물빛 다온숲 리버", "분양가 문의", "418세대",
                  "2028.02", "3세대"]])
    base = base_frame()
    counts, _ = check.compare(css, base[base["단지코드"] == "a05"])
    assert counts == {"일치": 5, "불일치": 0, "빈칸": 0}


def test_compare_missing_row_counts_blank():
    counts, problems = check.compare(frame([]), base_frame())
    assert counts == {"일치": 1, "불일치": 0, "빈칸": 14}  # a05 분양가만 일치


def test_pieces():
    assert check.pieces("분", 7) == ["7분"]
    assert check.pieces("시설", "실내 수영장, 독서실") == [
        "실내 수영장", "독서실"]


def run_check(css_path, monkeypatch, capsys, llm_path, base_paths):
    monkeypatch.setattr(check, "CSS_PATH", css_path)
    monkeypatch.setattr(check, "LLM_PATH", llm_path)
    monkeypatch.setattr(check, "BASE_PATHS", base_paths)
    check.main()
    return capsys.readouterr().out.splitlines()


def test_check_report_keyless(css_csv, tmp_path, monkeypatch, capsys):
    """키 없는 독자의 길: _output/llm/after-fix-run2/llm.csv로 검수.
    오류 행 1(a12 깨진 JSON)과 표본 속 a22 '학교': '초등학교'."""
    path, _ = css_csv
    missing = tmp_path / "ch04" / "listings_filled.csv"
    lines = run_check(path, monkeypatch, capsys, KEYLESS_LLM,
                      [missing, BASE_COPY])
    expected = output_lines("check-data-copy.txt")
    assert lines == expected
    assert lines[1] == "일치 120 · 불일치 0 · 빈칸 0 · LLM 오류 1건"
    assert lines[2:4] == ["원문에 글자 그대로 없는 AI 값:",
                          "표본 3건(원문과 AI 값):"]
    assert lines[4].startswith("  푸른내 물푸레 1단지 ")
    assert "'학교': '초등학교'" in lines[4]


def test_check_txt_same_as_data_copy_but_base():
    """check.txt(ch04 기준값)와 check-data-copy.txt는 둘째 줄만 다르다."""
    main = output_lines("check.txt")
    copy = output_lines("check-data-copy.txt")
    assert main[0].startswith("기준값: ch04/listings_filled.csv")
    assert copy[0].startswith("기준값: data/listings_filled.csv")
    assert main[1:] == copy[1:]


def test_keyless_file_errors_only_a12():
    df = pd.read_csv(KEYLESS_LLM, encoding="utf-8-sig")
    assert list(df.loc[df["오류"].notna(), "단지코드"]) == ["a12"]


def test_ai_extract_output_is_deployed_run():
    """ai_extract.txt는 배포 주소 실행 deployed-run3 화면 그대로."""
    console = (OUTPUT_DIR / "llm" / "deployed-run3" / "console.txt")
    lines = console.read_text(encoding="utf-8").splitlines()
    shown = (OUTPUT_DIR / "ai_extract.txt").read_text(
        encoding="utf-8").splitlines()
    assert shown == lines[:7]
    assert shown[5].startswith("LLM: 24행 → llm.csv (오류 1건)")
    assert "입력 34,776" in shown[6]


def test_check_without_llm(css_csv, tmp_path, monkeypatch, capsys):
    path, _ = css_csv
    lines = run_check(path, monkeypatch, capsys, tmp_path / "none.csv",
                      [BASE_COPY])
    assert lines[1] == ("일치 120 · 불일치 0 · 빈칸 0 · "
                        "LLM 오류 세지 않음(llm.csv 없음)")
    assert len(lines) == 2


def test_base_copy_matches_chapter4_rules():
    base = pd.read_csv(BASE_COPY, encoding="utf-8-sig",
                       dtype={"잔여세대": "Int64"})
    assert len(base) == 24
    assert base["잔여세대"].notna().all()
    zero = base.loc[base["잔여세대"] == 0, "단지코드"]
    assert list(zero) == ["a09", "a21"]


# --- 실행 결과 파일(키 없는 독자용) -----------------------------------

@pytest.mark.parametrize("run", ["run1", "run2", "run3", "final",
                                 "after-fix-run1", "after-fix-run2",
                                 "after-fix-run3", "deployed-run1",
                                 "deployed-run2", "deployed-run3"])
def test_llm_run_files(run):
    folder = OUTPUT_DIR / "llm" / run
    df = pd.read_csv(folder / "llm.csv", encoding="utf-8-sig")
    assert len(df) == 24
    assert set(df.columns) == {"단지코드", "역", "교통", "분", "학교",
                               "시설", "오류"}
    info = (folder / "run-info.txt").read_text(encoding="utf-8")
    assert "응답 modelVersion: {'gemini-3.5-flash-lite':" in info
    log = (folder / "gemini-log.jsonl").read_text(encoding="utf-8")
    assert "key=" not in log  # 키가 기록에 남지 않았다
    if run.startswith(("after-fix", "deployed")):  # 스키마 수정 뒤 완성본
        assert "dummy" not in log
        first = json.loads(log.splitlines()[0])
        text = first["prompt"]["contents"][0]["parts"][0]["text"]
        block = text.split("<schema_block>")[1]
        block = block.split("</schema_block>")[0]
        assert json.loads(block) == ai_extract.Intro.model_json_schema()


@pytest.mark.parametrize("run", ["fix-try1", "fix-try2", "fix-try3",
                                 "fix-try4"])
def test_llm_partial_runs_after_schema_fix(run):
    """스키마 수정 뒤 실행: 1~3은 끝나기 전에 멈춰 llm.csv가 없고,
    4는 끝까지 돌았지만 하루 한도(429)로 24행 중 21행이 오류다."""
    folder = OUTPUT_DIR / "llm" / run
    if run == "fix-try4":
        df = pd.read_csv(folder / "llm.csv", encoding="utf-8-sig")
        assert len(df) == 24 and df["오류"].notna().sum() == 21
    else:
        assert not (folder / "llm.csv").exists()
    log = (folder / "gemini-log.jsonl").read_text(encoding="utf-8")
    assert "key=" not in log and "dummy" not in log
    first = json.loads(log.splitlines()[0])
    prompt = first["prompt"]["contents"][0]["parts"][0]["text"]
    block = prompt.split("<schema_block>")[1].split("</schema_block>")[0]
    assert json.loads(block) == ai_extract.Intro.model_json_schema()


# --- 책 코드 모양 -----------------------------------------------------

def book_files():
    files = [path for path in CH06.rglob("*.py")
             if "tests" not in path.parts and "_output" not in path.parts]
    return files


def test_book_code_lines_within_72_chars():
    files = book_files()
    assert len(files) >= 11  # 독자가 본문대로 만든 sync_page.py 등이 더 있어도 통과
    for path in files:
        for number, line in enumerate(
                path.read_text(encoding="utf-8").splitlines(), start=1):
            assert len(line) <= 72, f"{path.name}:{number}"


def test_book_code_has_no_gather_and_no_stealth():
    for path in book_files():
        text = path.read_text(encoding="utf-8")
        for word in ["gather", "enable_stealth", "user_agent_mode",
                     "undetected", "base_url"]:
            assert word not in text, f"{path.name}: {word}"


def test_robots_check_on_every_crawl_config():
    for name in ["crawl_template.py", "ai_extract.py",
                 "practice_books.py"]:
        text = (CH06 / name).read_text(encoding="utf-8")
        assert "check_robots_txt=True" in text


def test_gitignore_keeps_secrets_out():
    lines = (CH06 / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert ".env" in lines
    assert "/css.csv" in lines and "/llm.csv" in lines


@pytest.mark.network
def test_practice_books_real(capsys):
    asyncio.run(practice_books.main())
    lines = capsys.readouterr().out.splitlines()
    assert lines[-2] == "CSS 스키마로 뽑은 책: 20권 (2장에서 센 개수 20)"
    assert lines[-1] == ("첫 책: {'제목': 'A Light in the Attic', "
                         "'가격': '£51.77'}")
