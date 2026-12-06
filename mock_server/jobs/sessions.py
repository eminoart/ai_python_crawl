"""로그인 세션: 로그인하면 표(토큰)를 주고, 정한 시간이 지나면 만료.

토큰은 쿠키로 브라우저(또는 requests.Session)에 들려 보내고, 누가
언제까지 로그인했는지는 서버 메모리에만 둔다. 서버를 다시 켜면 모든
로그인이 풀린다. 시계(clock)를 바꿔 끼울 수 있어 테스트는 기다리지
않고 만료를 확인한다.
"""
import secrets
import threading
import time
from dataclasses import dataclass

DEFAULT_TTL = 1800  # 로그인 유지 시간(초) = 30분


@dataclass
class Session:
    user: str
    expires_at: float  # clock() 기준 초


class SessionStore:
    def __init__(self, ttl=DEFAULT_TTL, clock=time.time):
        self.ttl = ttl
        self.clock = clock
        self._sessions = {}  # 토큰 → Session
        self._lock = threading.Lock()

    def reset(self):
        with self._lock:
            self._sessions.clear()

    def login(self, user):
        token = secrets.token_urlsafe(24)  # 짐작할 수 없는 값
        with self._lock:
            expires = self.clock() + self.ttl
            self._sessions[token] = Session(user, expires)
        return token

    def logout(self, token):
        with self._lock:
            self._sessions.pop(token, None)

    def check(self, token):
        """('ok', Session) / ('expired', None) / ('missing', None)."""
        if not token:
            return "missing", None
        with self._lock:
            found = self._sessions.get(token)
            if found is None:
                return "missing", None
            if self.clock() >= found.expires_at:
                # 만료된 표는 다시 로그인할 때까지 계속 '만료'로 답한다
                return "expired", None
            return "ok", found
