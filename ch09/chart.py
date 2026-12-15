"""분석 한 장면: 요구 기술 상위 10개와 경력 구간별 연봉 범위."""
import platform

import matplotlib.pyplot as plt
import pandas as pd

from check import HERE, load, passed_salaries, passed_skills

SKILLS_PATH = HERE / "chart_skills.png"
SALARY_PATH = HERE / "chart_salary.png"
TOP_N = 10
BINS = [-1, 0, 2, 4, 99]  # 경력 최소 연수: 0 / 1~2 / 3~4 / 5 이상
LABELS = ["신입", "1~2년", "3~4년", "5년 이상"]
# 한글 글꼴: Windows는 맑은 고딕, macOS는 AppleGothic(없으면 네모 글자)
WINDOWS = platform.system() == "Windows"
FONT = "Malgun Gothic" if WINDOWS else "AppleGothic"
plt.rcParams["font.family"] = FONT


def ranked(counts):
    """많은 순, 같으면 이름 순(실행마다 순서가 같게)."""
    return counts.sort_index().sort_values(ascending=False, kind="stable")


def draw_skills(must, nice, total):
    top = ranked(must).head(TOP_N).index[::-1]  # 가로 막대는 아래부터
    y = range(len(top))
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.barh([i + 0.2 for i in y], must[top], height=0.4,
            color="tab:blue", label="필수(자격 요건)")
    ax.barh([i - 0.2 for i in y], nice.reindex(top, fill_value=0),
            height=0.4, color="tab:orange", alpha=0.6,
            label="우대(옆에 따로 셈)")
    ax.set_yticks(list(y), top)
    ax.set_title(f"요구 기술 상위 {TOP_N}개 (공고 {total}건, 가상 데이터)")
    ax.set_xlabel("공고 수")
    ax.legend(loc="lower right")
    fig.tight_layout()
    fig.savefig(SKILLS_PATH, dpi=150)


def salary_bands(jobs):
    """경력 구간마다 (가장 낮은 하한, 가장 높은 값, 공고 수)."""
    jobs = jobs.assign(구간=pd.cut(jobs["경력_최소"], BINS, labels=LABELS),
                       상한=jobs["연봉_최대"].fillna(jobs["연봉_최소"]))
    groups = jobs.groupby("구간", observed=False)
    bands = groups.agg(낮음=("연봉_최소", "min"), 높음=("상한", "max"),
                       공고=("공고번호", "count"))
    return bands[bands["공고"] > 0]  # 공고가 없는 구간은 뺌


def band_text(jobs, bands, unit=""):
    """구간 이름 → 범위 글자. 끝값이 '이상' 공고의 하한이면(상한을 밝힌
    공고로는 닿지 않으면) 상한을 지어내지 않고 '이상'으로 적는다."""
    bins = pd.cut(jobs["경력_최소"], BINS, labels=LABELS)
    known = jobs.groupby(bins, observed=False)["연봉_최대"].max()
    texts = {}
    for name, (low, high, _) in bands.iterrows():
        if pd.isna(known.get(name)) or known[name] < high:  # 상한 미공개
            span = f"{low:,}~{high:,}" if low < high else f"{high:,}"
            texts[name] = f"{span}{unit} 이상"
        else:
            texts[name] = f"{low:,}~{high:,}{unit}"
    return texts


def draw_salary(bands, count, texts):
    fig, ax = plt.subplots(figsize=(8, 5))
    x = range(len(bands))
    ax.bar(x, bands["높음"] - bands["낮음"], bottom=bands["낮음"],
           width=0.5, color="tab:blue", alpha=0.5)
    for column in ["낮음", "높음"]:  # 끝점. 1건 구간은 막대 없이 점만
        ax.scatter(x, bands[column], color="tab:blue", zorder=3)
    for i, (name, (low, high, n)) in enumerate(bands.iterrows()):
        ax.annotate(f"{texts[name]}\n({n}건)", (i, high),
                    xytext=(0, 6), textcoords="offset points",  # 점 위
                    ha="center", va="bottom", fontsize=9)
    ax.set_xticks(list(x), bands.index)
    ax.set_title(f"경력 구간별 연봉 범위 (공고 {count}건, 가상 데이터)")
    ax.set_xlabel("요구 경력(최소 연수)")
    ax.set_ylabel("연봉(만 원/년, 월급은 12배)")
    ax.set_ylim(0, bands["높음"].max() * 1.2)  # 위쪽 글자 자리
    ax.yaxis.set_major_formatter("{x:,.0f}")
    fig.tight_layout()
    fig.savefig(SALARY_PATH, dpi=150)


def main():
    base, _, llm = load()
    if llm is None:
        raise SystemExit("jobs.csv가 없습니다. ai_jobs.py를 먼저 실행하세요."
                         " 키가 없으면 _output/llm/run1/jobs.csv를 ch09/에"
                         " 복사합니다.")
    llm = llm[llm["오류"].isna()]
    counts = passed_skills(llm)
    must, nice = counts["필수"], counts["우대"]
    print(f"요구 기술(원문과 같은 쪽만, 이름 통일): 공고 {len(llm)}건")
    top = ranked(must).head(TOP_N)
    print("필수 상위 10:", " · ".join(f"{k} {n}" for k, n in top.items()))
    only = ranked(nice.drop(must.index, errors="ignore"))
    print("우대에만 나오는 기술(필수로 요구한 공고 0건):",
          " · ".join(f"{k} {n}" for k, n in only.items()) or "없음")
    draw_skills(must, nice, len(llm))
    jobs, dropped = passed_salaries(llm, base)
    bands = salary_bands(jobs)
    reasons = " · ".join(f"{why} {n}건" for why, n in dropped.items())
    print(f"연봉(검수 통과 {len(jobs)}건, {reasons} 제외):")
    texts = band_text(jobs, bands, "만 원")
    print("  " + " · ".join(f"{name} {texts[name]}({n}건)"
                            for name, (_, _, n) in bands.iterrows()))
    draw_salary(bands, len(jobs), band_text(jobs, bands))
    print("저장:", SKILLS_PATH.name, SALARY_PATH.name)


if __name__ == "__main__":
    main()
