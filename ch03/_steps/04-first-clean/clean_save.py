"""raw/의 상세 HTML을 정제해 listings.csv로 저장하고 센다."""
import re
from pathlib import Path

import pandas as pd
from bs4 import BeautifulSoup

RAW_DIR = Path(__file__).parent / "raw"
CSV_PATH = Path(__file__).parent / "listings.csv"
SHOW = ["단지명", "분양가_원", "세대수", "입주"]  # 화면에 볼 열


def text_of(soup, selector):
    tag = soup.select_one(selector)
    if tag is None:
        return ""  # 못 찾으면 빈 값
    return tag.get_text(strip=True)


def to_number(text):
    """숫자만 남겨 정수로 바꾼다(첫 시도)"""
    digits = "".join(re.findall(r"\d+", text))
    if digits == "":
        return 0  # 숫자가 없으면 0
    return int(digits)


def read_listing(path):
    soup = BeautifulSoup(path.read_bytes(), "lxml")
    return {
        "단지코드": path.stem,
        "단지명": text_of(soup, ".name"),
        "지역": text_of(soup, ".region"),
        "분양가_원": to_number(text_of(soup, ".price")),
        "세대수": to_number(text_of(soup, ".households")),
        "입주": text_of(soup, ".move-in"),  # 아직 그대로
        "잔여세대": text_of(soup, ".remaining"),
    }


def print_report(df, link_count, duplicates):
    print(df[SHOW].head().to_string(index=False))  # 처음 5행
    print(f"행 수: {len(df)} (링크 {link_count} - 중복 {duplicates})")
    print("빈칸 수:")
    print(df.isna().sum().to_string())
    print("중복 수:", duplicates)
    prices = df["분양가_원"]
    print(f"분양가: 최솟값 {prices.min():,}원, 최댓값 {prices.max():,}원")


def main():
    links = (RAW_DIR / "links.txt").read_text(encoding="utf-8").split()
    paths = [RAW_DIR / url.split("/")[-1] for url in links]
    # 못 받은 상세는 빠짐(행 수에서 드러남)
    rows = [read_listing(path) for path in paths if path.exists()]
    df = pd.DataFrame(rows)
    df = df.replace("", None)  # 빈 문자열도 빈칸으로(isna는 ''을 안 셈)
    duplicates = df.duplicated(subset=["단지코드"]).sum()
    df = df.drop_duplicates(subset=["단지코드"])
    df["분양가_원"] = df["분양가_원"].astype("Int64")  # 빈칸이 있어도 정수
    df.to_csv(CSV_PATH, index=False, encoding="utf-8-sig")
    print_report(df, len(links), duplicates)


if __name__ == "__main__":
    main()
