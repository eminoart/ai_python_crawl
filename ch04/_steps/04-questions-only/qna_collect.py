"""입주 문의 목록만 받아 qna.json으로 저장한다(답변은 다음 단계)."""
import json
import time
from pathlib import Path

import requests

API_URL = "https://crawlingstudy-dd3c9.web.app/05/api/"
USER_AGENT = "my-crawler/1.0 (+https://example.com/contact)"
TIMEOUT = 10  # 초
PAUSE = 1  # 요청 사이에 쉬는 초
JSON_PATH = Path(__file__).parent / "qna.json"


def get_json(session, url):
    time.sleep(PAUSE)
    response = session.get(url, timeout=TIMEOUT)
    response.raise_for_status()  # 4xx·5xx면 멈춤
    return response.json()


def main():
    with requests.Session() as session:
        session.headers["User-Agent"] = USER_AGENT
        data = get_json(session, API_URL + "questions.json")
    print("맨 바깥 키:", list(data))
    questions = data["questions"]  # 딕셔너리 안의 리스트
    first = questions[0]  # 리스트의 첫 질문(딕셔너리)
    print("첫 질문:", first["title"])
    print("첫 질문의 키:", list(first))
    with open(JSON_PATH, "w", encoding="utf-8") as file:
        json.dump(questions, file, indent=2)
    print("저장:", JSON_PATH.name)


if __name__ == "__main__":
    main()
