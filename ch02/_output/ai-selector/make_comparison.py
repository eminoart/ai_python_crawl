"""AI가 준 셀렉터를 고치지 않고 select_lab.py 방식으로 개수를 센다.

사용: python make_comparison.py <ch02 폴더> <페이지 주소> <run 폴더>...
run 폴더의 selectors.txt: 한 줄에 '구역<탭>셀렉터'(응답에 적힌 그대로).
"""
import importlib.util
import sys
from pathlib import Path


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    ch02_dir, url = Path(sys.argv[1]), sys.argv[2]
    lab = load("select_lab", ch02_dir / "select_lab.py")
    soup = lab.get_soup(url)
    for run_dir in (Path(p) for p in sys.argv[3:]):
        model = (run_dir / "model.txt").read_text().strip()
        print(f"[{run_dir.name}] 요청 모델 {model}")
        lines = (run_dir / "selectors.txt").read_text(encoding="utf-8")
        for line in lines.splitlines():
            place, selector = line.split("\t")
            found = soup.select(selector)
            last = lab.first_text(found[-1:])
            print(f"{len(found):>3}개  {selector}  ({place})")
            print(f"       첫 값: {lab.first_text(found)}"
                  f" / 끝 값: {last}")
        print()


if __name__ == "__main__":
    main()
