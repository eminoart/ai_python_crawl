"""ai_reviews.py: 목록은 CSS 스키마로 115개, 리뷰는 raw: 묶음으로 LLM."""
import asyncio
import io
import json
import os
import re
from contextlib import redirect_stdout
from types import SimpleNamespace

import pandas as pd
import pytest

import ai_reviews
from conftest import CH07, OUTPUT_DIR

SAMPLE = CH07 / "data" / "reviews_sample.json"


def output_lines(name):
    """_output 파일의 출력 줄($ 명령 줄 뺌)."""
    text = (OUTPUT_DIR / name).read_text(encoding="utf-8")
    return text.splitlines()[1:]


def no_seconds(lines):
    return [re.sub(r"약 \d+초", "약 N초", line) for line in lines]


def point(monkeypatch, base, folder):
    monkeypatch.setattr(ai_reviews, "START_URL",
                        base + "/shop/list/1.html")
    monkeypatch.setattr(ai_reviews, "PAUSE", 0)  # 내 PC 서빙이라 쉬지 않음
    monkeypatch.setattr(ai_reviews, "LLM_PAUSE", 0)
    monkeypatch.setattr(ai_reviews, "CSS_PATH", folder / "css.csv")
    monkeypatch.setattr(ai_reviews, "CSS_INFO", folder / "css_info.json")
    monkeypatch.setattr(ai_reviews, "REVIEWS_PATH", folder / "reviews.csv")
    monkeypatch.setattr(ai_reviews, "ENV_FILE", folder / "no.env")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)


@pytest.fixture(scope="module")
def keyless_run(site, tmp_path_factory):
    """완성본을 키 없이 한 번 돌린 결과: (폴더, 출력 줄, 받은 요청)."""
    base, log = site
    folder = tmp_path_factory.mktemp("ai")
    start = len(log)
    with pytest.MonkeyPatch.context() as monkeypatch:
        point(monkeypatch, base, folder)
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            asyncio.run(ai_reviews.main())
    return folder, buffer.getvalue().splitlines(), log[start:]


# --- 목록: CSS 스키마로 '다음'을 따라 끝까지 ---

def test_list_output_matches_output_file(keyless_run):
    """키 없는 실행 출력이 _output/ai_reviews-nokey.txt와 같다."""
    _, lines, _ = keyless_run
    assert no_seconds(lines) == no_seconds(
        output_lines("ai_reviews-nokey.txt"))


def test_css_has_115_products_and_info(keyless_run):
    folder, _, _ = keyless_run
    css = pd.read_csv(folder / "css.csv", encoding="utf-8-sig")
    assert len(css) == 115 and css["상품번호"].nunique() == 115
    assert list(css.columns) == ["상품번호", "상품명", "판매가", "평점",
                                 "리뷰수"]
    info = json.loads((folder / "css_info.json").read_text("utf-8"))
    assert info == {"멈춘이유": "다음 링크 없음", "쪽": 10,
                    "총개수": "총 115개 상품 · 등록순"}
    assert not (folder / "reviews.csv").exists()  # 키 없으면 LLM 안 함


def test_css_head_matches_output_file(keyless_run):
    folder, _, _ = keyless_run
    text = (folder / "css.csv").read_text(encoding="utf-8")
    assert text.splitlines()[:4] == output_lines("css-head.txt")


def test_each_list_page_requested_once(keyless_run):
    _, _, requests = keyless_run
    pages = [path for path in requests if path.startswith("/shop/list/")]
    assert sorted(pages) == sorted(f"/shop/list/{n}.html"
                                   for n in range(1, 11))
    assert "/robots.txt" in requests  # check_robots_txt=True


def test_max_pages_stops(site, tmp_path, monkeypatch, capsys):
    base, _ = site
    point(monkeypatch, base, tmp_path)
    monkeypatch.setattr(ai_reviews, "MAX_PAGES", 3)
    asyncio.run(ai_reviews.main())
    out = capsys.readouterr().out
    assert "멈춘 이유: MAX_PAGES(3)에 닿음 / 3쪽" in out
    css = pd.read_csv(tmp_path / "css.csv", encoding="utf-8-sig")
    assert len(css) == 36


