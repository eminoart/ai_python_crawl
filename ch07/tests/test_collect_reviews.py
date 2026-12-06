"""collect_reviews.py: 리뷰 많은 5개 고르기, has_more로 멈추기, 표본 사본."""
import inspect
import json
from urllib.robotparser import RobotFileParser

import pandas as pd
import pytest
import requests

import collect_products
import collect_reviews
from conftest import CH07, point_products, serve

SAMPLE = CH07 / "data" / "reviews_sample.json"


def point_reviews(monkeypatch, base, folder):
    monkeypatch.setattr(collect_reviews, "API_URL",
                        base + "/shop/api/reviews/")
    monkeypatch.setattr(collect_reviews, "ROBOTS_URL",
                        base + "/robots.txt")
    monkeypatch.setattr(collect_reviews, "PAUSE", 0)
    monkeypatch.setattr(collect_reviews, "PRODUCTS_CSV",
                        folder / "products.csv")
    monkeypatch.setattr(collect_reviews, "JSON_PATH",
                        folder / "reviews_raw.json")


def write_products(folder, counts):
    rows = [{"상품번호": pid, "리뷰수": n} for pid, n in counts.items()]
    pd.DataFrame(rows).to_csv(folder / "products.csv", index=False,
                              encoding="utf-8-sig")


@pytest.fixture(scope="module")
def collected(site, tmp_path_factory):
    """practice-site의 실제 숫자로 products.csv를 만들고 리뷰를 받는다."""
    folder = tmp_path_factory.mktemp("reviews")
    base, log = site
    with pytest.MonkeyPatch.context() as monkeypatch:
        point_products(monkeypatch, collect_products, base, folder)
        collect_products.main()
        point_reviews(monkeypatch, base, folder)
        start = len(log)
        collect_reviews.main()
    rows = json.loads((folder / "reviews_raw.json").read_text("utf-8"))
    return rows, log[start:]


def test_picks_top5_with_p001(collected):
    rows, _ = collected
    counts = {}
    for row in rows:
        counts[row["product_id"]] = counts.get(row["product_id"], 0) + 1
    assert counts == {"p001": 48, "p051": 48, "p058": 48, "p074": 48,
                      "p021": 46}
    assert len(rows) == 238


def test_stops_on_has_more_without_extra_request(collected):
    _, log = collected
    assert log[0] == "/robots.txt"  # API보다 robots.txt를 먼저
    for pid in ["p001", "p051", "p058", "p074", "p021"]:
        asked = [p for p in log if f"/reviews/{pid}/" in p]
        assert asked == [f"/shop/api/reviews/{pid}/{n}.json"
                         for n in (1, 2, 3)]  # 4.json은 부르지 않음


def test_review_fields_and_unique_ids(collected):
    rows, _ = collected
    assert all(list(r) == ["id", "rating", "body", "product_id"]
               for r in rows)
    assert len({r["id"] for r in rows}) == len(rows)
    assert all(1 <= r["rating"] <= 5 for r in rows)
    assert rows[0]["id"] == "r0026" and rows[0]["product_id"] == "p001"


def test_sample_copy_matches_collected(collected):
    rows, _ = collected
    assert json.loads(SAMPLE.read_text(encoding="utf-8")) == rows


def test_output_lines(site, tmp_path, monkeypatch, capsys):
    base, _ = site
    write_products(tmp_path, {"p001": 48, "p002": 29, "p003": 5})
    monkeypatch.setattr(collect_reviews, "TOP_N", 2)
    point_reviews(monkeypatch, base, tmp_path)
    collect_reviews.main()
    lines = capsys.readouterr().out.splitlines()
    assert lines[:2] == [
        "p001: 리뷰 48개 (목록 48개) / 멈춘 이유: has_more 거짓(3쪽)",
        "p002: 리뷰 29개 (목록 29개) / 멈춘 이유: has_more 거짓(2쪽)",
    ]
    assert lines[2].startswith("상품 2개, 리뷰 77개, 약 ")
    assert lines[3:] == ["리뷰 수가 목록과 다른 상품: []",
                         "저장: reviews_raw.json"]


def write_api(folder, pid, pages):
    """pages: [(리뷰 수, has_more), ...] 순서대로 1.json, 2.json …"""
    number_id = 0
    for number, (count, has_more) in enumerate(pages, start=1):
        reviews = []
        for _ in range(count):
            number_id += 1
            reviews.append({"id": f"x{number_id}", "rating": 3,
                            "date": "2026-12-01", "option": "-",
                            "body": "본문"})
        data = {"product_id": pid, "page": number, "per_page": 20,
                "total": 0, "has_more": has_more, "reviews": reviews}
        path = folder / "shop/api/reviews" / pid / f"{number}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data), encoding="utf-8")


def fetch(monkeypatch, site_dir, pid, robots_lines=()):
    robots = RobotFileParser()
    robots.parse(list(robots_lines))  # 빈 목록이면 모두 허용
    with serve(site_dir) as (base, log):
        monkeypatch.setattr(collect_reviews, "API_URL",
                            base + "/shop/api/reviews/")
        monkeypatch.setattr(collect_reviews, "PAUSE", 0)
        with requests.Session() as session:
            reviews, reason = collect_reviews.fetch_reviews(
                session, robots, pid)
    return reviews, reason, log


def test_has_more_false_stops_even_if_more_files(tmp_path, monkeypatch):
    # 3.json이 있어도 2쪽 has_more가 거짓이면 부르지 않는다
    write_api(tmp_path, "q1", [(20, True), (5, False), (20, False)])
    reviews, reason, log = fetch(monkeypatch, tmp_path, "q1")
    assert (len(reviews), reason) == (25, "has_more 거짓(2쪽)")
    assert not any(p.endswith("/3.json") for p in log)


def test_empty_page_stops(tmp_path, monkeypatch):
    write_api(tmp_path, "q2", [(20, True), (0, True)])
    reviews, reason, _ = fetch(monkeypatch, tmp_path, "q2")
    assert (len(reviews), reason) == (20, "빈 쪽")


def test_max_pages_stops(tmp_path, monkeypatch):
    write_api(tmp_path, "q3", [(1, True)] * 4)
    monkeypatch.setattr(collect_reviews, "MAX_PAGES", 3)
    reviews, reason, log = fetch(monkeypatch, tmp_path, "q3")
    assert (len(reviews), reason) == (3, "MAX_PAGES(3)에 닿음")
    assert not any(p.endswith("/4.json") for p in log)


def test_robots_blocked_api_is_not_requested(tmp_path, monkeypatch):
    write_api(tmp_path, "q4", [(20, True), (5, False)])
    blocked = ["User-agent: *", "Disallow: /shop/api/"]
    reviews, reason, log = fetch(monkeypatch, tmp_path, "q4", blocked)
    assert (reviews, reason) == ([], "robots.txt가 막은 주소")
    assert log == []  # 막힌 주소는 요청하지 않음


def test_read_robots_same_as_collect_products():
    assert (inspect.getsource(collect_reviews.read_robots)
            == inspect.getsource(collect_products.read_robots))
    assert collect_reviews.ROBOTS_URL == collect_products.ROBOTS_URL
