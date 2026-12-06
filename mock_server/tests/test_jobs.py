"""9장 /jobs/: 공개 목록, 로그인·세션 쿠키·만료, 회원 약관."""
import hashlib
import time
from pathlib import Path

import pytest
import requests
from bs4 import BeautifulSoup

import mock_server.jobs as jobs_module
from conftest import running
from mock_server.app import MockApp, build_app, parse_args
from mock_server.jobs import (COOKIE_NAME, ITERATIONS, PASSWORD_HASH,
                              PASSWORD_SALT, JobsSite, safe_next)
from mock_server.jobs.sessions import DEFAULT_TTL, SessionStore
from mock_server.limiter import RateLimiter
from test_run import RUN, free_port, start, stop, wait_until_up

LOGIN = {"user-id": "demo", "password": "demo1234"}


@pytest.fixture
def jobs(clock):
    return JobsSite(sessions=SessionStore(ttl=60, clock=clock),
                    limiter=RateLimiter(clock=clock))


@pytest.fixture
def jobs_base(jobs):
    with running(MockApp([jobs])) as url:
        yield url


def soup_of(response):
    return BeautifulSoup(response.text, "lxml")


def log_in(session, base, next_path="/jobs/"):
    return session.post(base + "/jobs/login", timeout=10,
                        data=LOGIN | {"next": next_path})


def test_list_is_public(jobs_base, session):
    seen = []
    for number in [1, 2]:
        response = session.get(f"{jobs_base}/jobs/?page={number}",
                               timeout=10)
        assert response.status_code == 200
        soup = soup_of(response)
        rows = soup.select("ul.job-list li.job")
        assert len(rows) == 15
        seen += [row["data-job-id"] for row in rows]
        assert soup.select_one("p.total").get_text() == "총 30건 · 최근 등록순"
        assert "연 " not in soup.select_one("ul.job-list").get_text()
    assert seen == [f"j{n:03d}" for n in range(30, 0, -1)]
    first = soup_of(session.get(jobs_base + "/jobs/", timeout=10))
    card = first.select_one("li.job")
    assert card.select_one("a.title")["href"] == "/jobs/posting/j030"
    assert card.select_one(".company").get_text() == "모닥불푸드"
    assert card.select_one(".deadline").get_text() == "마감 2027-01-04"
    assert card.select_one(".career").get_text() == "경력 3~6년"
    assert first.select_one("nav.pager a.next")["href"] == "/jobs/?page=2"
    for bad in ["0", "3", "x"]:
        assert session.get(f"{jobs_base}/jobs/?page={bad}",
                           timeout=10).status_code == 404


def test_detail_needs_login(jobs_base, session):
    url = jobs_base + "/jobs/posting/j014"
    response = session.get(url, timeout=10, allow_redirects=False)
    assert response.status_code == 302
    assert response.headers["Location"] == (
        "/jobs/login?next=/jobs/posting/j014&reason=required")
    # requests는 따라가므로 200 로그인 화면이 온다(조용히 틀리는 자리)
    followed = session.get(url, timeout=10)
    assert followed.status_code == 200
    assert followed.url.endswith("reason=required")
    soup = soup_of(followed)
    assert soup.select_one("form#login-form")
    assert soup.select_one("article.job-detail") is None
    assert "공고 상세는 로그인한 회원만" in soup.select_one(
        "p.message").get_text()
    hidden = soup.select_one('input[name="next"]')["value"]
    assert hidden == "/jobs/posting/j014"


def test_login_sets_session_cookie(jobs_base, session):
    response = log_in(session, jobs_base, "/jobs/posting/j014")
    first = response.history[0]
    assert first.status_code == 303
    assert first.headers["Location"] == "/jobs/posting/j014"
    cookie = first.headers["Set-Cookie"]
    assert cookie.startswith(f"{COOKIE_NAME}=")
    for part in ["Path=/jobs/", "HttpOnly", "SameSite=Lax"]:
        assert part in cookie
    assert "Max-Age" not in cookie and "Expires" not in cookie
    assert response.status_code == 200
    soup = soup_of(response)
    detail = soup.select_one("article.job-detail")
    assert detail["data-job-id"] == "j014"
    assert "월 350만 원" in detail.get_text()
    assert soup.select_one(".login-state .user").get_text() == "demo"
    assert soup.select_one("p.session-info .expires")
    assert soup.select_one("h1.title").get_text() == "마케팅 데이터 분석가"


def test_cookie_only_for_jobs_path(jobs_base, session):
    log_in(session, jobs_base)
    paths = {cookie.path for cookie in session.cookies}
    assert paths == {"/jobs/"}