def test_robots_blocked_start_page(site, tmp_path, monkeypatch, capsys):
    base, log = site
    point(monkeypatch, base, tmp_path)
    monkeypatch.setattr(ai_reviews, "START_URL",
                        base + "/private/list.html")
    asyncio.run(ai_reviews.main())
    out = capsys.readouterr().out
    assert "멈춘 이유: 못 받음(403) / 0쪽" in out
    assert "/private/list.html" not in log


# --- 리뷰 묶음(raw:)과 결과 행 ---

def test_batch_page_escapes_body():
    batch = [{"id": "r9001", "body": "<b>두께</b> & 색"},
             {"id": "r9002", "body": "좋아요"}]
    page = ai_reviews.batch_page(batch)
    assert page == ("raw:<html><body>"
                    "<h2>r9001</h2><p>&lt;b&gt;두께&lt;/b&gt; &amp; 색</p>"
                    "<h2>r9002</h2><p>좋아요</p></body></html>")
    assert "rating" not in page and "별점" not in page


def fake_result(success=True, content="[]", status=200, message=""):
    return SimpleNamespace(success=success, extracted_content=content,
                           status_code=status, error_message=message)


BATCH = [{"id": "r0001", "product_id": "p001", "rating": 5},
         {"id": "r0002", "product_id": "p001", "rating": 2}]


def test_batch_rows_good_and_missing():
    items = [{"리뷰id": "r0001", "감정": "긍정", "장점": "따뜻함",
              "단점": [], "사이즈": "맞다", "error": False}]
    rows = ai_reviews.batch_rows(fake_result(content=json.dumps(items)),
                                 BATCH)
    assert rows[0] == {"리뷰id": "r0001", "상품번호": "p001", "별점": 5,
                       "감정": "긍정", "장점": "따뜻함", "단점": "",
                       "사이즈": "맞다", "오류": None}
    assert rows[1]["오류"] == "AI 결과에 없음"
    assert rows[1]["별점"] == 2  # 별점은 원본에서


def test_batch_rows_joins_complaints():
    items = [{"리뷰id": "r0002", "감정": "부정", "장점": "",
              "단점": ["사이즈", "색상"], "사이즈": "작다"}]
    rows = ai_reviews.batch_rows(fake_result(content=json.dumps(items)),
                                 BATCH)
    assert rows[1]["단점"] == "사이즈, 색상"


def test_batch_rows_keeps_non_list_complaints():
    """단점이 목록이 아니고 글자로 오면 펼치지 않고 따옴표째 둔다."""
    items = [{"리뷰id": "r0001", "감정": "부정", "단점": "사이즈",
              "사이즈": "작다"},
             {"리뷰id": "r0002", "감정": "부정", "단점": None,
              "사이즈": "없음"}]
    rows = ai_reviews.batch_rows(fake_result(content=json.dumps(items)),
                                 BATCH)
    assert rows[0]["단점"] == '"사이즈"'
    assert rows[0]["단점"] != "사, 이, 즈"
    assert rows[1]["단점"] == ""  # null은 빈 목록과 같게


def test_batch_rows_hidden_error_and_failure():
    hidden = json.dumps([{"index": 0, "error": True, "tags": ["error"],
                          "content": "503 high demand"}])
    rows = ai_reviews.batch_rows(fake_result(content=hidden), BATCH)
    assert [row["오류"] for row in rows] == ["503 high demand"] * 2
    failed = fake_result(False, content=None, status=403,
                         message="Access denied by robots.txt")
    rows = ai_reviews.batch_rows(failed, BATCH)
    assert rows[0]["오류"] == "403 Access denied by robots.txt"
    assert rows[0]["감정"] is None


def small_sample(folder, count):
    reviews = json.loads(SAMPLE.read_text(encoding="utf-8"))[:count]
    path = folder / "reviews_raw.json"
    path.write_text(json.dumps(reviews, ensure_ascii=False), "utf-8")
    return path


