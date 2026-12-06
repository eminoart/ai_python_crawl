import pytest

import fix_encoding
import slow_request


def test_fix_encoding_local(monkeypatch, capsys, local_server):
    # charset 없는 text/html → requests가 ISO-8859-1로 읽음
    monkeypatch.setattr(fix_encoding, "URL", local_server + "/price")
    fix_encoding.main()
    out = capsys.readouterr().out
    assert "content-type: text/html\n" in out
    assert "requests가 고른 인코딩: ISO-8859-1\n" in out
    assert "깨진 글자 Â£ 수: 2\n" in out
    assert "utf-8로 다시 읽은 뒤 Â£ 수: 0\n" in out
    assert "£ 수: 2\n" in out


def test_timeout_is_not_total_time_limit(monkeypatch, capsys,
                                         local_server):
    # 바이트가 조금씩 오면 timeout보다 오래 걸려도 멈추지 않는다
    monkeypatch.setattr(slow_request, "TIMEOUT", 1)
    slow_request.timed_get(local_server + "/slow")
    slow_request.timed_get(local_server + "/drip")
    lines = capsys.readouterr().out.splitlines()
    assert lines[1] == "  -> timeout으로 멈춤, 약 1초 걸림"
    assert lines[3] == "  -> 상태 코드 200, 약 2초 걸림"


@pytest.mark.network
def test_fix_encoding_real(capsys):
    fix_encoding.main()
    out = capsys.readouterr().out
    assert "requests가 고른 인코딩: ISO-8859-1" in out
    assert "utf-8로 다시 읽은 뒤 Â£ 수: 0" in out
    assert "깨진 글자 Â£ 수: 0" not in out


@pytest.mark.network
def test_first_request_real(capsys):
    import first_request
    first_request.main()
    out = capsys.readouterr().out
    assert "상태 코드: 200" in out
    assert "<title>크롤링 연습사이트 01</title>" in out


@pytest.mark.network
def test_show_headers_real(capsys):
    import show_headers
    show_headers.main()
    out = capsys.readouterr().out
    assert "기본 User-Agent: python-requests/2.34.2" in out
    assert "User-Agent: my-crawler/1.0" in out


@pytest.mark.network
def test_get_post_real(capsys):
    import get_post
    get_post.main()
    out = capsys.readouterr().out
    assert "서버가 받은 값: {'keyword': '노트북', 'page': '2'}" in out
    assert "POST JSON으로 보낸 값: {'keyword': '노트북', 'page': 2}" in out
    assert "/post에 GET으로 보내면: 405" in out


@pytest.mark.network
def test_slow_request_real(capsys):
    slow_request.main()
    lines = capsys.readouterr().out.splitlines()
    assert lines[1].startswith("  -> timeout으로 멈춤")
    assert lines[3].startswith("  -> 상태 코드 200")
