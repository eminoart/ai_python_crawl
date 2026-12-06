"""분석 한 장면: 거래량 상위 10종목 막대 + 공시가 난 종목 표시."""
import platform
from datetime import date

import matplotlib.pyplot as plt
import pandas as pd

from check import BASE_PATH, CSS_PATH, HERE, latest_folder, passed_quotes

CHART_PATH = HERE / "chart.png"
WEEKDAYS = "월화수목금토일"
# 한글 글꼴: Windows는 맑은 고딕, macOS는 AppleGothic(없으면 네모 글자)
WINDOWS = platform.system() == "Windows"
FONT = "Malgun Gothic" if WINDOWS else "AppleGothic"
plt.rcParams["font.family"] = FONT


def trade_date():
    """거래일 폴더 이름(raw/2026-12-04)이 곧 시세표에 적힌 거래일."""
    day = date.fromisoformat(latest_folder().name)
    return f"{day}({WEEKDAYS[day.weekday()]})"


def draw(df, title):
    df = df.sort_values("거래량")  # 가로 막대는 아래부터 그려진다
    counts = df["공시"].str.split().str.len()  # 공시 건수
    colors = ["tab:orange" if n else "tab:gray" for n in counts]
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.barh(df["종목명"], df["거래량"], color=colors)
    for y, (volume, n) in enumerate(zip(df["거래량"], counts)):
        label = f"{volume:,}" + (f"  공시 {n}건" if n else "")
        ax.text(volume, y, " " + label, va="center", fontsize=9)
    ax.set_title(title)
    ax.set_xlabel("거래량(주) · 주황 = 최근 공시가 있는 종목")
    ax.set_xlim(0, df["거래량"].max() * 1.45)  # 오른쪽 글자 자리
    ax.xaxis.set_major_formatter("{x:,.0f}")  # 천 단위 쉼표
    fig.tight_layout()
    fig.savefig(CHART_PATH, dpi=150)


def main():
    day = trade_date()
    print(f"거래일: {day} 장 마감 기준(가상 데이터)")
    base = pd.read_csv(BASE_PATH, encoding="utf-8-sig",
                       keep_default_na=False)
    css = pd.read_csv(CSS_PATH, encoding="utf-8-sig", dtype=str)
    df = passed_quotes(css, base)
    print(f"검수 통과 {len(df)}/{len(base)}행으로 그립니다.")
    draw(df, f"{day} 거래량 상위 {len(df)}종목 (가상 데이터)")
    print("저장:", CHART_PATH.name)


if __name__ == "__main__":
    main()