async def run_llm_alone():
    from crawl4ai import AsyncWebCrawler, BrowserConfig
    browser = BrowserConfig(verbose=False)
    async with AsyncWebCrawler(config=browser) as crawler:
        await ai_reviews.run_llm(crawler)


def test_llm_failure_hides_in_success(site, tmp_path, monkeypatch,
                                      capsys):
    """LLM 호출이 실패해도 result.success는 True, 오류는 내용 안에."""
    import litellm

    async def broken(**kwargs):
        raise RuntimeError("fake 503: model is experiencing high demand")

    monkeypatch.setattr(litellm, "acompletion", broken)
    point(monkeypatch, site[0], tmp_path)
    monkeypatch.setattr(ai_reviews, "REVIEW_PATHS",
                        [small_sample(tmp_path, 3)])
    monkeypatch.setenv("GEMINI_API_KEY", "fake-key-for-test")
    seen = []
    batch_rows = ai_reviews.batch_rows

    def spy(result, batch):
        seen.append(result.success)
        return batch_rows(result, batch)

    monkeypatch.setattr(ai_reviews, "batch_rows", spy)
    asyncio.run(run_llm_alone())
    assert seen == [True]  # 도구는 '성공'이라고 한다
    df = pd.read_csv(tmp_path / "reviews.csv", encoding="utf-8-sig")
    assert len(df) == 3 and df["오류"].str.contains("fake 503").all()
    out = capsys.readouterr().out
    assert "LLM: 3행 → reviews.csv (오류 3건) / 호출 1번" in out


def test_no_key_skips_llm(tmp_path, monkeypatch, capsys):
    point(monkeypatch, "http://127.0.0.1:9", tmp_path)

    def must_not_build(*args, **kwargs):
        raise AssertionError("키가 없는데 LLM 전략을 만들었다")

    monkeypatch.setattr(ai_reviews, "LLMExtractionStrategy",
                        must_not_build)
    asyncio.run(ai_reviews.run_llm(None))
    assert capsys.readouterr().out.splitlines() == [
        "GEMINI_API_KEY가 없어 LLM 단계를 건너뜁니다.",
        "예제의 실행 결과 파일(_output/llm/)로 검수만 따라 하세요.",
    ]


def test_schema_keys_and_allowed_values():
    schema = ai_reviews.Review.model_json_schema()
    assert list(schema["properties"]) == ["리뷰id", "감정", "장점", "단점",
                                          "사이즈"]
    assert schema["properties"]["감정"]["enum"] == ["긍정", "부정", "섞임"]
    assert "별점" not in schema["properties"]  # 별점은 AI에 묻지 않음
    assert schema["required"] == ["리뷰id", "감정", "사이즈"]
    empty = ai_reviews.Review(리뷰id="r0001", 감정="긍정", 사이즈="없음")
    assert empty.장점 == "" and empty.단점 == []  # 없으면 빈칸·빈 목록


@pytest.mark.llm
def test_real_llm_one_batch(site, tmp_path, monkeypatch, capsys):
    key = os.environ["GEMINI_API_KEY"]
    point(monkeypatch, site[0], tmp_path)
    monkeypatch.setenv("GEMINI_API_KEY", key)
    monkeypatch.setattr(ai_reviews, "REVIEW_PATHS",
                        [small_sample(tmp_path, 5)])
    asyncio.run(run_llm_alone())
    df = pd.read_csv(tmp_path / "reviews.csv", encoding="utf-8-sig")
    assert list(df["리뷰id"]) == ["r0026", "r0002", "r0010", "r0039",
                                  "r0005"]
    assert "토큰(응답" in capsys.readouterr().out


