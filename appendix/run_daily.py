"""7장 collect_products.py를 하루 한 번 돌려 날짜 폴더에 남긴다.

data/<날짜>/raw/에 받은 목록 HTML을 남기고, 검사를 통과하면
data/<날짜>/products.csv를 저장한다. 실행마다 logs/run_log.csv에
한 줄을 더한다. 종료 코드: 0 통과, 1 깨짐 의심, 2 수집 못 함
"""
from collections import Counter
from datetime import datetime
from pathlib import Path

import pandas as pd
import requests

import collect_products as shop  # 7장 파일(이 폴더에 복사)

HERE = Path(__file__).parent
DATA_DIR = HERE / "data"  # 날짜별 폴더를 둘 곳
LOG_PATH = HERE / "logs" / "run_log.csv"  # 실행마다 한 줄
LOG_COLUMNS = ["시작", "끝", "폴더", "받은 쪽", "멈춘 이유", "상태 코드",
               "상품", "페이지 총", "상품명 빈 값", "평점 빈 값", "결과",
               "메모"]
SUMMARY = ["상품", "페이지 총", "상품명 빈 값", "평점 빈 값"]
TIME_FORMAT = "%Y-%m-%d %H:%M:%S"
BROKEN, FAILED = 1, 2  # 종료 코드: 깨짐 의심, 수집 못 함
STATUS = Counter()  # 이번 실행에서 받은 상태 코드별 횟수


def use_day_folder(day_dir):
    """7장 파일이 원본·이어 받기 기록을 오늘 폴더에 쓰게 한다."""
    shop.RAW_DIR = day_dir / "raw"
    shop.PROGRESS_FILE = day_dir / "progress.json"


def keep_old_raw(day_dir):
    """같은 날 처음부터 다시 돌면 지난 원본을 raw-1, raw-2…로 남긴다."""
    if not any(shop.RAW_DIR.glob("list-*.html")):
        return
    number = len(list(day_dir.glob("raw-*"))) + 1
    while (day_dir / f"raw-{number}").exists():  # 손으로 지운 번호가 있을 때
        number += 1
    shop.RAW_DIR.rename(day_dir / f"raw-{number}")


def count_status(response, *args, **kwargs):
    """응답이 올 때마다 requests가 부른다(훅). 상태 코드를 센다."""
    STATUS[response.status_code] += 1


def collect(day_dir):
    """7장 main()의 수집 부분. (멈춘 이유, 받은 쪽 수)"""
    done, url = shop.load_progress()  # 오늘 폴더의 기록만 본다
    if not done:  # 이어 받기가 아니면 처음부터
        keep_old_raw(day_dir)
    shop.RAW_DIR.mkdir(parents=True, exist_ok=True)
    STATUS.clear()
    with requests.Session() as session:
        session.headers["User-Agent"] = shop.USER_AGENT
        session.hooks["response"].append(count_status)
        robots = shop.read_robots(session)
        reason, page = shop.crawl(session, robots, done, url)
    shop.PROGRESS_FILE.unlink(missing_ok=True)
    return reason, page


def check(record):
    """원본을 읽어 숫자를 record에 적는다. (표, 깨짐 의심 이유)"""
    try:
        df, total = shop.read_raw()
    except (ValueError, KeyError) as error:  # 카드 모양이 바뀐 날
        return None, [f"카드를 못 읽음: {error}"]
    if df.empty:
        return df, ["받은 상품 없음"]
    unique = df["상품번호"].nunique()
    record["상품"] = unique
    record["페이지 총"] = total
    record["상품명 빈 값"] = f"{(df['상품명'] == '').mean():.0%}"
    record["평점 빈 값"] = f"{df['평점'].isna().mean():.0%}"
    problems = []
    if unique != total:
        problems.append(f"상품 {unique}개, 페이지 총 {total}개")
    if (df["상품명"] == "").any():
        problems.append("상품명이 빈 상품 있음")
    return df, problems


def why_failed(error):
    """상태 코드가 있으면 '404 File not found 주소', 없으면 연결 실패."""
    got = error.response
    if got is not None:
        return f"{got.status_code} {got.reason} {got.url}"
    url = error.request.url if error.request else ""
    return f"연결 실패({type(error).__name__}) {url}"


def run(day_dir, record):
    """수집 → 검사 → 저장. record를 채우고 종료 코드를 돌려준다."""
    try:
        reason, page = collect(day_dir)
    except requests.RequestException as error:  # 연결 실패·4xx·5xx
        record["결과"] = "수집 못 함"
        record["메모"] = why_failed(error)
        return FAILED
    record["받은 쪽"] = page
    record["멈춘 이유"] = reason
    df, problems = check(record)
    if problems:  # 그날 products.csv는 만들지 않는다
        record["결과"] = "깨짐 의심"
        record["메모"] = " / ".join(problems)
        return BROKEN
    df = df.drop_duplicates(subset=["상품번호"])
    csv_path = day_dir / "products.csv"
    df.to_csv(csv_path, index=False, encoding="utf-8-sig")
    print("저장:", csv_path.relative_to(HERE).as_posix())
    record["결과"] = "통과"
    return 0


def status_text():
    """'200 3번 · 404 1번'처럼(10장 check.py 보고와 같은 모양)."""
    counts = [f"{code} {n}번" for code, n in sorted(STATUS.items())]
    return " · ".join(counts) or "응답 없음"


def write_log(record):
    LOG_PATH.parent.mkdir(exist_ok=True)
    row = pd.DataFrame([record], columns=LOG_COLUMNS)
    row.to_csv(LOG_PATH, mode="a", header=not LOG_PATH.exists(),
               index=False, encoding="utf-8-sig")


def print_result(record, code):
    numbers = [f"{key} {record[key]}" for key in SUMMARY
               if key in record]
    print("결과:", record["결과"], "/", ", ".join(numbers) or "-")
    if "메모" in record:
        print("메모:", record["메모"])
    print("상태 코드:", record["상태 코드"])
    print(f"기록: logs/{LOG_PATH.name} / 종료 코드 {code}")


def main():
    started = datetime.now()
    day_dir = DATA_DIR / started.strftime("%Y-%m-%d")
    use_day_folder(day_dir)
    record = {"시작": started.strftime(TIME_FORMAT),
              "폴더": day_dir.name}
    code = run(day_dir, record)
    record["끝"] = datetime.now().strftime(TIME_FORMAT)
    record["상태 코드"] = status_text()
    write_log(record)
    print_result(record, code)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
