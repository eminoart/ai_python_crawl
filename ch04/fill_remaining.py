"""3장 listings.csv의 빈 잔여세대를 remaining.json으로 채운다."""
from pathlib import Path

import pandas as pd
import requests

JSON_URL = "https://crawlingstudy-dd3c9.web.app/03/remaining.json"
USER_AGENT = "my-crawler/1.0 (+https://example.com/contact)"
TIMEOUT = 10  # 초
HERE = Path(__file__).parent  # 이 파일이 있는 폴더(ch04)
LISTINGS_PATH = HERE.parent / "ch03" / "listings.csv"  # 3장 결과
CSV_PATH = HERE / "listings_filled.csv"
SHOW = ["단지코드", "단지명", "잔여세대"]  # 화면과 맞춰 볼 열


def get_remaining():
    headers = {"User-Agent": USER_AGENT}
    response = requests.get(JSON_URL, headers=headers, timeout=TIMEOUT)
    response.raise_for_status()  # 4xx·5xx면 멈춤
    return response.json()  # JSON 객체 → 딕셔너리


def remaining_of(remaining, code):
    """단지 하나의 잔여 세대. JSON에 없는 단지는 None(빈칸)"""
    value = remaining.get(code)
    if value is None:  # 없는 것만 빈칸. 0은 값이다(완판)
        return None
    if not isinstance(value, int) or value < 0:
        raise ValueError(f"잔여세대 규칙 밖: {code} {value!r}")
    return value


def print_report(df):
    print(df[SHOW].head(3).to_string(index=False))  # 표본 3행
    print("행 수:", len(df))
    print("빈칸 수:")
    print(df.isna().sum().to_string())
    print("중복 수:", df.duplicated(subset=["단지코드"]).sum())
    blank = df.loc[df["잔여세대"].isna(), "단지코드"]
    print("잔여세대가 빈칸인 단지:", list(blank))


def main():
    df = pd.read_csv(LISTINGS_PATH, encoding="utf-8-sig",
                     dtype={"분양가_원": "Int64"})
    remaining = get_remaining()
    print(f"받은 단지: {len(remaining)}곳")
    df["잔여세대"] = [remaining_of(remaining, code)
                    for code in df["단지코드"]]
    df["잔여세대"] = df["잔여세대"].astype("Int64")  # 빈칸이 있어도 정수
    df.to_csv(CSV_PATH, index=False, encoding="utf-8-sig")
    print_report(df)


if __name__ == "__main__":
    main()