@pytest.mark.filterwarnings("ignore:Pydantic serializer warnings")
def test_prompts_same_as_logged_run(tmp_path, monkeypatch):
    """Gemini를 부르지 않고 보낼 요청을 모아 run1~3 기록과 견준다.
    apply_chunking=False로 바꾼 뒤에도 12묶음이 글자까지 같다."""
    import httpx
    sent = []

    async def fake_send(self, request, *args, **kwargs):
        assert request.url.host == "generativelanguage.googleapis.com"
        sent.append(json.loads(request.content))
        content = {"role": "model", "parts": [{"text": "[]"}]}
        body = {"candidates": [{"content": content,
                                "finishReason": "STOP"}],
                "usageMetadata": {"promptTokenCount": 1,
                                  "candidatesTokenCount": 1,
                                  "totalTokenCount": 2}}
        return httpx.Response(200, json=body, request=request)

    monkeypatch.setattr(httpx.AsyncClient, "send", fake_send)
    point(monkeypatch, "http://127.0.0.1:9", tmp_path)
    monkeypatch.setattr(ai_reviews, "REVIEW_PATHS", [SAMPLE])
    monkeypatch.setenv("GEMINI_API_KEY", "fake-key-not-sent")
    asyncio.run(run_llm_alone())
    for run in ["run1", "run2", "run3"]:
        log = OUTPUT_DIR / "llm" / run / "gemini-log.jsonl"
        logged = [json.loads(line)["prompt"] for line
                  in log.read_text(encoding="utf-8").splitlines()]
        assert sent == logged, run


# --- 실행 결과 파일(키 없는 독자용) ---

@pytest.mark.parametrize("run", [
    "run1", "run2", "run3", "before-defaults/run1", "before-defaults/run2",
    "before-defaults/run3", "before-defaults/final"])
def test_llm_run_files(run):
    folder = OUTPUT_DIR / "llm" / run
    df = pd.read_csv(folder / "reviews.csv", encoding="utf-8-sig")
    assert len(df) == 238
    assert list(df.columns) == ["리뷰id", "상품번호", "별점", "감정", "장점",
                                "단점", "사이즈", "오류"]
    info = (folder / "run-info.txt").read_text(encoding="utf-8")
    assert "응답 modelVersion: {'gemini-3.5-flash-lite':" in info
    log = (folder / "gemini-log.jsonl").read_text(encoding="utf-8")
    assert "key=" not in log and "dummy" not in log  # 키가 남지 않음


# --- 책 코드 모양 ---

def test_ai_code_follows_chapter6_frame():
    text = (CH07 / "ai_reviews.py").read_text(encoding="utf-8")
    assert "check_robots_txt=True" in text
    for word in ["gather", "enable_stealth", "user_agent_mode",
                 "undetected", "base_url", "magic"]:
        assert word not in text, word
    assert "apply_chunking=False" in text  # 손으로 나눈 묶음 그대로
    assert ai_reviews.MODEL == "gemini/gemini-3.5-flash-lite"
    assert ai_reviews.LLM_PAUSE == 4 and ai_reviews.PAUSE == 1


def test_gitignore_and_env_example():
    lines = (CH07 / ".gitignore").read_text(encoding="utf-8").splitlines()
    for name in [".env", "/css.csv", "/reviews.csv", "/chart.png",
                 "/products.csv"]:
        assert name in lines
    example = (CH07 / ".env.example").read_text(encoding="utf-8")
    assert "GEMINI_API_KEY=\n" in example


def test_current_runs_used_current_schema():
    """run1~3은 지금 코드(장점·단점 기본값)로, before-defaults는 그 전."""
    def first_prompt(run):
        log = OUTPUT_DIR / "llm" / run / "gemini-log.jsonl"
        line = log.read_text(encoding="utf-8").splitlines()[0]
        return json.loads(line)["prompt"]["contents"][0]["parts"][0]["text"]

    for run in ["run1", "run2", "run3"]:
        assert '"default": ""' in first_prompt(run)
    assert '"default": ""' not in first_prompt("before-defaults/run1")
    final = (OUTPUT_DIR / "ai_reviews.txt").read_text(encoding="utf-8")
    assert final == (OUTPUT_DIR / "llm" / "run1" / "console.txt").read_text(
        encoding="utf-8")
