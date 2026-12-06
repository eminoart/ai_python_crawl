`links.txt` 파일에 있는 URL들의 생존 여부(유효성)를 확인하는 파이썬 스크립트입니다. 

이 스크립트는 **`requests`** 라이브러리를 사용하므로, 먼저 라이브러리를 설치해야 합니다.

### 1. 사전 준비 (라이브러리 설치)
터미널이나 명령 프롬프트에서 아래 명령어를 실행하세요.
```bash
pip install requests
```

### 2. 파일 준비
스크립트와 같은 폴더에 `links.txt` 파일을 만들고 아래처럼 URL을 한 줄씩 적어주세요.
```text
https://www.google.com
https://www.github.com
https://이것은존재하지않는주소입니다12345.com
https://www.naver.com
```

### 3. 파이썬 스크립트 (`check_links.py`)

```python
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
```

### 스크립트 특징:
1. **빠른 속도 (`requests.head`)**: 웹페이지 전체를 다 읽어오는 것이 아니라 머리말(Header)만 확인하므로 속도가 빠릅니다.
2. **GET 요청 폴백**: HEAD 요청을 허용하지 않는 웹사이트는 자동으로 GET 요청으로 전환하여 체크합니다.
3. **예외 처리**: 없는 도메인, 타임아웃(응답 없음), 잘못된 URL 형식 등으로 인한 에러를 잡아서 프로그램이 멈추지 않고 끝까지 실행됩니다.
4. **차단 방지**: 브라우저인 것처럼 위장하는 `User-Agent` 헤더가 포함되어 있습니다.