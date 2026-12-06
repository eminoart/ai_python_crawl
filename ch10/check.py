"""어제(기준)와 오늘 결과를 견줘 깨짐을 찾고 보고를 찍는다.

    python check.py                       오늘 news.csv를 기준과 견줌
    python check.py --news news_css.csv   다른 결과 파일(ch10 폴더 기준)
    python check.py --set-baseline        오늘 결과를 새 기준으로
기준이 없으면 오늘 결과가 검사를 통과할 때만 기준으로 저장한다.
종료 코드: 0 통과·기준 저장, 1 깨짐 의심, 2 검사 못 함(입력·사용법·오류)
"""
import argparse
import json
import re
import sys
import textwrap
from datetime import datetime
from pathlib import Path

import pandas as pd
from bs4 import BeautifulSoup

HERE = Path(__file__).parent  # 이 파일이 있는 폴더(ch10)
NEWS_PATH = HERE / "news.csv"
COMMENTS_PATH = HERE / "comments.csv"  # news.csv를 볼 때만 셈
BASELINE_PATH = HERE / "baseline.json"  # 기준 실행(어제)의 숫자
HISTORY_PATH = HERE / "check_log.csv"  # 검사할 때마다 한 줄씩
SAMPLE_PATH = HERE / "raw" / "list-1.html"  # collect_news.py가 받은 것
REQUIRED = ["제목", "날짜", "주소"]  # 비면 안 되는 칸
EMPTY_JUMP = 0.2  # 빈 값 비율이 20%p 넘게 오르면 '급증'
DATE_SHAPE = r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}"  # 2026-12-04 17:55
SAMPLE_LINES = 16  # 보고에 넣을 HTML 줄 수
SAMPLE_WIDTH = 70  # 한 줄 글자 수
BROKEN, NO_INPUT = 1, 2  # 종료 코드: 깨짐 의심, 입력 없음


def verdict(status):
    """상태 코드를 1장 fetch.py의 판정 이름으로."""
    if not str(status).isdigit():  # '연결 실패'처럼 응답이 없던 요청
        return "서버 오류·응답 없음"
    status = int(status)
    if status >= 500:
        return "서버 오류·응답 없음"
    if status == 429:
        return "너무 많이 요청함"
    if status >= 400:
        return "거부·없음"
    if status >= 300:
        return "이동함"
    return "정상"


def read_csv(path):
    """글자 그대로 읽는다. 내용이 없는 파일이면 빈 표."""
    try:
        return pd.read_csv(path, encoding="utf-8-sig", dtype=str,
                           keep_default_na=False)
    except pd.errors.EmptyDataError:
        return pd.DataFrame()


def column(news, name):
    """칸의 값들. 칸이 없으면 빈 목록."""
    return news[name] if name in news else pd.Series(dtype=str)


def empty_ratio(news, name):
    """칸의 빈 값 비율(0~1). 칸이 없거나 행이 없으면 1."""
    if name not in news or news.empty:
        return 1.0
    return float((news[name].str.strip() == "").mean())


def measure(news, comments):
    """결과의 숫자: 건수(참고)와 칸별 빈 값 비율."""
    counts = {"기사": len(news)}
    if "브랜드" in news:
        counts["새록 기사"] = int((news["브랜드"] == "True").sum())
    if comments is not None:
        counts["댓글"] = len(comments)
    empty = {name: empty_ratio(news, name) for name in REQUIRED}
    return {"건수": counts, "빈 값": empty}


def html_sample(path):
    """목록 1쪽의 <main> 앞부분(바뀐 구조를 보이려고)."""
    if not path.exists():
        return []
    soup = BeautifulSoup(path.read_bytes(), "lxml")
    main = soup.select_one("main") or soup.body or soup
    lines = []
    for line in main.decode_contents().splitlines():
        lines += textwrap.wrap(line, SAMPLE_WIDTH)  # 긴 줄은 접음
    return lines[:SAMPLE_LINES]


