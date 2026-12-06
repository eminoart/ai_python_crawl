"""정규식 여섯 가지를 분양 정보 글자에 대어 본다."""
import re

HOUSEHOLDS = "1,204세대"
PRICE = "4억 5,000만 원"
MOVE_IN = "2027년 3월"


def show(pattern, text):
    """패턴과 findall 결과를 한 줄로 찍는다."""
    print(f"{pattern}  →  {re.findall(pattern, text)}")


def main():
    show(r"\d", HOUSEHOLDS)  # 숫자 한 글자씩
    show(r"\d+", HOUSEHOLDS)  # 숫자가 이어진 덩어리
    show(r"[0-9,]+", HOUSEHOLDS)  # [] 안의 글자가 이어진 덩어리
    print(re.sub(r",", "", HOUSEHOLDS))  # 쉼표를 빈 글자로
    show(r"(\d+)억", PRICE)  # 괄호 안만 돌려받기
    show(r"(\d+)만", re.sub(r",", "", PRICE))
    show(r"(\d+)년 (\d+)월", MOVE_IN)  # 괄호가 둘이면 튜플


if __name__ == "__main__":
    main()
