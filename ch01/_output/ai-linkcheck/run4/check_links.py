import requests
from requests.exceptions import RequestException

def check_links(filename="links.txt"):
    # 타임아웃 설정 (초 단위)
    TIMEOUT = 5
    
    # User-Agent 설정 (일부 웹사이트가 봇 차단하는 것을 방지)
    HEADERS = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
    }

    try:
        with open(filename, "r", encoding="utf-8") as file:
            # 파일에서 공백을 제외한 줄 단위로 읽기
            urls = [line.strip() for line in file if line.strip()]
    except FileNotFoundError:
        print(f"오류: '{filename}' 파일을 찾을 수 없습니다.")
        return

    print(f"총 {len(urls)}개의 링크 검사를 시작합니다...\n")

    for url in urls:
        # http://나 https://가 없으면 임의로 붙여줄 수 있지만, 정확한 테스트를 위해 스킵합니다.
        try:
            # HEAD 요청 (페이지 전체를 다운로드하지 않고 헤더만 받아와서 속도가 빠름)
            response = requests.head(url, headers=HEADERS, timeout=TIMEOUT, allow_redirects=True)
            
            # 일부 서버는 HEAD 요청을 거부(405 Method Not Allowed 등)하므로, 그럴 땐 GET으로 재시도
            if response.status_code == 405:
                response = requests.get(url, headers=HEADERS, timeout=TIMEOUT, allow_redirects=True)

            if 200 <= response.status_code < 400:
                print(f"[살아 있음] {url} (상태 코드: {response.status_code})")
            else:
                print(f"[죽은 링크?] {url} (상태 코드: {response.status_code})")

        except requests.exceptions.Timeout:
            print(f"[시간 초과] {url}")
        except requests.exceptions.ConnectionError:
            print(f"[접속 불가] {url} (도메인이 없거나 서버가 꺼져 있음)")
        except RequestException as e:
            print(f"[오류 발생] {url} ({e})")

if __name__ == "__main__":
    check_links()