def stated_total(log):
    """목록 머리의 '총 1,234건'에서 숫자. 못 읽으면 None."""
    found = re.search(r"(\d[\d,]*)건", log.get("전체건수", ""))
    return int(found.group(1).replace(",", "")) if found else None


def compare(base, today):
    """기준과 오늘을 견준 줄들과 문제 목록. 기준이 없으면 '-'."""
    lines = ["건수(기준 → 오늘, 참고):"]  # 뉴스가 적은 날도 있어 판정 안 함
    for name, now in today["건수"].items():
        before = base.get("건수", {}).get(name, "-")
        lines.append(f"  {name} {before} → {now}")
    lines.append("빈 값 비율(기준 → 오늘):")
    problems = []
    for name, now in today["빈 값"].items():
        before = base.get("빈 값", {}).get(name)
        shown = "-" if before is None else f"{before:.0%}"
        word = ""
        if now - (before or 0.0) > EMPTY_JUMP:  # 기준이 없으면 0%와 견줌
            word = "많음" if before is None else "급증"
        lines.append(f"  {name} {shown} → {now:.0%} {word}".rstrip())
        if word:
            problems.append(f"{name} 빈 값 {word}")
    return lines, problems


def inspect(news, log):
    """오늘 결과만 보고 아는 문제: 전체 건수·날짜 모양·중복·응답."""
    lines, problems = [], []
    total = stated_total(log)
    shown = "못 읽음" if total is None else total
    lines.append(f"목록이 밝힌 전체 건수: {shown}")
    if news.empty:
        problems.append("모은 기사가 0건")
    if total is None:
        problems.append("목록 머리의 전체 건수를 못 읽음")
    elif total != len(news):
        problems.append(f"전체 {total}건과 모은 {len(news)}건이 다름")
    dates = column(news, "날짜")
    odd = dates[(dates != "") & ~dates.str.fullmatch(DATE_SHAPE)]
    lines.append(f"날짜 모양이 다른 값: {len(odd)}건")
    if len(odd):
        problems.append(f"날짜 모양이 다른 값 {len(odd)}건"
                        f"(예: {odd.iloc[0]!r})")
    urls = column(news, "주소")
    twice = int(urls[urls != ""].duplicated().sum())
    lines.append(f"중복 주소: {twice}건")
    if twice:
        problems.append(f"중복 주소 {twice}건")
    bad = sum(n for code, n in log.get("상태코드", {}).items()
              if verdict(code) != "정상")
    if bad:
        problems.append(f"정상이 아닌 응답 {bad}번")
    return lines, problems


def response_lines(log):
    """보고 첫 두 줄: 판정 이름별 횟수, 상태 코드별 횟수."""
    codes = log.get("상태코드", {})
    names = {}
    for code, n in codes.items():
        names[verdict(code)] = names.get(verdict(code), 0) + n
    joined = " · ".join(f"{name} {n}번" for name, n in names.items())
    plain = " · ".join(f"{code} {n}번" for code, n in codes.items())
    return [f"응답 판정: {joined or '기록 없음'}",
            f"상태 코드: {plain or '기록 없음'}"]


def load(news_path):
    """결과 파일과 짝 로그(news.csv면 댓글도). 없으면 종료 코드 2."""
    log_path = news_path.with_name(news_path.stem + "_log.json")
    for path in (news_path, log_path):
        if not path.exists():
            print(f"{path.name} 파일이 없습니다. 수집이 끝까지 돌았는지 "
                  "보세요.", file=sys.stderr)
            raise SystemExit(NO_INPUT)
    with_comments = news_path == NEWS_PATH and COMMENTS_PATH.exists()
    comments = read_csv(COMMENTS_PATH) if with_comments else None
    log = json.loads(log_path.read_text(encoding="utf-8"))
    return read_csv(news_path), comments, log


def save_baseline(today, log, news_path):
    record = {**today, "실행시각": log.get("실행시각", ""),
              "파일": news_path.name, "HTML 표본": html_sample(SAMPLE_PATH)}
    BASELINE_PATH.write_text(
        json.dumps(record, ensure_ascii=False, indent=1), encoding="utf-8")


