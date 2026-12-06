from pathlib import Path

import pytest

import fetch

URL_FILE = Path(__file__).parent.parent / "urls.txt"


def make_result(codes, error=""):
    return {"url": "u", "codes": codes, "final_url": "f", "error": error}


@pytest.mark.parametrize("codes, error, expected", [
    ([200], "", "정상"),
    ([204], "", "정상"),
    ([301, 200], "", "이동함"),
    ([302, 302, 200], "", "이동함"),
    ([304], "", "이동함"),
    ([403], "", "거부·없음"),
    ([404], "", "거부·없음"),
    ([301, 404], "", "거부·없음"),
    ([429], "", "너무 많이 요청함"),
    ([500], "", "서버 오류·응답 없음"),
    ([503], "", "서버 오류·응답 없음"),
    ([], "timeout", "서버 오류·응답 없음"),
    ([], "conn-error", "서버 오류·응답 없음"),
    ([], "bad-url", "거부·없음"),
    ([], "redirect-loop", "거부·없음"),
])
def test_judge(codes, error, expected):
    assert fetch.judge(make_result(codes, error)) == expected


def test_judge_uses_only_five_verdicts():
    assert len(fetch.VERDICTS) == 5
    errors = ["timeout", "conn-error", "bad-url", "redirect-loop"]
    for error in errors:
        assert fetch.judge(make_result([], error)) in fetch.VERDICTS


def test_code_chain():
    assert fetch.code_chain(make_result([301, 200])) == "301>200"
    assert fetch.code_chain(make_result([], "timeout")) == "timeout"
    assert fetch.code_chain(make_result([], "bad-url")) == "bad-url"


def test_read_urls_skips_blank_lines(tmp_path):
    path = tmp_path / "urls.txt"
    path.write_text("https://a.example/\n\n  https://b.example/ \n",
                    encoding="utf-8")
    assert fetch.read_urls(path) == ["https://a.example/",
                                     "https://b.example/"]


def test_url_file_has_ten_urls():
    urls = fetch.read_urls(URL_FILE)
    assert len(urls) == 10
    assert all(url.startswith("https://") for url in urls)


def test_fetch_follows_redirects(local_server):
    result = fetch.fetch(local_server + "/twice")
    assert result["codes"] == [301, 301, 200]
    assert result["final_url"] == local_server + "/ok"
    assert fetch.judge(result) == "이동함"


@pytest.mark.parametrize("path, expected", [
    ("/ok", "정상"),
    ("/moved", "이동함"),
    ("/403", "거부·없음"),
    ("/404", "거부·없음"),
    ("/429", "너무 많이 요청함"),
    ("/500", "서버 오류·응답 없음"),
])
def test_fetch_and_judge_local(local_server, path, expected):
    assert fetch.judge(fetch.fetch(local_server + path)) == expected


def test_fetch_sends_user_agent(local_server):
    import requests
    response = requests.get(local_server + "/headers",
                            headers=fetch.HEADERS, timeout=5)
    assert response.text == fetch.USER_AGENT


def test_fetch_timeout(monkeypatch, local_server):
    monkeypatch.setattr(fetch, "TIMEOUT", 0.5)
    result = fetch.fetch(local_server + "/slow")
    assert result["error"] == "timeout"
    assert fetch.judge(result) == "서버 오류·응답 없음"


def test_fetch_connection_error():
    # 아무도 듣지 않는 포트
    result = fetch.fetch("http://127.0.0.1:9/")
    assert result["error"] == "conn-error"
    assert fetch.judge(result) == "서버 오류·응답 없음"


@pytest.mark.parametrize("url", [
    "www.example.com/page",    # 스킴 없음(MissingSchema)
    "htp://example.com/",      # 스킴 오타(InvalidSchema)
    "ftp://example.com/",      # requests가 못 쓰는 스킴(InvalidSchema)
    "http://",                 # 호스트 없음(InvalidURL)
])
def test_fetch_bad_url(url):
    # 요청을 보내기 전에 걸러지므로 네트워크가 필요 없다
    result = fetch.fetch(url)
    assert result["error"] == "bad-url"
    assert result["codes"] == []
    assert fetch.judge(result) == "거부·없음"


def test_fetch_redirect_loop(local_server):
    # 자기 자신으로 끝없이 이동 → requests가 30번에서 멈춤
    result = fetch.fetch(local_server + "/loop")
    assert result["error"] == "redirect-loop"
    assert fetch.judge(result) == "거부·없음"


def test_main_prints_table(monkeypatch, capsys, tmp_path, local_server):
    monkeypatch.setattr(fetch, "PAUSE", 0)
    path = tmp_path / "urls.txt"
    paths = ["/ok", "/moved", "/404", "/429", "/500"]
    path.write_text("\n".join(local_server + p for p in paths),
                    encoding="utf-8")
    monkeypatch.setattr("sys.argv", ["fetch.py", str(path)])
    fetch.main()
    out = capsys.readouterr().out
    assert out.startswith("번호 코드          판정\n")
    assert " 2   301>200       이동함\n" in out
    assert f"     -> {local_server}/ok\n" in out
    for name in fetch.VERDICTS:
        assert f"  {name}: 1\n" in out


def test_main_prints_error_rows(monkeypatch, capsys, tmp_path,
                                local_server):
    monkeypatch.setattr(fetch, "PAUSE", 0)
    path = tmp_path / "urls.txt"
    path.write_text(f"www.example.com/page\n{local_server}/loop\n",
                    encoding="utf-8")
    monkeypatch.setattr("sys.argv", ["fetch.py", str(path)])
    fetch.main()
    out = capsys.readouterr().out
    assert " 1   bad-url       거부·없음\n" in out
    assert " 2   redirect-loop 거부·없음\n" in out
    assert "  거부·없음: 2\n" in out


@pytest.mark.network
def test_default_list_real(monkeypatch):
    monkeypatch.setattr(fetch, "PAUSE", 0)
    urls = fetch.read_urls(URL_FILE)
    verdicts = [fetch.judge(fetch.fetch(url)) for url in urls]
    assert verdicts == [
        "정상", "정상", "이동함", "정상", "이동함", "이동함",
        "거부·없음", "거부·없음", "너무 많이 요청함", "서버 오류·응답 없음",
    ]


def test_main_without_argument_prints_usage(monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["fetch.py"])
    with pytest.raises(SystemExit) as exit_info:
        fetch.main()
    assert exit_info.value.code == 1
    out = capsys.readouterr().out
    assert out.startswith("사용법: python ch01/fetch.py <주소 목록 파일>\n")
