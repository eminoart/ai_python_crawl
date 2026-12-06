"""공식 경로: 가상 OpenAPI와 화면 수집 결과 대조, 키는 .env·환경 변수."""
import pytest
import requests

import openapi_quotes
from conftest import burst


@pytest.fixture
def api(base, quotes, sleeps, tmp_path, monkeypatch):
    quotes.main()  # 화면에서 받은 quotes.csv를 먼저 만든다
    monkeypatch.setattr(openapi_quotes, "API_URL",
                        base + "/stock/openapi/v1/quotes")
    monkeypatch.setattr(openapi_quotes, "CSV_PATH",
                        tmp_path / "quotes.csv")
    monkeypatch.setattr(openapi_quotes, "ENV_FILE", tmp_path / ".env")
    monkeypatch.delenv("STOCK_API_KEY", raising=False)
    return openapi_quotes


EXPECTED = [
    "공식 API: 150종목",
    "화면 10종목과 대조",
    "  종가: 10/10 일치",
    "  거래량: 10/10 일치",
    "  거래대금(그대로): 0/10 일치",
    "  거래대금(원 → 백만 원): 10/10 일치",
    "예) VS130 화면 3,882,370(백만 원) · API 3,882,369,600,000(원)",
]


def test_key_from_env_file(api, tmp_path, capsys):
    (tmp_path / ".env").write_text("STOCK_API_KEY=demo-key\n",
                                   encoding="utf-8")
    capsys.readouterr()
    api.main()
    assert capsys.readouterr().out.splitlines() == EXPECTED


def test_key_from_environment_variable(api, monkeypatch, capsys):
    monkeypatch.setenv("STOCK_API_KEY", "demo-key")
    capsys.readouterr()
    api.main()
    assert capsys.readouterr().out.splitlines()[0] == "공식 API: 150종목"


def test_missing_key_stops_with_message(api):
    with pytest.raises(SystemExit) as stopped:
        api.main()
    assert "STOCK_API_KEY가 없습니다" in str(stopped.value)


def test_wrong_key_is_401(api, monkeypatch):
    monkeypatch.setenv("STOCK_API_KEY", "wrong-key")
    with pytest.raises(requests.HTTPError) as error:
        api.main()
    assert error.value.response.status_code == 401


def test_openapi_works_while_screens_are_403(api, session, base,
                                             monkeypatch, capsys):
    assert burst(session, base, 26)[-1] == 403  # 화면은 막힘
    monkeypatch.setenv("STOCK_API_KEY", "demo-key")
    capsys.readouterr()
    api.main()  # 공식 경로는 그대로 열려 있다
    assert capsys.readouterr().out.splitlines() == EXPECTED


def test_two_pages_requested(api, monkeypatch):
    monkeypatch.setenv("STOCK_API_KEY", "demo-key")
    calls = []
    real_get = requests.get

    def counting_get(url, **kwargs):
        calls.append(kwargs["params"]["page"])
        return real_get(url, **kwargs)

    monkeypatch.setattr(openapi_quotes.requests, "get", counting_get)
    items = api.fetch_all("demo-key")
    assert calls == [1, 2]  # per_page=100 → 100 + 50
    assert len(items) == 150


def test_no_key_written_in_code():
    code = openapi_quotes.__file__
    text = open(code, encoding="utf-8").read()
    assert "demo-key" not in text
