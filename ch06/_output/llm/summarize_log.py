"""검증용: gemini-log.jsonl(route_to_local.py의 LLM_LOG)을 run-info.txt로 줄인다.

  python summarize_log.py run1

독자가 쓰는 파일이 아니다. 실행일·모델·modelVersion·상태 코드·토큰 수를
한 파일에 모아 '같은 입력 3회 실행' 기록으로 남긴다.
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

PRICE_IN = 0.30  # 달러/100만 토큰, gemini-3.5-flash-lite 유료(2026-12-05 요금표)
PRICE_OUT = 2.50


def main():
    folder = Path(__file__).parent / sys.argv[1]
    records = [json.loads(line) for line in
               (folder / "gemini-log.jsonl").read_text("utf-8").splitlines()]
    lines = []
    ok = [r for r in records if r["status"] == 200]
    statuses = Counter(r["status"] for r in records)
    versions = Counter(r["modelVersion"] for r in ok)
    models = Counter(re.search(r"models/([^:]+):", r["url"]).group(1)
                     for r in records)
    lines.append(f"실행 시각(UTC): {records[0]['time_utc']} ~ "
                 f"{records[-1]['time_utc']}")
    lines.append(f"요청 모델(URL): {dict(models)}")
    lines.append(f"응답 modelVersion: {dict(versions)}")
    lines.append(f"HTTP 상태별 요청 수: {dict(sorted(statuses.items()))}")
    prompt = sum(r["usageMetadata"].get("promptTokenCount", 0) for r in ok)
    output = sum(r["usageMetadata"].get("candidatesTokenCount", 0)
                 for r in ok)
    thoughts = sum(r["usageMetadata"].get("thoughtsTokenCount", 0)
                   for r in ok)
    lines.append(f"200 응답 {len(ok)}건 토큰 합: 입력 {prompt:,} / "
                 f"출력 {output:,} / 생각 {thoughts:,}")
    if ok:
        per_in, per_out = prompt / len(ok), output / len(ok)
        lines.append(f"쪽당 평균: 입력 {per_in:,.1f} / 출력 {per_out:,.1f}")
        cost = 24 * (per_in * PRICE_IN + per_out * PRICE_OUT) / 1_000_000
        lines.append(f"24쪽 1회 유료 단가 환산(쪽당 평균 x 24, 입력 "
                     f"${PRICE_IN}·출력 ${PRICE_OUT}/100만): ${cost:.4f}")
    lines.append("")
    lines.append("단지 | 상태 | modelVersion | 입력 | 출력 | 응답 앞부분")
    for r in records:
        prompt_text = r["prompt"]["contents"][0]["parts"][0]["text"]
        url = re.search(r"<url>(.*?)</url>", prompt_text).group(1)
        usage = r["usageMetadata"] or {}
        text = (r["text"] or json.dumps(r["error"], ensure_ascii=False))
        text = text.replace("\n", " ")[:90]
        lines.append(f"{url.split('/')[-1][:3]} | {r['status']} | "
                     f"{r['modelVersion']} | "
                     f"{usage.get('promptTokenCount', '-')} | "
                     f"{usage.get('candidatesTokenCount', '-')} | {text}")
    out = folder / "run-info.txt"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:8]))


if __name__ == "__main__":
    main()
