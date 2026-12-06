"""요청 제한 규칙(limiter.py)을 가짜 시계로 확인한다."""
from mock_server.limiter import RateLimiter, Rules

from conftest import FakeClock


def statuses(limiter, count, step=0.0, client="a"):
    result = []
    for _ in range(count):
        result.append(limiter.check(client).status)
        limiter.clock.advance(step)
    return result


def make():
    return RateLimiter(clock=FakeClock())


def test_default_numbers():
    assert Rules() == Rules(window=10, limit=20, cooldown=10,
                            ignore_limit=5, ban=60)


def test_burst_goes_200_then_429_then_403():
    assert statuses(make(), 27) == [200] * 20 + [429] * 5 + [403] * 2


def test_first_429_says_retry_after_10():
    limiter = make()
    statuses(limiter, 20)
    decision = limiter.check("a")
    assert (decision.status, decision.retry_after) == (429, 10)


def test_retry_after_counts_down():
    limiter = make()
    statuses(limiter, 21)
    limiter.clock.advance(2.5)
    assert limiter.check("a").retry_after == 8  # 남은 7.5초 → 올림


def test_waiting_retry_after_gives_200_again():
    limiter = make()
    statuses(limiter, 21)
    limiter.clock.advance(10)
    assert limiter.check("a").status == 200


def test_one_second_pause_is_never_blocked():
    assert set(statuses(make(), 100, step=1.0)) == {200}


def test_half_second_pause_is_still_fine():
    assert set(statuses(make(), 100, step=0.5)) == {200}


def test_faster_than_that_meets_429():
    assert 429 in statuses(make(), 30, step=0.4)


def test_following_retry_after_never_reaches_403():
    limiter = make()
    seen = []
    for _ in range(100):
        decision = limiter.check("a")
        seen.append(decision.status)
        if decision.status == 429:
            limiter.clock.advance(decision.retry_after)
        else:
            limiter.clock.advance(0.01)  # 쉬지 않고 바로 다음 요청
    assert 403 not in seen
    assert seen.count(200) > 50


def test_ban_lasts_60_seconds():
    limiter = make()
    statuses(limiter, 26)
    limiter.clock.advance(59)
    assert limiter.check("a").status == 403
    limiter.clock.advance(1)
    assert limiter.check("a").status == 200


def test_403_has_no_retry_after():
    limiter = make()
    statuses(limiter, 25)
    assert limiter.check("a").retry_after is None


def test_clients_are_counted_separately():
    limiter = make()
    statuses(limiter, 26, client="a")
    assert limiter.check("b").status == 200


def test_reset_forgets_everything():
    limiter = make()
    statuses(limiter, 26)
    limiter.reset()
    assert limiter.check("a").status == 200
