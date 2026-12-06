"""검증용: 실행 폴더마다 gemini-log.jsonl을 run-info.txt로 줄이고,
disclosures.csv를 모의 서버의 정답(disclosures.json)과 견줘 compare.txt를 쓴다.

  python compare_runs.py run1 run2 run3 [all40-run1 …]

독자가 쓰는 파일이 아니다. 정답 파일은 화면에 나오지 않는 검수용 값이라
원고 코드(check.py)는 쓰지 않고, 원문 표기만으로 대조한다.
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

import pandas as pd

HERE = Path(__file__).parent
ANSWERS = (HERE.parents[2] / "mock_server" / "stock" / "data"
           / "disclosures.json")
PRICE_IN = 0.30  # 달러/100만 토큰, gemini-3.5-flash-lite 유료(6장과 같은 표)
PRICE_OUT = 2.50


def answers():
    data = json.loads(ANSWERS.read_text(encoding="utf-8"))["disclosures"]
    return {d["id"]: d for d in data}


def doc_of(record, by_time):
    text = record["prompt"]["contents"][0]["parts"][0]["text"]
    found = re.search(r"제출 일시\s+(\d{4}-\d\d-\d\d \d\d:\d\d)", text)
    return by_time.get(found.group(1)) if found else "?"


def run_info(folder, truth):
    by_time = {d["submitted_at"]: d["id"] for d in truth.values()}
    records = [json.loads(line) for line in
               (folder / "gemini-log.jsonl").read_text("utf-8").splitlines()]
    ok = [r for r in records if r["status"] == 200]
    lines = [
        f"실행 시각(UTC): {records[0]['time_utc']} ~ "
        f"{records[-1]['time_utc']}",
        "요청 모델(URL): " + str(dict(Counter(
            re.search(r"models/([^:]+):", r["url"]).group(1)
            for r in records))),
        "응답 modelVersion: " + str(dict(Counter(
            r["modelVersion"] for r in ok))),
        "HTTP 상태별 요청 수: " + str(dict(sorted(Counter(
            r["status"] for r in records).items()))),
    ]
    prompt = sum(r["usageMetadata"].get("promptTokenCount", 0) for r in ok)
    output = sum(r["usageMetadata"].get("candidatesTokenCount", 0)
                 for r in ok)
    thoughts = sum(r["usageMetadata"].get("thoughtsTokenCount", 0)
                   for r in ok)
    lines.append(f"200 응답 {len(ok)}건 토큰 합: 입력 {prompt:,} / "
                 f"출력 {output:,} / 생각 {thoughts:,}")
    if ok:
        cost = (prompt * PRICE_IN + output * PRICE_OUT) / 1_000_000
        lines.append(f"유료 단가 환산(입력 ${PRICE_IN}·출력 ${PRICE_OUT}"
                     f"/100만): ${cost:.4f}")
    lines += ["", "공시 | 상태 | modelVersion | 입력 | 출력 | 응답 앞부분"]
    for r in records:
        usage = r["usageMetadata"] or {}
        text = r["text"] or json.dumps(r["error"], ensure_ascii=False)
        lines.append(f"{doc_of(r, by_time)} | {r['status']} | "
                     f"{r['modelVersion']} | "
                     f"{usage.get('promptTokenCount', '-')} | "
                     f"{usage.get('candidatesTokenCount', '-')} | "
                     f"{text.replace(chr(10), ' ')[:110]}")
    (folder / "run-info.txt").write_text("\n".join(lines) + "\n",
                                         encoding="utf-8")


def compare(folder, truth):
    df = pd.read_csv(folder / "disclosures.csv", encoding="utf-8-sig",
                     dtype={"금액_원": "Int64"}, keep_default_na=False)
    lines = [f"## {folder.name}: {len(df)}행, 오류 행 "
             f"{(df['오류'] != '').sum()}"]
    wrong = Counter()
    for _, row in df.iterrows():
        answer = truth[row["공시번호"]]
        if row["오류"]:
            lines.append(f"  {row['공시번호']} 오류 행: "
                         f"{row['오류'][:60]!r}")
            continue
        won = (answer.get("amount") or {}).get("won")
        got = None if pd.isna(row["금액_원"]) else int(row["금액_원"])
        checks = {
            "금액": (got, won),
            "회사": (row["회사"], answer["name"]),
            "종류": (row["공시종류"], answer["title"]),
            "공시일": (row["공시일"], answer["submitted_at"][:10]),
        }
        for name, (ai, right) in checks.items():
            if ai != right:
                wrong[name] += 1
                lines.append(f"  {row['공시번호']} {name} 틀림: 정답 "
                             f"{right!r} / AI {ai!r} "
                             f"(원문 표기 AI {row['금액_원문']!r})")
        style = (answer.get("amount") or {}).get("style")
        if style == "million" and "백만" in row["금액_원문"]:
            lines.append(f"  {row['공시번호']} 원문 표기에 단위를 붙임: "
                         f"{row['금액_원문']!r}(원문은 숫자만, 단위는 "
                         "표 위 줄)")
    lines.append(f"  틀린 칸: {dict(wrong) or '없음'}")
    return lines


def main():
    truth = answers()
    out = []
    for name in sys.argv[1:]:
        folder = HERE / name
        run_info(folder, truth)
        out += compare(folder, truth) + [""]
    (HERE / "compare.txt").write_text("\n".join(out), encoding="utf-8")
    print("\n".join(out))


if __name__ == "__main__":
    main()
