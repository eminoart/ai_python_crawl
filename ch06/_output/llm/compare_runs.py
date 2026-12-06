"""검증용: 실행별 결과를 단지·칸별로 나란히 놓아 compare.txt로 쓴다.

  python compare_runs.py

앞부분(1~148행)은 처음 만든 세 실행(run1~3) 비교 그대로다(원고가 인용).
그 뒤에 '스키마 수정 전·후' 비교를 덧붙인다: 수정 전(run1~3·final, llm.csv)과
수정 후(fix-try1·2·4, 모두 무료 등급 한도에 걸려 24쪽을 다 받지 못했으므로
gemini-log.jsonl의 200 응답 JSON)를 '||'로 나눠 놓는다. 수정 후 묶음 끝에는
24쪽을 다 받은 같은 입력 3회(after-fix-run1~3, 2026-12-06, llm.csv)를 넣는다.
맨 끝에는 after-fix-run1~3만 앞부분과 같은 모양으로 한 번 더 놓는다(원고 인용용).
표시는 기계 규칙으로만 붙인다(판단은 README.md).
원문은 code/practice-site/03/apt/*.html의 소개 글(.intro p)에서 읽는다.
독자가 쓰는 파일이 아니다.
"""
import json
import re
from pathlib import Path

import pandas as pd
from bs4 import BeautifulSoup

HERE = Path(__file__).parent
SITE = HERE.parents[2] / "practice-site" / "03" / "apt"
FIRST = ["run1", "run2", "run3"]
BEFORE = FIRST + ["final"]
FIXED = ["after-fix-run1", "after-fix-run2", "after-fix-run3"]  # llm.csv
AFTER = ["fix-try1", "fix-try2", "fix-try4"] + FIXED  # fix-try3은 200 0건
FIELDS = ["역", "교통", "분", "학교", "시설"]
GENERIC_SCHOOLS = {"초등학교", "중학교", "고등학교"}
CONSOLE_LLM = re.compile(r"LLM: 24행 → llm.csv \(오류 (\d+)건\) / "
                         r"호출 (\d+)번, 약 (\d+)초")
CONSOLE_TOKENS = re.compile(r"토큰\(응답 (\d+)번\): 입력 ([\d,]+) / "
                            r"출력 ([\d,]+)")


def show(value):
    return "" if pd.isna(value) else str(value)


def parts(value):
    return [part.strip() for part in value.split(",") if part.strip()]


def in_text(name, value, text):
    if value == "":
        return True
    if name == "분":
        return f"{value}분" in text
    return all(part in text for part in parts(value))


def sentence_of(part, text):
    for sentence in re.split(r"(?<=다\.)\s*", text):
        if part in sentence:
            return sentence
    return ""


def marks(name, value, text):
    """* 원문에 없음, ? 이름 없는 학교, † '단지 안'이 없는 문장의 시설."""
    mark = "" if in_text(name, value, text) else "*"
    generic = tuple(GENERIC_SCHOOLS)  # 이름 없이 '초등학교'로 시작
    if name == "학교" and any(p.startswith(generic) for p in parts(value)):
        mark += "?"
    if name == "시설" and any("단지 안" not in sentence_of(p, text)
                            for p in parts(value)):
        mark += "†"
    return mark


def read_intro():
    rows = []
    for path in sorted(SITE.glob("a*.html")):
        soup = BeautifulSoup(path.read_bytes(), "lxml")
        text = soup.select_one(".intro p").get_text(strip=True)
        rows.append({"단지코드": path.stem, "소개": text})
    return pd.DataFrame(rows).set_index("단지코드")


def read_run(run):
    return pd.read_csv(HERE / run / "llm.csv", encoding="utf-8-sig",
                       dtype={"분": "Int64"}).set_index("단지코드")


