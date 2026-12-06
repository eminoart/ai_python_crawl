"""검증용: gemini-log.jsonl(route_to_local.py의 LLM_LOG)을 run-info.txt로 줄인다.

  python summarize_log.py run1

독자가 쓰는 파일이 아니다(6장 같은 이름 파일을 7장 묶음에 맞춘 것).
실행일·모델·modelVersion·상태 코드·토큰 수를 한 파일에 모은다.
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

PRICE_IN = 0.30  # 달러/100만 토큰, gemini-3.5-flash-lite 유료(6장과 같은 값)
PRICE_OUT = 2.50


def first_review(record):
    text = record["prompt"]["contents"][0]["parts"][0]["text"]
    found = re.search(r"## (r\d{4})", text)
    return found.group(1) if found else "?"


def main():
    folder = Path(__file__).parent / sys.argv[1]
    records = [json.loads(line) for line in
               (folder / "gemini-log.jsonl").read_text("utf-8").splitlines()]
    ok = [r for r in records if r["status"] == 200]
    statuses = Counter(r["status"] for r in records)
    versions = Counter(r["modelVersion"] for r in ok)
    models = Counter(re.search(r"models/([^:]+):", r["url"]).group(1)
                     for r in records)
    prompt = sum(r["usageMetadata"].get("promptTokenCount", 0) for r in ok)
    output = sum(r["usageMetadata"].get("candidatesTokenCount", 0)
                 for r in ok)
    thoughts = sum(r["usageMetadata"].get("thoughtsTokenCount", 0)
                   for r in ok)
    lines = [
        f"실행 시각(UTC): {records[0]['time_utc']} ~ "
        f"{records[-1]['time_utc']}",
        f"요청 모델(URL): {dict(models)}",
        f"응답 modelVersion: {dict(versions)}",
        f"HTTP 상태별 요청 수: {dict(sorted(statuses.items()))}",
        f"200 응답 {len(ok)}건 토큰 합: 입력 {prompt:,} / "
        f"출력 {output:,} / 생각 {thoughts:,}",
    ]
    if ok:
        cost = (prompt * PRICE_IN + output * PRICE_OUT) / 1_000_000
        lines.append(f"이 실행을 유료 단가로 환산(입력 ${PRICE_IN}·출력 "
                     f"${PRICE_OUT}/100만, 200 응답만): ${cost:.4f}")
    lines.append("")
    lines.append("묶음 첫 리뷰 | 상태 | modelVersion | 입력 | 출력 | 응답 앞부분")
    for r in records:
        usage = r["usageMetadata"] or {}
        text = (r["text"] or json.dumps(r["error"], ensure_ascii=False))
        text = text.replace("\n", " ")[:90]
        lines.append(f"{first_review(r)} | {r['status']} | "
                     f"{r['modelVersion']} | "
                     f"{usage.get('promptTokenCount', '-')} | "
                     f"{usage.get('candidatesTokenCount', '-')} | {text}")
    out = folder / "run-info.txt"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:7]))


if __name__ == "__main__":
    main()
