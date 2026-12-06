"""요청 제한 규칙: 너무 잦으면 429, 그래도 계속하면 403.

요청한 곳(IP)마다 따로 센다. 시계(clock)를 바꿔 끼울 수 있어서
테스트는 실제로 기다리지 않고 시간을 앞으로 돌려 확인한다.
"""
import math
import threading
import time
from collections import deque
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Rules:
    window: float = 10     # 요청을 세는 구간(초)
    limit: int = 20        # 구간 안에 받아 주는 요청 수
    cooldown: int = 10     # 429 뒤 기다려야 하는 초(Retry-After)
    ignore_limit: int = 5  # 기다리는 동안 이만큼 더 보내면 403
    ban: int = 60          # 403을 유지하는 초


@dataclass
class Decision:
    status: int                      # 200, 429, 403 중 하나
    retry_after: int | None = None   # 429일 때만 초 단위 값


@dataclass
class ClientState:
    hits: deque = field(default_factory=deque)  # 받아 준 요청 시각
    cooldown_until: float = 0.0
    ignored: int = 0           # 기다리는 동안 보낸 요청 수
    banned_until: float = 0.0


class RateLimiter:
    def __init__(self, rules=None, clock=time.monotonic):
        self.rules = rules or Rules()
        self.clock = clock
        self._clients = {}
        self._lock = threading.Lock()

    def reset(self):
        with self._lock:
            self._clients.clear()

    def check(self, client):
        with self._lock:
            now = self.clock()
            state = self._clients.setdefault(client, ClientState())
            return self._decide(state, now)

    def _decide(self, state, now):
        rules = self.rules
        if now < state.banned_until:
            return Decision(403)
        if now < state.cooldown_until:  # 429 뒤 기다리지 않음
            state.ignored += 1
            if state.ignored >= rules.ignore_limit:
                state.banned_until = now + rules.ban
                return Decision(403)
            wait = math.ceil(state.cooldown_until - now)
            return Decision(429, max(wait, 1))
        state.ignored = 0
        while state.hits and state.hits[0] <= now - rules.window:
            state.hits.popleft()
        if len(state.hits) >= rules.limit:
            state.cooldown_until = now + rules.cooldown
            return Decision(429, rules.cooldown)
        state.hits.append(now)
        return Decision(200)
