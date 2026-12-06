"""Retry-After 두 형식(초·HTTP 날짜)과 기다릴 시간 계산."""
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime

import pytest
import requests

from collect_quotes import retry_after_seconds, wait_seconds


def http_date(seconds_from_now, usegmt=True):
    when = datetime.now(timezone.utc) + timedelta(seconds=seconds_from_now)
    return format_datetime(when.replace(microsecond=0), usegmt=usegmt)


def response_with(headers):
    response = requests.Response()
    response.status_code = 429
    response.headers.update(headers)
    return response


@pytest.mark.parametrize("value, expected", [
    ("10", 10), ("0", 0), ("120", 120), (" 7 ", 7), ("-5", 0)])
def test_seconds_form(value, expected):
    assert retry_after_seconds(value) == expected


def test_date_form_gmt():
    seconds = retry_after_seconds(http_date(30))
    assert 28 <= seconds <= 30


def test_date_form_minus_zero_has_no_timezone():
    # '-0000'이면 parsedate_to_datetime이 시간대 없는 값을 준다
    value = http_date(30, usegmt=False).replace("+0000", "-0000")
    assert value.endswith("-0000")
    assert 28 <= retry_after_seconds(value) <= 30


def test_rfc_example_date_in_past_is_zero():
    assert retry_after_seconds("Fri, 31 Dec 1999 23:59:59 GMT") == 0


@pytest.mark.parametrize("value", ["soon", "10.5", "", "1분"])
def test_unreadable_value_is_none(value):
    assert retry_after_seconds(value) is None


def test_int_alone_breaks_on_date_form():
    # 검수 포인트: int()만 쓰는 코드는 날짜형에서 깨진다
    with pytest.raises(ValueError):
        int("Fri, 31 Dec 1999 23:59:59 GMT")


def test_wait_uses_retry_after_first():
    assert wait_seconds(response_with({"Retry-After": "10"}), 0) == 10
    seconds = wait_seconds(response_with({"Retry-After": http_date(5)}), 2)
    assert 3 <= seconds <= 5


@pytest.mark.parametrize("attempt, low", [(0, 1), (1, 2), (2, 4)])
def test_backoff_doubles_with_jitter(attempt, low):
    for _ in range(50):
        seconds = wait_seconds(response_with({}), attempt)
        assert low <= seconds <= low + 1


def test_unreadable_retry_after_falls_back_to_backoff():
    seconds = wait_seconds(response_with({"Retry-After": "soon"}), 1)
    assert 2 <= seconds <= 3