def write_history(news_path, today, result):
    counts = today["건수"]
    row = {"검사시각": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
           "파일": news_path.name, "기사": counts["기사"],
           "새록 기사": counts.get("새록 기사", ""),  # 칸이 밀리지 않게
           "댓글": counts.get("댓글", ""),
           **{f"{name} 빈 값": f"{ratio:.0%}"
              for name, ratio in today["빈 값"].items()},
           "결과": result}
    pd.DataFrame([row]).to_csv(
        HISTORY_PATH, mode="a", header=not HISTORY_PATH.exists(),
        index=False, encoding="utf-8-sig")


def print_broken(news_path, problems, saving):
    print(f"결과: 깨짐 의심({len(problems)}가지)")
    print("\n".join("  - " + problem for problem in problems))
    if saving:
        print("기준은 저장하지 않았습니다(깨진 결과가 기준이 되지 않게).")
    print("원인 추정: (사람이 채움 — 아래 HTML 표본과 개발자도구로)")
    print(f"다음 할 일: {news_path.name}를 쓰지 말고, 바뀐 곳을 찾아 "
          "셀렉터를 고친 뒤 다시 수집·검사")
    sample = html_sample(SAMPLE_PATH)
    print(f"HTML 표본(collect_news.py가 받은 raw/{SAMPLE_PATH.name}, "
          f"<main> 앞 {len(sample)}줄):")
    print("\n".join("  " + line for line in sample) or "  (없음)")


def report(news_path, set_baseline=False):
    """보고를 찍고 종료 코드(0 통과·기준 저장, 1 깨짐 의심)를 돌려준다."""
    news, comments, log = load(news_path)
    today = measure(news, comments)
    print("\n".join(response_lines(log)))
    has_base = BASELINE_PATH.exists()
    base = {}  # 기준이 없으면 빈 값은 0%와 견줌
    if has_base:
        base = json.loads(BASELINE_PATH.read_text(encoding="utf-8"))
    saving = set_baseline or not has_base  # 기준은 사람이 정한다
    now = f"오늘: {log.get('실행시각', '?')} 실행 ({news_path.name})"
    if not has_base:
        print(f"기준: 없음(통과하면 오늘을 기준으로) / {now}")
    elif set_baseline:
        print(f"기준: 새로 정함(--set-baseline, 기존 기준 "
              f"{base['실행시각']} 실행) / {now}")
    else:
        print(f"기준: {base['실행시각']} 실행 / {now}")
    lines, problems = compare(base, today)
    more, found = inspect(news, log)
    print("\n".join(lines + more))
    problems += found
    if problems:
        print_broken(news_path, problems, saving)
        write_history(news_path, today, "깨짐 의심")
        return BROKEN
    if saving:
        save_baseline(today, log, news_path)
        print(f"결과: 기준 저장({news_path.name} → {BASELINE_PATH.name})")
        write_history(news_path, today, "기준 저장")
    else:
        print("결과: 통과")
        write_history(news_path, today, "통과")
    return 0


def main():
    parser = argparse.ArgumentParser(description="깨짐 감지 검사")
    parser.add_argument("--news", type=Path, default=NEWS_PATH,
                        help="견줄 결과 파일(ch10 폴더 기준, 기본 news.csv)")
    parser.add_argument("--set-baseline", action="store_true",
                        help="오늘 결과가 통과하면 새 기준으로 저장")
    args = parser.parse_args()
    news_path = HERE / args.news  # 절대 경로면 그대로
    if not news_path.exists() and args.news.exists():
        news_path = args.news.absolute()  # 'ch10/news_css.csv'도 받음
    # 0 통과·기준 저장 / 1 깨짐: 예약 실행·에이전트가 여기서 멈춤
    try:
        code = report(news_path, args.set_baseline)
    except Exception as error:  # 깨짐 의심(1)과 섞이지 않게 2로
        print(f"검사 중 오류: {type(error).__name__}: {error}"[:300],
              file=sys.stderr)
        code = NO_INPUT
    raise SystemExit(code)


if __name__ == "__main__":
    main()
