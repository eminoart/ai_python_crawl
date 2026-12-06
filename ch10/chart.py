"""분석 한 장면: 날짜별 기사 수와 '새록' 기사 댓글의 반응 비율."""
import platform

import matplotlib.pyplot as plt
import pandas as pd

from check import NEWS_PATH
from check_reactions import (HERE, REACTIONS, REACTIONS_PATH, load,
                             valid_reactions)

CHART_PATH = HERE / "chart.png"
COLORS = {"긍정": "tab:green", "부정": "tab:red", "질문": "tab:blue"}
# 한글 글꼴: Windows는 맑은 고딕, macOS는 AppleGothic(없으면 네모 글자)
WINDOWS = platform.system() == "Windows"
FONT = "Malgun Gothic" if WINDOWS else "AppleGothic"
plt.rcParams["font.family"] = FONT


def daily_articles(news):
    """날짜별 전체 기사 수와 '새록' 언급 기사 수."""
    news = news.assign(날=news["날짜"].str[5:10])  # '12-04'
    return pd.DataFrame({
        "전체": news.groupby("날").size(),
        "새록 언급": news[news["브랜드"]].groupby("날").size(),
    }).fillna(0).astype(int)


def daily_reactions(news, reactions):
    """기사 날짜별 반응 비율(%). 댓글은 '새록' 기사에만 있다."""
    days = news.set_index("기사id")["날짜"].str[5:10]
    table = pd.crosstab(reactions["기사id"].map(days), reactions["반응"])
    table = table.reindex(columns=REACTIONS, fill_value=0)
    return table.div(table.sum(axis=1), axis=0) * 100, table.sum(axis=1)


def draw_reactions(ax, shares, totals):
    shares.plot.bar(ax=ax, stacked=True, rot=0,
                    color=[COLORS[name] for name in REACTIONS])
    for x, n in enumerate(totals):
        ax.text(x, 101, f"{n}개", ha="center", fontsize=9)
    ax.set_xlabel("기사 날짜")
    ax.set_ylim(0, 110)
    ax.legend(loc="upper left", bbox_to_anchor=(1, 1))  # 그림 밖


def read_reactions(news):
    """날짜별 반응 표. reactions.csv가 없으면 None(왼쪽만 그림)."""
    if not REACTIONS_PATH.exists():
        print("reactions.csv가 없어 반응 칸은 비웠습니다. ai_reactions.py를"
              " 먼저 실행하세요(키가 없으면 예제의 실행 결과 파일을 복사).")
        return None
    df = load()
    drawn = valid_reactions(df)  # 틀림 후보도 그린다(사람이 고칠 몫)
    print(f"댓글 반응: {len(drawn)}/{len(df)}개로 그립니다.")
    if len(drawn) < len(df):
        print(f"  뺀 행 {len(df) - len(drawn)}건(LLM 오류·목록 밖 값)")
    return daily_reactions(news, drawn)


def draw(articles, reactions, period):
    fig, (left, right) = plt.subplots(1, 2, figsize=(11, 4))
    articles.plot.bar(ax=left, color=["#bbbbbb", "tab:orange"], rot=0)
    left.set_title("날짜별 기사 수")
    left.set_xlabel("기사 날짜")
    right.set_title("'새록' 기사 댓글 반응 비율(%)")
    if reactions is None:  # 반응 파일이 없으면 칸만 비워 둠
        right.text(0.5, 0.5, "reactions.csv 없음", ha="center",
                   transform=right.transAxes)
        right.set_axis_off()
    else:
        draw_reactions(right, *reactions)
    fig.suptitle(f"아침뜰일보(가상) {period}, 가상 데이터")
    fig.tight_layout()
    fig.savefig(CHART_PATH, dpi=150)


def main():
    news = pd.read_csv(NEWS_PATH, encoding="utf-8-sig", dtype=str)
    news["브랜드"] = news["브랜드"] == "True"
    articles = daily_articles(news)
    print(f"기사 {len(news)}건(새록 언급 {news['브랜드'].sum()}건), "
          f"날짜 {len(articles)}일")
    reactions = read_reactions(news)
    period = f"{news['날짜'].min()[:10]} ~ {news['날짜'].max()[:10]}"
    draw(articles, reactions, period)
    print("저장:", CHART_PATH.name)


if __name__ == "__main__":
    main()
