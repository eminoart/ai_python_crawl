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


def shape_of(text):
    """빈칸·쉼표를 빼고 숫자 덩어리를 0으로: '4억 5,000만 원' → '0억0만원'"""
    text = re.sub(r"[ ,]", "", text)
    return re.sub(r"\d+", "0", text)


def parse_price(text):
    """'4억 5,000만 원' → 450000000, '문의'면 None"""
    if text in ("", "문의", "분양가 문의"):
        return None  # 빈칸으로 둘 값
    if shape_of(text) not in ("0억원", "0억0만원", "0만원"):
        raise ValueError(f"분양가 규칙 밖: {text!r}")
    text = text.replace(",", "")
    eok = re.findall(r"(\d+)억", text)
    man = re.findall(r"(\d+)만", text)
    won = 0
    if eok:
        won += int(eok[0]) * 100_000_000
    if man:
        won += int(man[0]) * 10_000
    return won


def parse_households(text):
    """'1,204세대' → 1204"""
    if shape_of(text) != "0세대":
        raise ValueError(f"세대수 규칙 밖: {text!r}")
    return int("".join(re.findall(r"\d+", text)))


def parse_move_in(text):
    """'2027년 3월'·'2027.09' → '2027-03', '2028년 상반기' → '2028-H1'"""
    shapes = ("0년0월", "0.0", "0.0.", "0년상반기", "0년하반기")
    numbers = re.findall(r"\d+", text)
    if shape_of(text) not in shapes or len(numbers[0]) != 4:
        raise ValueError(f"입주 시기 규칙 밖: {text!r}")
    year = numbers[0]
    if "상반기" in text:
        return year + "-H1"
    if "하반기" in text:
        return year + "-H2"
    month = int(numbers[1])
    if not 1 <= month <= 12:
        raise ValueError(f"입주 월 규칙 밖: {text!r}")
    return year + "-" + str(month).zfill(2)  # 월은 두 자리로


def read_listing(path):
    soup = BeautifulSoup(path.read_bytes(), "lxml")
    return {
        "단지코드": path.stem,
        "단지명": text_of(soup, ".name"),
        "지역": text_of(soup, ".region"),
        "분양가_원": parse_price(text_of(soup, ".price")),
        "세대수": parse_households(text_of(soup, ".households")),
        "입주": parse_move_in(text_of(soup, ".move-in")),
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
