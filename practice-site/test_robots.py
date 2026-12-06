"""robots.txt 초안이 의도대로 읽히는지 표준 라이브러리로 확인한다."""
from pathlib import Path
from urllib.robotparser import RobotFileParser

ROBOTS = Path(__file__).with_name("robots.txt")
SITE = "https://crawlingstudy-dd3c9.web.app"


def make_parser():
    parser = RobotFileParser()
    parser.parse(ROBOTS.read_text(encoding="utf-8").splitlines())
    return parser


def test_practice_pages_allowed():
    parser = make_parser()
    for path in ["/", "/01/", "/02/", "/03/", "/06/", "/shop/"]:
        assert parser.can_fetch("my-crawler/1.0", SITE + path)


def test_example_paths_disallowed():
    parser = make_parser()
    for path in ["/private/", "/private/a.html", "/admin/"]:
        assert not parser.can_fetch("my-crawler/1.0", SITE + path)


def test_no_crawl_delay_directive():
    # 요청 간격은 주석으로만 둔다(RFC 9309에 없는 항목)
    parser = make_parser()
    assert parser.crawl_delay("my-crawler/1.0") is None
