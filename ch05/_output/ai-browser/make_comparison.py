"""AI가 준 코드를 고치지 않고 회차마다 3번씩 실행해 건수를 기록한다.

  python make_comparison.py <로컬 주소> <auth.json> <작업 폴더> run1 run2 ...

회차 폴더의 ai_code.py(응답의 파이썬 블록 그대로)를 빈 작업 폴더에
auth.json과 함께 복사해 `xvfb-run -a python observe.py <로컬 주소> ai_code.py`로
실행한다. 출력(stdout+stderr)은 회차 폴더의 stdout-<번>.txt, 요약은
표준 출력(→ comparison.txt). CSV 행 수는 작업 폴더에 생긴 .csv를 센다.
"""
import csv
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPEAT = 3


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def count_rows(folder):
    found = []
    for path in sorted(folder.glob("*.csv")):
        with open(path, encoding="utf-8-sig", newline="") as f:
            rows = list(csv.reader(f))
        found.append(f"{path.name} {max(len(rows) - 1, 0)}행")
    return ", ".join(found) or "CSV 없음"


def run_once(run_dir, number, local_base, auth, work_root):
    work = work_root / f"{run_dir.name}-{number}"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    shutil.copy(run_dir / "ai_code.py", work / "ai_code.py")
    shutil.copy(auth, work / "auth.json")
    command = ["xvfb-run", "-a", sys.executable,
               str(HERE / "observe.py"), local_base, "ai_code.py"]
    started_at, started = now(), time.time()
    done = subprocess.run(command, cwd=work, capture_output=True,
                          text=True, timeout=600)
    seconds = time.time() - started
    log = run_dir / f"stdout-{number}.txt"
    log.write_text(
        f"$ python ai_code.py   # {started_at}, 종료 코드 "
        f"{done.returncode}, {seconds:.1f}초\n"
        + done.stdout + done.stderr, encoding="utf-8")
    output = done.stdout + done.stderr  # xvfb-run은 stderr를 stdout에 합침
    observed = [line for line in output.splitlines()
                if line.startswith("[관찰")]
    screen = [line for line in observed if "닫기 직전" in line]
    requests_seen = [line.split("요청 ")[-1] for line in observed
                     if "] 요청 " in line]
    return (f"  {number}회 {started_at}  {seconds:5.1f}초  종료 코드 "
            f"{done.returncode}  {count_rows(work)}\n"
            f"      특가 JSON 요청: {requests_seen}\n"
            f"      {screen[-1] if screen else '[관찰] 닫기 직전 화면 없음'}")


def main():
    local_base, auth, work_root = sys.argv[1], Path(sys.argv[2]), \
        Path(sys.argv[3])
    print(f"$ python make_comparison.py {local_base} auth.json <작업 폴더> "
          + " ".join(sys.argv[4:]) + f"   # 시작 {now()}")
    for name in sys.argv[4:]:
        run_dir = HERE / name
        model = (run_dir / "model.txt").read_text().strip()
        print(f"[{name}] 요청 모델 {model}")
        for number in range(1, REPEAT + 1):
            print(run_once(run_dir, number, local_base, auth, work_root),
                  flush=True)
        print()


if __name__ == "__main__":
    main()
