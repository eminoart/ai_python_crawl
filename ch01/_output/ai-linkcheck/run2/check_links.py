from concurrent.futures import ThreadPoolExecutor, as_completed
import requests

# 파일 경로 및 설정
INPUT_FILE = "links.txt"
TIMEOUT = 5  # 응답 대기 시간 (초)
MAX_THREADS = 10  # 동시 요청 수 (컴퓨터 성능이나 링크 수에 따라 조절)

# 웹 브라우저처럼 보이게 하기 위한 헤더 설정 (차단 방지)
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML,"
        " like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
}


def load_links(file_path):
    """links.txt 파일에서 URL 목록을 읽어옵니다."""
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            # 공백 제거 및 빈 줄 제외
            links = [line.strip() for line in f if line.strip()]
        return links
    except FileNotFoundError:
        print(f"❌ 오류: '{file_path}' 파일을 찾을 수 없습니다.")
        return []


def check_link(url):
    """단일 링크의 생사 여부를 확인합니다."""
    # http:// 또는 https:// 가 없는 경우 기본 추가
    target_url = url
    if not target_url.startswith(("http://", "https://")):
        target_url = "http://" + target_url

    try:
        # stream=True로 설정하여 본문 전체를 다운로드하지 않고 헤더만 빠르게 확인
        response = requests.get(
            target_url, headers=HEADERS, timeout=TIMEOUT, stream=True
        )

        # 상태 코드가 400 미만이면 정상 (2xx: 성공, 3xx: 리다이렉션)
        if response.status_code < 400:
            return (url, True, response.status_code)
        else:
            return (url, False, f"HTTP {response.status_code}")

    except requests.exceptions.Timeout:
        return (url, False, "타임아웃 (Timeout)")
    except requests.exceptions.ConnectionError:
        return (url, False, "연결 실패 (Connection Error)")
    except requests.exceptions.RequestException as e:
        return (url, False, f"오류: {type(e).__name__}")


def main():
    links = load_links(INPUT_FILE)
    if not links:
        return

    print(f"🔗 총 {len(links)}개의 링크를 검사합니다...\n")

    alive_links = []
    dead_links = []

    # 멀티스레딩을 이용해 빠르게 검사
    with ThreadPoolExecutor(max_workers=MAX_THREADS) as executor:
        future_to_url = {
            executor.submit(check_link, url): url for url in links
        }

        for future in as_completed(future_to_url):
            url, is_alive, reason = future.result()
            if is_alive:
                print(f"🟢 [성공] {url} ({reason})")
                alive_links.append(url)
            else:
                print(f"🔴 [실패] {url} -> 이유: {reason}")
                dead_links.append((url, reason))

    # 결과 요약 출력
    print("\n" + "=" * 40)
    print(f"📊 검사 결과 요약:")
    print(f" - 전체 링크: {len(links)}개")
    print(f" - 정상 링크: {len(alive_links)}개")
    print(f" - 깨진 링크: {len(dead_links)}개")
    print("=" * 40)

    # (선택 사항) 끊긴 링크만 dead_links.txt 파일로 저장
    if dead_links:
        with open("dead_links.txt", "w", encoding="utf-8") as f:
            for url, reason in dead_links:
                f.write(f"{url} | 이유: {reason}\n")
        print("\n💾 끊긴 링크 목록이 'dead_links.txt'에 저장되었습니다.")


if __name__ == "__main__":
    main()
