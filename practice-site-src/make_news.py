"""연습 사이트 /news/v1/·/news/v2/(10장 비교용 정적 사본)를 만든다.

로컬 모의 서버의 /news/ 무대(code/mock_server/news/)가 그리는 화면을
두 레이아웃 그대로 code/practice-site/news/에 쓴다. 독자는 두 사본을
브라우저 탭 두 개로 나란히 열어 개발자도구로 구조를 비교한다. 실습
수집은 모의 서버에서 한다(이 사본은 비교용).

    python code/practice-site-src/make_news.py

화면 글자는 모의 서버와 같고 주소만 다르다(/news/v1/page2.html처럼
정적 파일 이름). 댓글 JSON은 두 사본이 함께 쓴다(/news/api/…).
손으로 고치지 않고 이 스크립트로 다시 만든다.
"""
import shutil
import sys
from pathlib import Path

CODE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE_DIR))

from mock_server.news import LAYOUTS, NewsSite  # noqa: E402
from mock_server.news.common import (  # noqa: E402
    NEWS_STYLE, SITE_NAME)
from mock_server.web import page  # noqa: E402

OUT_DIR = CODE_DIR / "practice-site" / "news"
INDEX_BODY = """<h1>뉴스 레이아웃 비교용 사본</h1>
<p>이 책의 10장에서 쓰는 가상 뉴스
사이트의 두 모습입니다. 같은 기사를 개편 전(v1)과 개편 뒤(v2)
레이아웃으로 그렸습니다. 두 탭에 나란히 열고 개발자도구로 구조를
비교해 보세요.</p>
<ul class="layouts">
<li><a href="/news/v1/">v1: 개편 전</a></li>
<li><a href="/news/v2/">v2: 개편 뒤</a></li>
</ul>
<p>수집 실습은 내 PC에 띄운 모의 서버(<code>http://localhost:8800/news/</code>)
에서 합니다. 이 사본은 비교용입니다.</p>"""
FOOTER = ("언론사·기사·인물·회사·브랜드·댓글은 모두 실습용으로 지어낸 "
          "것입니다.")


def photo_css(site):
    """정적 사본에만: 기사마다 보도사진 느낌의 가상 사진(make_images.py).

    모의 서버에는 이 파일들이 없으므로 서버 화면은 SVG 그림 그대로다.
    """
    rules = []
    for article in site.articles:
        aid = article["id"]
        rules.append(f'[data-article-id="{aid}"],\n'
                     f'.related .card:has(a[href$="/{aid}.html"]) '
                     f'{{ --pic: url("/assets/img/news/{aid}.webp") '
                     "center / cover no-repeat; }")
    return ("\n".join(rules) + "\n").encode("utf-8")


HOME_LINK = b'<script src="/assets/home-link.js" defer></script>\n'


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def build():
    """{news/ 아래 상대 경로: 바이트}를 만든다(테스트도 이것을 씀)."""
    site = NewsSite()
    files = {"index.html": page("비교용 사본", INDEX_BODY, SITE_NAME,
                                FOOTER, NEWS_STYLE).encode("utf-8")}
    photos = photo_css(site)
    for layout in sorted(LAYOUTS):
        for name, data in site.static_files(layout).items():
            data = data.replace(b"</style>", photos + b"</style>", 1)
            files[f"{layout}/{name}"] = data
    for name in files:  # 연습 사이트 홈 버튼(배포 사본에만, 모의 서버에는 없음)
        if name.endswith(".html"):
            files[name] = files[name].replace(b"</body>", HOME_LINK + b"</body>", 1)
    files.update(site.api_files())
    return files


def main():
    if OUT_DIR.exists():
        shutil.rmtree(OUT_DIR)  # 지난 사본을 지우고 새로 쓴다
    files = build()
    for name, data in files.items():
        write(OUT_DIR / name, data)
    print(f"{len(files)}개 파일을 {OUT_DIR}에 썼습니다.")


if __name__ == "__main__":
    main()
