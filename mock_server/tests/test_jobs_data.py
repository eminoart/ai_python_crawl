"""9장 /jobs/ 데이터: 화면 글자와 검수용 정답(truth)이 맞는지.

연봉·경력 표기를 이 테스트 안의 작은 해석기로 다시 읽어 truth와
같은지 본다(정답을 손으로 잘못 적는 것을 막는다).
"""
import re
from collections import Counter

import pytest
from bs4 import BeautifulSoup

from mock_server.jobs import pages
from mock_server.jobs.data import (COMPANIES, POSTINGS, SKILL_NAMES,
                                   STYLES)
from mock_server.jobs.sessions import Session

PREFERRED_ONLY = {"Kubernetes", "Looker", "GA4"}


def canon(names):
    return [SKILL_NAMES[name] for name in names]


def manwon(text):
    """'4,000만' → 4000, '5천만' → 5000, '1억 2,000만' → 12000,
    '42,000,000원' → 4200, '350만' → 350."""
    text = text.replace(",", "").replace(" ", "")
    if text.endswith("원") and "만" not in text and "억" not in text:
        return int(text[:-1]) // 10_000
    total = 0
    found = re.fullmatch(r"(?:(\d+)억)?(?:(\d+)천)?(?:(\d+)백)?(\d+)?만?원?",
                         text)
    eok, cheon, baek, rest = found.groups()
    total += int(eok or 0) * 10_000
    total += int(cheon or 0) * 1_000 + int(baek or 0) * 100
    total += int(rest or 0)
    return total


def read_salary(text):
    if re.search(r"면접|내규|협의$|경력에 따라", text):
        return ("none", None, None)
    kind = "monthly" if text.startswith("월") else "annual"
    body = re.sub(r"\(.*\)", "", text)
    body = re.sub(r"^(연봉|연|월)\s*", "", body)
    body = body.replace("이상", "").strip()
    low, _, high = body.partition("~")
    if not high:
        high = None if "이상" in text else low
    unit = "원" if body.endswith("원") and "만" not in body else "만 원"
    if unit == "만 원" and not re.search("[만억]", low):
        low += "만"
    low_value = manwon(low.strip())
    high_value = manwon(high.strip()) if high else None
    if kind == "monthly":
        low_value *= 12
        high_value = high_value * 12 if high_value else None
    return (kind, low_value, high_value)


def read_career(text):
    if text.startswith("신입") and "경력" not in text:
        return (0, 0) if text == "신입" else (0, None)
    if "무관" in text or text == "신입·경력":
        return (0, None)
    numbers = [int(n) for n in re.findall(r"\d+", text)]
    if len(numbers) == 2:
        return tuple(numbers)
    return (numbers[0], None)


def detail_soup(job):
    session = Session("demo", 0)
    response = pages.posting(job, session)
    return BeautifulSoup(response.body.decode("utf-8"), "lxml")


def test_counts_and_ids():
    ids = [job["id"] for job in POSTINGS]
    assert ids == [f"j{n:03d}" for n in range(1, 31)]
    assert all(job["company"] in COMPANIES for job in POSTINGS)
    assert all(job["style"] in STYLES for job in POSTINGS)
    assert Counter(job["style"] for job in POSTINGS) == {
        "list_a": 4, "list_b": 3, "list_c": 3, "prose": 5,
        "bracket": 5, "tagged": 5, "table": 5}


@pytest.mark.parametrize("job", POSTINGS, ids=lambda job: job["id"])
def test_truth_matches_text(job):
    assert read_salary(job["salary"]) == job["truth"]["salary"]
    assert read_career(job["career"]) == job["truth"]["career"]


@pytest.mark.parametrize("job", POSTINGS, ids=lambda job: job["id"])
def test_detail_shows_everything(job):
    soup = detail_soup(job)
    text = soup.select_one("section.description").get_text()
    for name in job["skills"] + job["preferred"]:
        assert name in text
    assert job["salary"] in text
    assert job["career"] in text
    for duty in job["duties"]:
        assert duty in text


def test_required_and_preferred_do_not_overlap():
    for job in POSTINGS:
        must, nice = set(canon(job["skills"])), set(canon(job["preferred"]))
        assert not must & nice, job["id"]
        assert job["preferred"], job["id"]


def test_preferred_only_skills():
    required = Counter(s for job in POSTINGS for s in canon(job["skills"]))
    preferred = Counter(s for job in POSTINGS
                        for s in canon(job["preferred"]))
    assert not PREFERRED_ONLY & set(required)
    assert {name: preferred[name] for name in PREFERRED_ONLY} == {
        "Kubernetes": 6, "Looker": 3, "GA4": 6}


def test_skill_numbers_for_the_chapter():
    """「분석 한 장면」 숫자: 필수 기술(이름을 맞춘 뒤) 상위 10."""
    required = Counter(s for job in POSTINGS for s in canon(job["skills"]))
    top = required.most_common(11)
    assert dict(top[:10]) == {
        "SQL": 25, "Python": 24, "Excel": 9, "Airflow": 5, "Tableau": 4,
        "Spark": 4, "R": 3, "PyTorch": 3, "Kafka": 3, "AWS": 3}
    assert top[10][1] == 2  # 11위는 2건(10위와 겹치지 않음)
    # 우대까지 섞어 세면 우대에만 나오는 GA4·Kubernetes가 10위 안에
    mixed = Counter(s for job in POSTINGS
                    for s in canon(job["skills"] + job["preferred"]))
    assert {"GA4", "Kubernetes"} <= {name for name, _ in
                                    mixed.most_common(10)}
    # 이름을 맞추지 않고 세면 Python이 넷으로 갈린다
    raw = Counter(n for job in POSTINGS for n in job["skills"]
                  if SKILL_NAMES[n] == "Python")
    assert raw == {"Python": 15, "파이썬": 7, "python": 1, "Python3": 1}
    shown = {n for job in POSTINGS for n in job["skills"]}
    assert {"SQL", "sql", "AWS", "아마존 웹 서비스(AWS)"} <= shown


def test_salary_mix():
    kinds = Counter(job["truth"]["salary"][0] for job in POSTINGS)
    assert kinds == {"annual": 17, "monthly": 6, "none": 7}
    texts = [job["salary"] for job in POSTINGS]
    assert "월 350만 원" in texts and "면접 후 결정" in texts
    assert any(t.endswith("원") and "만" not in t for t in texts)  # 원 단위


def test_markers_differ_by_style():
    seen = {}
    for job in POSTINGS:
        text = detail_soup(job).select_one("section.description").text
        seen.setdefault(job["style"], text)
    assert "우대 사항" in seen["list_a"]
    assert "이런 분이면 더 좋아요" in seen["list_b"]
    assert "[우대 역량]" in seen["list_c"]
    assert "우대합니다" in seen["prose"]
    assert "(우대)" in seen["bracket"] and "(필수)" in seen["bracket"]
    assert "(우대)" in seen["tagged"] and "(필수)" not in seen["tagged"]
    assert "우대 기술" in seen["table"]
