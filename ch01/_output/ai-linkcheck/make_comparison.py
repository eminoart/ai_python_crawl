"""AI가 짠 check_links.py(1회차)와 fetch.py를 같은 주소 목록에 나란히 돌린다.

사용: python make_comparison.py <AI 스크립트 폴더> <ch01 폴더> <links.txt>
AI 코드는 고치지 않고 check_url 함수를 그대로 불러 쓴다.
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
    ai_dir, ch01_dir, links = (Path(p) for p in sys.argv[1:4])
    ai = load("ai_check_links", ai_dir / "check_links.py")
    fetch = load("fetch", ch01_dir / "fetch.py")
    urls = fetch.read_urls(links)
    print("번호 | AI 스크립트 판정 | fetch.py 코드 | fetch.py 판정 | 도착 주소")
    for number, url in enumerate(urls, start=1):
        status, _, code = ai.check_url(url)
        result = fetch.fetch(url)
        final = result["final_url"] if len(result["codes"]) > 1 else ""
        print(f"{number} | {status} ({code}) | {fetch.code_chain(result)}"
              f" | {fetch.judge(result)} | {final}")


if __name__ == "__main__":
    main()