def read_log(run):
    """200 응답의 JSON을 단지별 표로. 응답이 없는 단지는 None(-)."""
    rows = {}
    for line in (HERE / run / "gemini-log.jsonl").read_text("utf-8").split(
            "\n"):
        if not line:
            continue
        record = json.loads(line)
        prompt = record["prompt"]["contents"][0]["parts"][0]["text"]
        code = re.search(r"<url>.*/(a\d+)\.html</url>", prompt).group(1)
        if record["status"] != 200:
            continue
        body = re.search(r"\[.*\]", record["text"], re.S).group(0)
        item = json.loads(body)[0]
        rows[code] = {**{name: item.get(name) for name in FIELDS},
                      "오류": None}
    df = pd.DataFrame.from_dict(rows, orient="index")
    df["분"] = df["분"].astype("Int64")
    return df


def cell(df, code, name, text):
    if code not in df.index:
        return "-"
    if show(df.at[code, "오류"]):
        return "E"
    value = show(df.at[code, name])
    return f"{value!r}{marks(name, value, text)}"


def group_note(before, after):
    old = {c for c in before if c not in "E-"}
    new = {c for c in after if c not in "E-"}
    notes = []
    if len(old) > 1:
        notes.append("전 다름")
    if len(new) > 1:
        notes.append("후 다름")
    if old and new and not old & new:
        notes.append("전후 바뀜")
    return f" ({', '.join(notes)})" if notes else ""


def log_facts(run):
    """gemini-log.jsonl에서 \\u로 쓴 200 응답 수, 단지별 오류 상태 수."""
    escaped, failed = 0, {}
    for line in (HERE / run / "gemini-log.jsonl").read_text(
            "utf-8").splitlines():
        record = json.loads(line)
        prompt = record["prompt"]["contents"][0]["parts"][0]["text"]
        code = re.search(r"<url>.*/(a\d+)\.html</url>", prompt).group(1)
        if record["status"] != 200:
            key = f"{code} {record['status']}"
            failed[key] = failed.get(key, 0) + 1
        elif "\\u" in record["text"]:
            escaped += 1
    failed = [k if n == 1 else f"{k}x{n}" for k, n in failed.items()]
    return escaped, failed


def error_kind(message):
    """오류 칸 글의 종류: LiteLLM 예외 이름, 아니면 깨진 JSON."""
    found = re.search(r"litellm\.(\w+Error)", message)
    return found.group(1) if found else "깨진 JSON(응답 글 그대로)"


def summary_line(run):
    console = (HERE / run / "console.txt").read_text("utf-8")
    info = (HERE / run / "run-info.txt").read_text("utf-8")
    status = re.search(r"HTTP 상태별 요청 수: (\{.*\})", info).group(1)
    times = re.search(r"실행 시각\(UTC\): (.*)", info).group(1)
    per_page = re.search(r"쪽당 평균: (.*)", info)
    per_page = per_page.group(1) if per_page else "200 응답 없음"
    llm = CONSOLE_LLM.search(console)
    escaped, failed = log_facts(run)
    if not llm:  # 끝나기 전에 멈춘 실행
        return (f"  {run}: 끝나기 전에 멈춤(llm.csv 없음) / HTTP {status} "
                f"/ {times} / 쪽당 {per_page} / \\u 응답 {escaped}건")
    tokens = CONSOLE_TOKENS.search(console)
    cost = re.search(r"유료 단가 환산.*: (\$[\d.]+)", info).group(1)
    real = re.search(r"real\t(\S+)", console)
    real = real.group(1) if real else "기록 없음"
    errors = (HERE / run / "llm.csv")
    rows = pd.read_csv(errors, encoding="utf-8-sig")
    bad = ", ".join(f"{c} {error_kind(m)}" for c, m in
                    zip(rows["단지코드"], rows["오류"]) if pd.notna(m))
    return (f"  {run}: 오류 행 {llm.group(1)} / 호출 {llm.group(2)}번 / "
            f"LLM 약 {llm.group(3)}초 / 전체 real {real} / "
            f"HTTP {status} / "
            f"토큰(응답 {tokens.group(1)}번) 입력 {tokens.group(2)} · "
            f"출력 {tokens.group(3)} / 쪽당 {per_page} / "
            f"24쪽 유료 환산 {cost} / \\u 응답 {escaped}건\n"
            f"    HTTP 오류 요청: {', '.join(failed) or '없음'}\n"
            f"    오류 행: {bad or '없음'}")


