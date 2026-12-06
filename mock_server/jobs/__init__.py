"""9장 무대 /jobs/: 가상 채용 공고, 쿠키 세션 로그인, 회원 약관.

공고 목록은 누구나 보지만 상세(연봉·요구 기술·경력)는 로그인한
기업 회원만 본다. 로그인하면 세션 쿠키를 주고, 로그인한 때부터 정한
시간(기본 30분, --session-ttl로 바꿈)이 지나면 만료된다. 로그인하지
않았거나 만료된 채로 상세를 열면 로그인 화면으로 보낸다(302).
"""
import hashlib
import hmac
from urllib.parse import quote

from mock_server.jobs import pages
from mock_server.jobs.data import POSTINGS
from mock_server.jobs.sessions import DEFAULT_TTL, SessionStore
from mock_server.limiter import RateLimiter
from mock_server.stock import page_number
from mock_server.web import redirect

PER_PAGE = 15                     # 목록 한 쪽 공고 수
COOKIE_NAME = "jobs_session"
# 요청 제한에서 세지 않는 주소. 로그인이 풀린 상세 요청은 302 → 로그인
# 화면으로 두 번 오가므로, 로그인 화면까지 세면 1초 간격도 429가 난다
UNCOUNTED = {"/jobs/login", "/jobs/logout", "/jobs/terms"}
# 실습 계정 demo의 비밀번호는 해시(PBKDF2)로만 둔다
PASSWORD_SALT = bytes.fromhex("6a6f62732d7072616374696365")
PASSWORD_HASH = ("bb94e8e68c3b6a6999f296067986cab6"
                 "8b445a1b97ed11b9ff82f600eaaba852")
ITERATIONS = 100_000


def password_ok(user, password):
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"),
                                 PASSWORD_SALT, ITERATIONS).hex()
    same = hmac.compare_digest(digest, PASSWORD_HASH)  # 시간 차 없게
    return user == pages.DEMO_USER and same


def safe_next(path):
    """로그인 뒤 돌아갈 주소. /jobs/ 안의 주소만 받는다."""
    if (path and path.startswith("/jobs/") and "//" not in path
            and "\\" not in path):
        return path
    return "/jobs/"


def session_cookie(token):
    return (f"{COOKIE_NAME}={token}; Path=/jobs/; HttpOnly; "
            "SameSite=Lax")


class JobsSite:
    prefix = "/jobs/"
    title = "9장 /jobs/ 가상 채용 공고"

    def __init__(self, sessions=None, limiter=None, ttl=DEFAULT_TTL):
        self.postings = sorted(  # 최근 등록부터
            POSTINGS, key=lambda job: job["posted"], reverse=True)
        self.by_id = {job["id"]: job for job in POSTINGS}
        self.sessions = sessions or SessionStore(ttl=ttl)
        self.limiter = limiter or RateLimiter()  # 8장과 같은 규칙

    @property
    def list_pages(self):
        return -(-len(self.postings) // PER_PAGE)

    def reset(self):
        self.sessions.reset()
        self.limiter.reset()

    def handle(self, request):
        path = request.path
        if path not in UNCOUNTED:
            decision = self.limiter.check(request.client)
            if decision.status == 429:
                return pages.too_many(decision.retry_after)
            if decision.status == 403:
                return pages.forbidden()
        if path == "/jobs/":
            return self.job_list(request)
        if path.startswith("/jobs/posting/"):
            return self.posting(request)
        if path == "/jobs/login":
            return self.login(request)
        if path == "/jobs/logout":
            return self.logout(request)
        if path == "/jobs/terms":
            return pages.terms()
        return pages.missing()

    def current(self, request):
        """(상태, 세션): 'ok'·'expired'·'missing'."""
        return self.sessions.check(request.cookie(COOKIE_NAME))

    def job_list(self, request):
        number = page_number(request.query, self.list_pages)
        if number is None:
            return pages.missing()
        start = (number - 1) * PER_PAGE
        rows = self.postings[start:start + PER_PAGE]
        state, session = self.current(request)
        user = session.user if state == "ok" else None
        return pages.job_list(self, rows, number, user)

    def posting(self, request):
        job = self.by_id.get(request.path.removeprefix("/jobs/posting/"))
        if job is None:
            return pages.missing()
        state, session = self.current(request)
        if state == "ok":
            return pages.posting(job, session)
        reason = "expired" if state == "expired" else "required"
        location = (f"/jobs/login?next={quote(request.path)}"
                    f"&reason={reason}")
        return redirect(location, status=302)

    def login(self, request):
        if request.method == "GET":
            next_path = safe_next(request.query.get("next"))
            reason = request.query.get("reason", "")
            if reason not in ("expired", "required"):
                reason = ""
            return pages.login(next_path, reason, self.sessions.ttl)
        if request.method != "POST":
            return pages.method_not_allowed("GET, POST")
        form = request.form()
        next_path = safe_next(form.get("next"))
        user = form.get("user-id", "").strip()
        if not password_ok(user, form.get("password", "")):
            return pages.login(next_path, "failed", self.sessions.ttl)
        token = self.sessions.login(user)
        return redirect(next_path, status=303,
                        headers={"Set-Cookie": session_cookie(token)})

    def logout(self, request):
        if request.method != "POST":
            return pages.method_not_allowed("POST")
        self.sessions.logout(request.cookie(COOKIE_NAME))
        expired = (f"{COOKIE_NAME}=; Path=/jobs/; Max-Age=0; HttpOnly; "
                   "SameSite=Lax")
        return redirect("/jobs/", status=303,
                        headers={"Set-Cookie": expired})