def test_wrong_password(jobs_base, session):
    response = session.post(
        jobs_base + "/jobs/login", timeout=10, allow_redirects=False,
        data={"user-id": "demo", "password": "wrong", "next": "/jobs/"})
    assert response.status_code == 200
    assert "Set-Cookie" not in response.headers
    soup = soup_of(response)
    assert soup.select_one("p.error").get_text() == (
        "아이디 또는 비밀번호가 맞지 않습니다.")
    for data in [{}, {"user-id": "admin", "password": "demo1234"}]:
        response = session.post(jobs_base + "/jobs/login", data=data,
                                timeout=10, allow_redirects=False)
        assert response.status_code == 200
        assert "Set-Cookie" not in response.headers


def test_session_expires(jobs_base, session, clock):
    log_in(session, jobs_base)
    url = jobs_base + "/jobs/posting/j001"
    clock.advance(59)
    assert session.get(url, timeout=10).url == url  # 아직 상세
    clock.advance(1)  # 로그인한 지 60초
    response = session.get(url, timeout=10, allow_redirects=False)
    assert response.status_code == 302
    assert response.headers["Location"].endswith("reason=expired")
    page = soup_of(session.get(url, timeout=10))
    assert page.select_one("p.message").get_text() == (
        "로그인 시간이 지나 다시 로그인해야 합니다.")
    # 다시 로그인할 때까지 그 쿠키로는 계속 '만료'
    again = session.get(url, timeout=10, allow_redirects=False)
    assert again.headers["Location"].endswith("reason=expired")
    # 다시 로그인하면 된다
    assert log_in(session, jobs_base, "/jobs/posting/j001").url == url


def test_session_ttl_is_shown(jobs_base, session):
    soup = soup_of(session.get(jobs_base + "/jobs/login", timeout=10))
    assert soup.select_one("p.ttl").get_text().startswith(
        "로그인은 1분 동안 유지됩니다.")
    assert soup.select_one("p.demo-account code").get_text() == "demo"
    assert soup.select_one('label[for="user-id"]').get_text() == "아이디"
    assert soup.select_one('label[for="password"]').get_text() == "비밀번호"


def test_list_shows_login_state(jobs_base, session):
    soup = soup_of(session.get(jobs_base + "/jobs/", timeout=10))
    assert soup.select_one(".login-state a.login")
    log_in(session, jobs_base)
    soup = soup_of(session.get(jobs_base + "/jobs/", timeout=10))
    assert soup.select_one(".login-state .user").get_text() == "demo"


def test_logout(jobs_base, session):
    log_in(session, jobs_base)
    assert session.get(jobs_base + "/jobs/logout",
                       timeout=10).status_code == 405
    response = session.post(jobs_base + "/jobs/logout", timeout=10,
                            allow_redirects=False)
    assert response.status_code == 303
    assert "Max-Age=0" in response.headers["Set-Cookie"]
    detail = session.get(jobs_base + "/jobs/posting/j001", timeout=10,
                         allow_redirects=False)
    assert detail.status_code == 302


def test_stolen_token_after_logout_is_useless(jobs_base, session):
    log_in(session, jobs_base)
    token = session.cookies.get(COOKIE_NAME)
    session.post(jobs_base + "/jobs/logout", timeout=10)
    other = requests.Session()
    other.cookies.set(COOKIE_NAME, token, path="/jobs/")
    response = other.get(jobs_base + "/jobs/posting/j001", timeout=10,
                         allow_redirects=False)
    assert response.status_code == 302


@pytest.mark.parametrize("value, expected", [
    ("/jobs/posting/j001", "/jobs/posting/j001"),
    ("/jobs/?page=2", "/jobs/?page=2"),
    ("https://example.com/", "/jobs/"),
    ("//example.com/jobs/", "/jobs/"),
    ("/jobs//example.com", "/jobs/"),
    ("/jobs/\\example.com", "/jobs/"),
    ("/stock/", "/jobs/"),
    (None, "/jobs/"),
])
def test_safe_next(value, expected):
    assert safe_next(value) == expected


def test_login_never_redirects_outside(jobs_base, session):
    response = session.post(
        jobs_base + "/jobs/login", timeout=10, allow_redirects=False,
        data=LOGIN | {"next": "https://example.com/"})
    assert response.headers["Location"] == "/jobs/"


def test_missing_pages(jobs_base, session):
    for path in ["/jobs/posting/j999", "/jobs/nope", "/jobs/posting/"]:
        assert session.get(jobs_base + path,
                           timeout=10).status_code == 404
    response = session.put(jobs_base + "/jobs/login", timeout=10)
    assert response.status_code in (405, 501)


def test_password_is_stored_as_hash():
    digest = hashlib.pbkdf2_hmac("sha256", b"demo1234", PASSWORD_SALT,
                                 ITERATIONS).hex()
    assert digest == PASSWORD_HASH
    # 로그인을 확인하는 코드에는 비밀번호 글자 대신 해시만 있다
    source = Path(jobs_module.__file__).read_text(encoding="utf-8")
    assert "demo1234" not in source


