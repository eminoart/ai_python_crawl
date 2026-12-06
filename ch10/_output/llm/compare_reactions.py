"""검증용(독자 파일 아님): AI가 고른 댓글 반응을 모의 서버의 정답과 대조.

정답(reaction)은 mock_server/news/data.py에만 있고 화면·API에는 없다.
독자 코드(check_reactions.py)는 정답을 쓰지 않고 물음표·표본으로만 본다.

    python _output/llm/compare_reactions.py <reactions.csv> [...]
"""
import sys
from collections import Counter
from pathlib import Path

import pandas as pd

CODE = Path(__file__).resolve().parents[3]  # code/
sys.path.insert(0, str(CODE))
from mock_server.news.data import build_comments  # noqa: E402

ANSWER = {c["id"]: (c["reaction"], c["text"])
          for rows in build_comments().values() for c in rows}


def compare(path):
    df = pd.read_csv(path, encoding="utf-8-sig", dtype=str,
                     keep_default_na=False)
    print(f"== {path}: {len(df)}행, 오류 {int((df['오류'] != '').sum())}행")
    pairs = Counter()
    for _, row in df.iterrows():
        answer, text = ANSWER[row["댓글id"]]
        got = row["반응"] or "(없음)"
        pairs[(answer, got)] += 1
        if got != answer:
            print(f"  다름 {row['댓글id']} 정답 {answer} / AI {got}: {text}")
    right = sum(n for (a, g), n in pairs.items() if a == g)
    print(f"  맞음 {right}/{len(df)}")
    for (answer, got), n in sorted(pairs.items()):
        print(f"  정답 {answer} → AI {got}: {n}")


def main():
    for path in sys.argv[1:]:
        compare(path)


if __name__ == "__main__":
    main()
