"""입주 문의 목록을 받고 질문마다 답변을 이어 qna.json으로 저장한다."""
import json
import time
from pathlib import Path

import requests

API_URL = "https://crawlingstudy-dd3c9.web.app/05/api/"
USER_AGENT = "my-crawler/1.0 (+https://example.com/contact)"
TIMEOUT = 10  # 초
PAUSE = 1  # 요청 사이에 쉬는 초
# 남길 필드(화면에 없는 internal_id·staff_memo는 버림)
FIELDS = ["id", "apt_id", "apt_name", "title", "date", "answer_count"]
JSON_PATH = Path(__file__).parent / "qna.json"


def get_json(session, url):
    time.sleep(PAUSE)
    response = session.get(url, timeout=TIMEOUT)
    response.raise_for_status()  # 4xx·5xx면 멈춤
    return response.json()


def collect(session):
    data = get_json(session, API_URL + "questions.json")
    questions = data["questions"]  # 딕셔너리 안의 리스트
    print(f"질문 목록: {len(questions)}건 (total {data['total']})")
    rows = []
    for question in questions:
        row = {key: question[key] for key in FIELDS}
        url = API_URL + "answers/" + question["id"] + ".json"
        answers = get_json(session, url)["answers"]
        print(f"{row['id']}: 답변 {len(answers)}건")
        row["answers"] = answers  # 질문 안에 답변 리스트를 넣음
        rows.append(row)
    return rows


def print_report(rows, seconds):
    answers = sum(len(row["answers"]) for row in rows)
    differ = [row["id"] for row in rows
              if len(row["answers"]) != row["answer_count"]]
    print(f"요청 {1 + len(rows)}번, 약 {seconds:.0f}초")
    print(f"질문 {len(rows)}건, 답변 {answers}건")
    print("답변 수가 목록과 다른 질문:", differ)


def main():
    started = time.time()
    with requests.Session() as session:
        session.headers["User-Agent"] = USER_AGENT
        rows = collect(session)
    with open(JSON_PATH, "w", encoding="utf-8") as file:
        json.dump(rows, file, ensure_ascii=False, indent=2)
    print_report(rows, time.time() - started)
    print("저장:", JSON_PATH.name)


if __name__ == "__main__":
    main()
