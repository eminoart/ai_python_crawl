"""시간표 표를 딕셔너리 리스트로 바꾼다."""
import requests
from bs4 import BeautifulSoup

URL = "https://crawlingstudy-dd3c9.web.app/02/"
USER_AGENT = "my-crawler/1.0 (+https://example.com/contact)"
HEADERS = {"User-Agent": USER_AGENT}
TIMEOUT = 10  # 초


def table_to_dicts(table):
    keys = [th.get_text(strip=True) for th in table.select("thead th")]
    rows = []
    for tr in table.select("tbody tr"):
        values = [td.get_text(strip=True) for td in tr.select("td")]
        rows.append(dict(zip(keys, values)))  # 열 이름과 값 짝짓기
    return rows


def main():
    response = requests.get(URL, headers=HEADERS, timeout=TIMEOUT)
    soup = BeautifulSoup(response.content, "lxml")
    table = soup.select_one("#timetable")
    if table is None:
        print("표를 찾지 못했습니다.")
        return
    rows = table_to_dicts(table)
    print("행 수:", len(rows))
    for row in rows:
        print(row)


if __name__ == "__main__":
    main()
