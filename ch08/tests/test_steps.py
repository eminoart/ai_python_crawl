"""1~3단계(일부러 만든 첫 시도): 429 → 403, 빈 행이 150행에 섞인다."""
import pandas as pd

from conftest import STEP1, STEP2, STEP3


def read_csv(path):
    return pd.read_csv(path, encoding="utf-8-sig", dtype=str,
                       keep_default_na=False)


def test_step1_saves_150_rows_without_error(step1, tmp_path, capsys):
    step1.main()
    out = capsys.readouterr().out
    assert out.startswith("quotes_all.csv에 150행 저장 (")
    df = read_csv(tmp_path / "quotes_all.csv")
    assert len(df) == 150  # 행 수는 맞아 보인다
    assert list(df["종목코드"]) == [f"VS{n:03d}" for n in range(1, 151)]


def test_step1_blank_rows_are_the_blocked_ones(step1, tmp_path):
    step1.main()
    df = read_csv(tmp_path / "quotes_all.csv")
    blank = df[df["종목명"] == ""]
    assert len(blank) == 130
    assert list(blank["종목코드"]) == [f"VS{n:03d}"
                                     for n in range(21, 151)]
    filled = df[df["종목명"] != ""]
    assert filled.iloc[0].to_dict() == {
        "종목코드": "VS001", "종목명": "미리솔에너지", "종가": "64,100",
        "등락률": "+6.83%", "거래량": "39,694"}
    # 빈 행은 종목코드만 있고 나머지 칸이 모두 비었다
    assert (blank[["종가", "등락률", "거래량"]] == "").all().all()


def test_step2_counts_status_codes(step2, tmp_path, capsys):
    step2.main()
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "요청 로그: 200 20번 · 429 5번 · 403 125번"
    assert lines[1] == "종목명이 빈 행: 130"
    assert lines[2].startswith("quotes_all.csv에 150행 저장 (")


def test_step2_while_still_blocked_gets_all_403(step1, step2, capsys):
    step1.main()  # 1단계 바로 뒤(60초 안)에 다시 돌리면
    step2.main()
    lines = capsys.readouterr().out.splitlines()
    assert lines[1] == "요청 로그: 403 150번"
    assert lines[2] == "종목명이 빈 행: 150"


def test_step1_has_no_pause_and_no_status_check():
    code = STEP1.read_text(encoding="utf-8")
    assert "time.sleep(" not in code.replace("# 빨리 끝내려고 "
                                             "time.sleep(PAUSE)", "")
    assert "status_code" not in code
    assert "일부러 만든 첫 시도" in code


def test_step2_adds_only_log_lines():
    one = STEP1.read_text(encoding="utf-8").splitlines()
    two = STEP2.read_text(encoding="utf-8").splitlines()
    added = [line for line in two if line not in one]
    assert added == [
        '"""일부러 만든 첫 시도 + 요청 로그: '
        '상태 코드별 횟수와 빈 행을 센다."""',
        "from collections import Counter",
        "    log = Counter()  # 상태 코드별 횟수",
        "            log[response.status_code] += 1",
        '    print("요청 로그:", " · ".join(f"{status} {count}번"',
        "                                for status, count in "
        "log.items()))",
        '    blank = sum(1 for row in rows if row["종목명"] == "")',
        '    print(f"종목명이 빈 행: {blank}")',
    ]
    removed = [line for line in one if line not in two]
    assert len(removed) == 1 and removed[0].startswith('"""')


def test_step3_one_second_pause_no_block(step3, sleeps, tmp_path,
                                         capsys):
    step3.main()
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "요청 로그: 200 150번"
    assert lines[1] == "종목명이 빈 행: 0"
    assert sleeps == [1] * 150
    assert len(read_csv(tmp_path / "quotes_all.csv")) == 150


def test_step3_changes_only_pause_lines():
    two = STEP2.read_text(encoding="utf-8").splitlines()
    three = STEP3.read_text(encoding="utf-8").splitlines()
    added = [line for line in three if line not in two]
    assert added[1:] == ["PAUSE = 1  # 요청 사이에 쉬는 초",
                         "            time.sleep(PAUSE)  # 뺐던 간격을 되돌림"]
    assert len(three) == len(two) + 1
