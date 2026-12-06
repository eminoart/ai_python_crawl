"""/shop/(7장·부록 무대)의 숫자가 서로 맞는지 표준 라이브러리로 확인한다.

목록 쪽 수·상품 수, 목록과 상세의 리뷰 수·평점, 리뷰 API의 쪽 나눔이
서로 어긋나지 않는지 본다. 페이지를 바꾸면(make_shop.py) 다시 돌린다.
"""
import json
import re
from html.parser import HTMLParser
from pathlib import Path

SHOP = Path(__file__).with_name("shop")
LAST_PAGE = 10
PER_PAGE = 12
TOTAL = 115
REVIEWS_PER_PAGE = 20
PAGER_SIZE = 5  # 번호 창에 보이는 번호 수(7장 '조용히 틀리는' 장면)


class ClassText(HTMLParser):
    """class별 글자와 data-product-id를 모은다(이 사이트 구조 전용)."""

    def __init__(self):
        super().__init__()
        self.stack = []
        self.texts = {}
        self.product_ids = []
        self.links = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = (attrs.get("class") or "").split()
        if "data-product-id" in attrs and "product" in classes:
            self.product_ids.append(attrs["data-product-id"])
        if tag == "a":
            self.links.append((classes, attrs.get("href")))
        self.stack.append(classes)
        for name in classes:
            self.texts.setdefault(name, []).append("")

    def handle_endtag(self, tag):
        if self.stack:
            self.stack.pop()

    def handle_data(self, data):
        for classes in self.stack:
            for name in classes:
                self.texts[name][-1] += data


def parse(path):
    parser = ClassText()
    parser.feed(path.read_text(encoding="utf-8"))
    return parser


def reviews_of(product_id):
    pages, number = [], 1
    while True:
        path = SHOP / "api" / "reviews" / product_id / f"{number}.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        pages.append(data)
        if not data["has_more"]:
            return pages
        number += 1


def all_products():
    for number in range(1, LAST_PAGE + 1):
        yield from parse(SHOP / "list" / f"{number}.html").product_ids


def test_list_pages_and_counts():
    assert not (SHOP / "list" / f"{LAST_PAGE + 1}.html").exists()
    sizes = []
    for number in range(1, LAST_PAGE + 1):
        page = parse(SHOP / "list" / f"{number}.html")
        sizes.append(len(page.product_ids))
        assert page.texts["total"] == [f"총 {TOTAL}개 상품 · 등록순"]
        assert page.texts["page-info"] == [f"{number} / {LAST_PAGE}쪽"]
        has_next = any("next" in c for c, _ in page.links)
        assert has_next == (number < LAST_PAGE)
    assert sizes == [PER_PAGE] * (LAST_PAGE - 1) + [TOTAL % PER_PAGE]
    ids = list(all_products())
    assert len(ids) == len(set(ids)) == TOTAL


def pager_of(number):
    """number쪽 아래 번호 창: (번호 링크 쪽들, 이전 href, 다음 href)."""
    page = parse(SHOP / "list" / f"{number}.html")
    pages, prev, after = [], None, None
    for classes, href in page.links:
        if "page" in classes:
            pages.append(int(href.removesuffix(".html")))
        if "prev" in classes:
            prev = href
        if "next" in classes:
            after = href
    assert page.texts["current"] == [str(number)]
    return pages, prev, after


def test_pager_window_shows_five_numbers():
    # 1~5쪽은 1~5, 6~10쪽은 6~10만 보인다. 이전·다음은 한 쪽씩
    for number in range(1, LAST_PAGE + 1):
        pages, prev, after = pager_of(number)
        first = (number - 1) // PAGER_SIZE * PAGER_SIZE + 1
        window = list(range(first, first + PAGER_SIZE))
        assert sorted(pages + [number]) == window
        assert prev == (f"{number - 1}.html" if number > 1 else None)
        expected = f"{number + 1}.html" if number < LAST_PAGE else None
        assert after == expected


def test_number_links_alone_stop_at_page_five():
    # 번호 링크만 따라가면(어느 쪽에서 모아도) 5쪽·60개에서 끝난다
    seen, todo = set(), [1]
    while todo:
        number = todo.pop()
        if number in seen:
            continue
        seen.add(number)
        todo += pager_of(number)[0]
    assert sorted(seen) == [1, 2, 3, 4, 5]
    ids = []
    for number in sorted(seen):
        ids += parse(SHOP / "list" / f"{number}.html").product_ids
    assert len(ids) == PER_PAGE * PAGER_SIZE == 60


def test_list_matches_detail_and_api():
    for number in range(1, LAST_PAGE + 1):
        page = parse(SHOP / "list" / f"{number}.html")
        counts = page.texts["review-count"]
        for product_id, count_text in zip(page.product_ids, counts):
            detail = parse(SHOP / "item" / f"{product_id}.html")
            pages = reviews_of(product_id)
            reviews = [r for p in pages for r in p["reviews"]]
            assert count_text == f"리뷰 {len(reviews)}"
            assert detail.texts["count"] == [str(len(reviews))]
            assert pages[0]["total"] == len(reviews)
            if reviews:
                ratings = [r["rating"] for r in reviews]
                avg = f"{sum(ratings) / len(ratings) + 1e-9:.1f}"
                assert detail.texts["avg"] == [avg]


def test_review_api_paging():
    seen = set()
    for product_id in all_products():
        pages = reviews_of(product_id)
        for number, data in enumerate(pages, start=1):
            assert data["page"] == number
            assert data["per_page"] == REVIEWS_PER_PAGE
            if data["has_more"]:
                assert len(data["reviews"]) == REVIEWS_PER_PAGE
            for review in data["reviews"]:
                assert review["id"] not in seen
                seen.add(review["id"])
                assert 1 <= review["rating"] <= 5
        after = SHOP / "api" / "reviews" / product_id
        assert not (after / f"{len(pages) + 1}.json").exists()


def test_no_outside_links_or_contacts():
    contact = re.compile(r"@|\d{2,3}-\d{3,4}-\d{4}|https?://")
    for path in SHOP.rglob("*"):
        if path.suffix in (".html", ".json"):
            assert not contact.search(path.read_text(encoding="utf-8"))
