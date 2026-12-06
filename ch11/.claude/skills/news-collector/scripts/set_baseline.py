"""오늘 결과(data/news.csv)를 새 기준으로 정한다. 사람만 쓴다.

    python .claude/skills/news-collector/scripts/set_baseline.py
check.py와 같은 검사를 하고, 통과할 때만 data/baseline.json을 바꾼다.
깨진 날이면 기준을 바꾸지 않고 종료 코드 1로 끝난다.
이 스크립트는 SKILL.md의 allowed-tools에 넣지 않는다(에이전트가
부르면 Claude Code가 사람에게 묻는다).
"""
import argparse

from check import NEWS_PATH, safe_report  # 같은 scripts 폴더


def main():
    parser = argparse.ArgumentParser(
        description="오늘 결과를 새 기준으로(사람만, 통과할 때만 저장)")
    parser.parse_args()  # 인자 없음(--help만)
    raise SystemExit(safe_report(NEWS_PATH, set_baseline=True))


if __name__ == "__main__":
    main()