def test_rate_limit_same_as_stock(jobs_base, session):
    # 8장과 같은 규칙(10초 20번)이 /jobs/에도 걸린다. 1초 간격이면 안 걸림
    statuses = [session.get(jobs_base + "/jobs/", timeout=10).status_code
                for _ in range(26)]
    assert statuses == [200] * 20 + [429] * 5 + [403]
    response = session.get(jobs_base + "/jobs/", timeout=10)
    assert "회원 약관" in response.text


def test_one_second_gap_is_fine(jobs_base, session, clock):
    for _ in range(40):
        clock.advance(1)
        assert session.get(jobs_base + "/jobs/",
                           timeout=10).status_code == 200


def test_reset_logs_everyone_out(clock, session):
    jobs = JobsSite(sessions=SessionStore(clock=clock))
    app = MockApp([jobs])
    with running(app) as base:
        log_in(session, base)
        session.post(base + "/_admin/reset", timeout=10)
        response = session.get(base + "/jobs/posting/j001", timeout=10,
                               allow_redirects=False)
    assert response.status_code == 302


# ---- 수집 도중 로그인이 풀리는 장면(9장) ----

def test_session_runs_out_in_the_middle(clock, session):
    """로그인 10초, 상세를 1초에 하나씩: 앞 9건만 상세, 뒤는 로그인 화면.

    requests는 302를 따라가므로 상태 코드는 모두 200이다.
    """
    jobs = JobsSite(sessions=SessionStore(ttl=10, clock=clock),
                    limiter=RateLimiter(clock=clock))
    with running(MockApp([jobs])) as base:
        log_in(session, base)
        pages = []
        for number in range(1, 16):
            clock.advance(1)
            url = f"{base}/jobs/posting/j{number:03d}"
            pages.append(session.get(url, timeout=10))
    assert [p.status_code for p in pages] == [200] * 15
    details = [bool(soup_of(p).select_one("article.job-detail"))
               for p in pages]
    assert details == [True] * 9 + [False] * 6
    assert all(p.url.endswith("reason=expired") for p in pages[9:])


def test_terms_page(jobs_base, session):
    soup = soup_of(session.get(jobs_base + "/jobs/terms", timeout=10))
    clause = soup.select_one("#clause-5")
    assert clause.select_one("h2").get_text() == "제5조 (자동 수집)"
    text = clause.get_text()
    assert "사전 허락 없이" in text and "실습 목적에 한해" in text
    assert "1초 이상" in text
    login = soup_of(session.get(jobs_base + "/jobs/login", timeout=10))
    assert login.select_one('.terms-link a')["href"] == "/jobs/terms"
    footer = soup_of(session.get(jobs_base + "/jobs/", timeout=10))
    assert footer.select_one('footer a[href="/jobs/terms"]')


# ---- 서버 옵션 ----

def test_default_session_ttl():
    assert DEFAULT_TTL == 1800
    assert parse_args([]).session_ttl == 1800
    assert parse_args(["--session-ttl", "20"]).session_ttl == 20
    jobs = build_app().sites[1]
    assert jobs.prefix == "/jobs/" and jobs.sessions.ttl == 1800
    assert build_app(session_ttl=30).sites[1].sessions.ttl == 30


@pytest.mark.parametrize("text", ["4", "86401", "abc", "1.5", "-10"])
def test_bad_session_ttl_stops(text, capsys):
    with pytest.raises(SystemExit) as stopped:
        parse_args(["--session-ttl", text])
    assert stopped.value.code == 2
    assert "--session-ttl" in capsys.readouterr().err


def test_run_with_short_session(tmp_path):
    port = free_port()
    process = start([str(RUN), "--port", str(port),
                     "--session-ttl", "5"], tmp_path)
    try:
        wait_until_up(port)
        base = f"http://127.0.0.1:{port}"
        with requests.Session() as s:
            ok = log_in(s, base, "/jobs/posting/j001")
            time.sleep(5.2)  # 실제 시계로 만료까지 기다림
            late = s.get(base + "/jobs/posting/j001", timeout=10)
    finally:
        out = stop(process)
    assert ok.url.endswith("/jobs/posting/j001")
    assert late.url.endswith("reason=expired")
    assert "  로그인 유지 시간(/jobs/): 5초" in out
    assert "POST /jobs/login" in out
    assert "demo1234" not in out  # 비밀번호는 서버 창에 찍히지 않는다


def test_expired_redirects_do_not_trip_the_limit(clock, session):
    # 풀린 뒤에는 상세마다 302 + 로그인 화면 두 번 오가지만, 로그인
    # 화면은 세지 않아 1초 간격이면 429가 나지 않는다
    jobs = JobsSite(sessions=SessionStore(ttl=5, clock=clock),
                    limiter=RateLimiter(clock=clock))
    with running(MockApp([jobs])) as base:
        log_in(session, base)
        statuses = []
        for number in range(1, 31):
            clock.advance(1)
            url = f"{base}/jobs/posting/j{number:03d}"
            statuses.append(session.get(url, timeout=10).status_code)
    assert statuses == [200] * 30
