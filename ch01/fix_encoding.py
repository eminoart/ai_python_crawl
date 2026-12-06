"""charset 없는 응답에서 글자가 깨지는 모습과 고치는 법."""
import requests

URL = "https://books.toscrape.com/"  # 스크래핑 연습용 서점 사이트
USER_AGENT = "my-crawler/1.0 (+https://example.com/contact)"
HEADERS = {"User-Agent": USER_AGENT}
BROKEN = "Â£"  # utf-8의 £를 ISO-8859-1로 읽으면 생기는 글자


def main():
    response = requests.get(URL, headers=HEADERS, timeout=10)
    print("content-type:", response.headers["content-type"])
    print("requests가 고른 인코딩:", response.encoding)
    print("깨진 글자 Â£ 수:", response.text.count(BROKEN))

    response.encoding = "utf-8"  # HTML의 meta charset에 적힌 인코딩
    print("utf-8로 다시 읽은 뒤 Â£ 수:", response.text.count(BROKEN))
    print("£ 수:", response.text.count("£"))


if __name__ == "__main__":
    main()
