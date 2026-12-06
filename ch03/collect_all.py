"""목록을 끝 쪽까지 넘기며 상세 페이지 HTML을 raw/에 저장한다."""
import time
from pathlib import Path
from urllib.parse import urljoin
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

START_URL = "https://crawlingstudy-dd3c9.web.app/03/"
ROBOTS_URL = "https://crawlingstudy-dd3c9.web.app/robots.txt"
USER_AGENT = "my-crawler/1.0 (+https://example.com/contact)"
TIMEOUT = 10  # 초
PAUSE = 1  # 요청 사이에 쉬는 초
MAX_PAGES = 10  # 목록을 넘길 최대 쪽수
RAW_DIR = Path(__file__).parent / "raw"  # 이 파일 옆 raw 폴더


def read_robots(session):
    response = session.get(ROBOTS_URL, timeout=TIMEOUT)
    status = response.status_code
    robots = RobotFileParser()
    if status == 200:
        text = response.content.decode("utf-8")  # 표준이 UTF-8
        robots.parse(text.splitlines())
    elif status in (401, 403) or status >= 500:
        robots.parse(["User-agent: *", "Disallow: /"])  # 모두 막음
    else:
        robots.parse([])  # 404 등 robots.txt 없음: 모두 허용
    return robots


def collect_links(session, robots):
    """'다음' 링크를 따라가며 목록의 링크를 모은다."""
    links = []
    url = START_URL
    for page in range(1, MAX_PAGES + 1):
        if not robots.can_fetch(USER_AGENT, url):
            print("건너뜀(robots.txt):", url)
            return links, page - 1  # 받은 목록 쪽 수
        time.sleep(PAUSE)
        response = session.get(url, timeout=TIMEOUT)
        response.raise_for_status()  # 목록을 못 받으면 멈춤
        soup = BeautifulSoup(response.content, "lxml")
        found = soup.select(".apt-list a")
        print(f"목록 {page}쪽: 링크 {len(found)}개")
        base = response.url  # 이동을 거친 뒤의 주소
        links += [urljoin(base, a["href"]) for a in found]  # 절대 주소로
        next_link = soup.select_one("a.next")
        if next_link is None:
            return links, page  # 마지막 쪽
        url = urljoin(base, next_link["href"])
    print(f"MAX_PAGES({MAX_PAGES})에서 멈춤: 남은 쪽이 있을 수 있음")
    return links, MAX_PAGES


def save_detail(session, url):
    time.sleep(PAUSE)
    response = session.get(url, timeout=TIMEOUT)
    file_name = url.split("/")[-1]  # 예: a01.html
    print(response.status_code, file_name)
    if response.status_code == 200:  # 404 등은 저장 없이 다음으로
        (RAW_DIR / file_name).write_bytes(response.content)


def main():
    started = time.time()
    RAW_DIR.mkdir(exist_ok=True)
    for old in RAW_DIR.iterdir():  # 지난 실행에서 받은 파일 지우기
        old.unlink()
    with requests.Session() as session:
        session.headers["User-Agent"] = USER_AGENT
        robots = read_robots(session)
        links, pages = collect_links(session, robots)
        allowed = [url for url in links
                   if robots.can_fetch(USER_AGENT, url)]
        skipped = [url for url in links if url not in allowed]
        for url in skipped:
            print("건너뜀(robots.txt):", url)
        # 목록 순서 그대로(중복 포함) 남겨 정제 단계에서 셈
        list_file = RAW_DIR / "links.txt"
        list_file.write_text("\n".join(allowed), encoding="utf-8")
        unique = list(dict.fromkeys(allowed))  # 순서를 지키며 중복 빼기
        for url in unique:
            save_detail(session, url)
    seconds = time.time() - started
    print(f"요청 {1 + pages + len(unique)}번, 약 {seconds:.0f}초")
    print(f"상세 링크 {len(allowed)}개, 중복을 빼면 {len(unique)}개")
    print("건너뛴 주소:", skipped)


if __name__ == "__main__":
    main()