def count_marks(runs, intro, symbol):
    found = []
    for run, df in runs.items():
        for code, row in intro.iterrows():
            for name in FIELDS:
                value = cell(df, code, name, row["소개"])
                mark = value.rsplit("'", 1)[-1]
                if value not in "E-" and symbol in mark:
                    found.append(f"{run} {code} {name}={value}")
    return found


def first_section(intro, names=FIRST):
    """처음 만든 run1~3 비교(원고 인용 부분, 모양을 바꾸지 않는다)."""
    runs = {run: read_run(run) for run in names}
    lines = ["표시: * = 원문에 글자 그대로 없음, E = 그 실행에서 LLM 오류 행,"
             " (다름) = 세 실행의 값이 같지 않음", ""]
    for code, row in intro.iterrows():
        lines.append(f"{code} 원문: {row['소개']}")
        for name in FIELDS:
            cells = []
            for run, df in runs.items():
                if show(df.at[code, "오류"]):
                    cells.append("E")
                    continue
                value = show(df.at[code, name])
                mark = ("" if first_in_text(name, value, row["소개"])
                        else "*")
                cells.append(f"{value!r}{mark}")
            values = {c for c in cells if c != "E"}
            note = " (다름)" if len(values) > 1 else ""
            lines.append(f"  {name}: " + " | ".join(cells) + note)
    errors = {run: int(df["오류"].notna().sum()) for run, df in runs.items()}
    lines.append("")
    lines.append(f"LLM 오류 행 수: {errors}")
    return lines


def first_in_text(name, value, text):
    if value == "":
        return True
    if name == "분":
        return f"{value}분" in text
    return all(part in text for part in value.split(", "))


def main():
    intro = read_intro()
    lines = first_section(intro)
    lines += ["", "=" * 60, ""]
    runs = {run: read_run(run) for run in BEFORE}
    runs.update({run: read_run(run) if run in FIXED else read_log(run)
                 for run in AFTER})
    lines += ["스키마 수정 전 " + " | ".join(BEFORE) + "  ||  수정 후 "
             + " | ".join(AFTER),
             "표시(기계 규칙, 판단 아님): * 원문에 글자 그대로 없음, "
             "? 학교 칸 값이 이름 없이 '초등학교'류로 시작, "
             "† 시설 값이 든 문장에 "
             "'단지 안'이 없음, E 그 실행의 LLM 오류 행, - 응답 없음(멈춘 뒤)",
             "(전 다름)/(후 다름) 그 묶음 안에서 값이 갈림, "
             "(전후 바뀜) 두 묶음에 같은 값이 하나도 없음", ""]
    for code, row in intro.iterrows():
        text = row["소개"]
        lines.append(f"{code} 원문: {text}")
        for name in FIELDS:
            before = [cell(runs[r], code, name, text) for r in BEFORE]
            after = [cell(runs[r], code, name, text) for r in AFTER]
            lines.append(f"  {name}: " + " | ".join(before) + "  ||  "
                         + " | ".join(after) + group_note(before, after))
    lines += ["", "실행별 요약(console.txt·run-info.txt에서 읽음)"]
    lines += [summary_line(run)
              for run in BEFORE + AFTER + ["fix-try3"]]
    for symbol, label in [("*", "원문에 글자 그대로 없는 값"),
                          ("?", "이름 없는 학교")]:
        for group, names in [("수정 전", BEFORE), ("수정 후", AFTER)]:
            found = count_marks({r: runs[r] for r in names}, intro, symbol)
            lines.append("")
            lines.append(f"{label}({symbol}) {group}: {len(found)}건")
            lines += [f"  {item}" for item in found]
    lines += ["", "=" * 60, "",
              "스키마 수정 뒤 같은 입력 3회(" + " | ".join(FIXED)
              + ", 열은 1·2·3회). 모양은 맨 앞 run1~3 비교와 같다", ""]
    lines += first_section(intro, FIXED)
    (HERE / "compare.txt").write_text("\n".join(lines) + "\n", "utf-8")
    print("\n".join(lines[-30:]))


if __name__ == "__main__":
    main()
