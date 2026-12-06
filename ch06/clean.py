"""3장 clean_save.py의 정제 함수를 그대로 옮겨 둔 것(check.py가 쓴다)."""
import re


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
