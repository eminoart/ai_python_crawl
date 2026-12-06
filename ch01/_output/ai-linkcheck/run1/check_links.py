import concurrent.futures
import requests

# 접속을 시도할 때 차단을 방지하기 위한 브라우저 헤더 설정
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML,"
        " like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
}

# 요청 타임아웃 시간 (초)
TIMEOUT = 5


def check_url(url):
    url = url.strip()
    if not url:
        return None

    # http나 https가 붙어있지 않다면 기본적으로 https:// 추가
    target_url = url
    if not target_url.startswith(("http://", "https://")):
        target_url = "https://" + target_url

    try:
        # stream=True를 사용하여 본문 전체를 다운로드하지 않고 헤더만 빠르게 확인
        response = requests.get(
            target_url, headers=HEADERS, timeout=TIMEOUT, stream=True
        )

        # 상태 코드가 200번대, 300번대이면 정상으로 간주
        if response.status_code < 400:
            return ("ALIVE", url, response.status_code)
        else:
            return ("DEAD", url, response.status_code)

    except requests.exceptions.RequestException:
        # 연결 실패, 타임아웃, DNS 오류 등
        return ("DEAD", url, "Error/Timeout")


def main():
    input_file = "links.txt"

    try:
        with open(input_file, "r", encoding="utf-8") as f:
            urls = [line.strip() for line in f if line.strip()]
    except FileNotFoundError:
        print(
            f"❌ '{input_file}' 파일을 찾을 수 없습니다. 같은 폴더에 파일이 있는지 확인해 주세요."
        )
        return

    print(
        f"🔍 총 {len(urls)}개의 링크 검사를 시작합니다... (동시 작업 수: 10)\n"
    )

    alive_urls = []
    dead_urls = []

    # 멀티스레딩을 이용해 동시 검사 (max_workers로 동시 접속 수 조절 가능)
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
        results = executor.map(check_url, urls)

        for result in results:
            if not result:
                continue

            status, url, code = result
            if status == "ALIVE":
                print(f"[🟢 OK] {url} (응답 코드: {code})")
                alive_urls.append(url)
            else:
                print(f"[🔴 DEAD] {url} (사유: {code})")
                dead_urls.append(url)

    # 결과 요약 출력
    print("\n" + "=" * 40)
    print(f"📊 검사 결과 요약")
    print(f" - 전체 링크: {len(urls)}개")
    print(f" - 살아있음(ALIVE): {len(alive_urls)}개")
    print(f" - 죽어있음(DEAD) : {len(dead_urls)}개")
    print("=" * 40)

    # 결과를 파일로 저장하고 싶다면 아래 주석을 해제하세요.
    """
    with open("alive_links.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(alive_urls))
    """


if __name__ == "__main__":
    main()
