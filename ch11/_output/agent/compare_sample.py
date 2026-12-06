"""(검증 기록용, 독자 코드 아님) 사람이 하는 대조를 글로 남긴다.

    python compare_sample.py <결과 폴더> <서버 주소>
① 목록 머리가 밝힌 전체 건수와 모은 건수 ② 표본 5건마다 기사 쪽을
열어 제목·날짜가 같은지 ③ 그 기사가 저장된 목록 쪽(raw/list-N.html)의
기사 카드(data-article-id)에 있는지. 책에서 독자는 브라우저로 한다.
"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd
import requests
from bs4 import BeautifulSoup


def page_facts(url):
    soup = BeautifulSoup(requests.get(url, timeout=10).content, "lxml")
    title = soup.select_one("[data-field=title]")
    when = soup.select_one(".view-info time[datetime]")
    shown = ""
    if when is not None:
        moment = datetime.fromisoformat(when["datetime"])
        shown = moment.strftime("%Y-%m-%d %H:%M")
    return (title.get_text(strip=True) if title else ""), shown


def listed_ids(folder):
    ids = set()
    for path in sorted((folder / "raw").glob("list-*.html")):
        soup = BeautifulSoup(path.read_bytes(), "lxml")
        ids |= {card["data-article-id"]
                for card in soup.select("[data-article-id]")}
    return ids


def main():
    folder, base = Path(sys.argv[1]), sys.argv[2]
    news = pd.read_csv(folder / "news.csv", dtype=str,
                       keep_default_na=False, encoding="utf-8-sig")
    log = json.loads((folder / "news_log.json").read_text("utf-8"))
    found = re.search(r"(\d+)건", log.get("전체건수", ""))
    stated = int(found.group(1)) if found else None
    mark = "같음" if stated == len(news) else "다름"
    print(f"① 전체 건수: 목록 머리 {stated} / 모은 기사 {len(news)} → {mark}")
    sample = pd.read_csv(folder / "sample.csv", dtype=str,
                         keep_default_na=False, encoding="utf-8-sig")
    ids = listed_ids(folder)
    print(f"② 표본 {len(sample)}건 원문 대조(기사 쪽을 다시 열어 봄)")
    ok = 0
    for _, row in sample.iterrows():
        if not row["주소"]:
            print(f"  ✗ (기사id 없음) '{row['제목'][:24]}' — 주소가 비어"
                  " 원문을 열 수 없음(목록의 기사 카드가 아님)")
            continue
        url = row["주소"].replace("http://localhost:8800", base)
        title, when = page_facts(url)
        same = title == row["제목"] and when == row["날짜"]
        in_list = row["기사id"] in ids
        ok += same and in_list
        print(f"  {'✓' if same and in_list else '✗'} {row['기사id']} "
              f"제목 {'같음' if title == row['제목'] else '다름'} · "
              f"날짜 {row['날짜']} / 원문 {when} · "
              f"목록 카드 {'있음' if in_list else '없음'}")
    print(f"③ 표본 {ok}/{len(sample)}건 원문과 같음")


if __name__ == "__main__":
    main()
