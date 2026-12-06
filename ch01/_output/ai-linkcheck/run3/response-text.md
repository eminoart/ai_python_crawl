`links.txt` 파일에 있는 URL 목록을 읽어서 링크가 정상 작동(200 OK 등)하는지, 끊긴 링크(404, 접속 불가 등)인지를 빠른 속도로 확인해 주는 파이썬 스크립트입니다.

속도를 위해 **멀티쓰레딩(ThreadPoolExecutor)**을 적용하여 여러 링크를 동시에 검사하도록 작성했습니다.

### 1. 사전 준비
HTTP 요청을 보내기 위해 `requests` 라이브러리가 필요합니다. 터미널(명령 프롬프트)에서 아래 명령어를 실행해 설치해 주세요.

```bash
pip install requests
```

---

### 2. 파이썬 스크립트 (`check_links.py`)

```python
import concurrent.futures
import requests

# 검사 설정
INPUT_FILE = "links.txt"  # 읽어올 파일명
OUTPUT_FILE = "link_results.txt"  # 결과를 저장할 파일명
TIMEOUT = 5  # 응답 대기 시간(초)
MAX_WORKERS = 10  # 동시 검사 개수 (숫자가 크면 빠르지만 서버에 부담을 줄 수 있음)

# 차단 방지를 위한 기본 User-Agent 설정
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML,"
        " like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
}


def check_link(url):
    url = url.strip()
    if not url:
        return None

    # http:// 나 https:// 가 없는 경우 기본 추가
    target_url = url
    if not url.startswith(("http://", "https://")):
        target_url = "http://" + url

    try:
        # 데이터 전체를 받지 않고 헤더만 요청 (속도 향상)
        response = requests.head(
            target_url, headers=HEADERS, timeout=TIMEOUT, allow_redirects=True
        )

        # 405 Method Not Allowed 인 경우 GET 방식으로 재시도
        if response.status_code == 405:
            response = requests.get(
                target_url,
                headers=HEADERS,
                timeout=TIMEOUT,
                stream=True,
                allow_redirects=True,
            )

        # 상태 코드가 400 미만이면 정상 (200대: 성공, 300대: 리다이렉트)
        if response.status_code < 400:
            return (
                f"[LIVE] {response.status_code} - {url}",
                True,
            )
        else:
            return (
                f"[DEAD] {response.status_code} - {url}",
                False,
            )

    except requests.exceptions.Timeout:
        return f"[DEAD] Timeout (시간초과) - {url}", False
    except requests.exceptions.ConnectionError:
        return f"[DEAD] Connection Error (접속 불가) - {url}", False
    except requests.exceptions.RequestException as e:
        return f"[DEAD] Error ({type(e).__name__}) - {url}", False


def main():
    # links.txt 파일 읽기
    try:
        with open(INPUT_FILE, "r", encoding="utf-8") as f:
            urls = [line.strip() for line in f if line.strip()]
    except FileNotFoundError:
        print(f"❌ 오류: '{INPUT_FILE}' 파일을 찾을 수 없습니다.")
        return

    print(
        f"🔍 총 {len(urls)}개의 링크를 검사합니다... (동시 작업: {MAX_WORKERS}개)\n"
    )

    results = []
    live_count = 0
    dead_count = 0

    # 멀티쓰레딩으로 빠르게 검사
    with concurrent.futures.ThreadPoolExecutor(
        max_workers=MAX_WORKERS
    ) as executor:
        future_to_url = {executor.submit(check_link, url): url for url in urls}

        for future in concurrent.futures.as_completed(future_to_url):
            result = future.result()
            if result:
                log_message, is_alive = result
                print(log_message)
                results.append(log_message)

                if is_alive:
                    live_count += 1
                else:
                    dead_count += 1

    # 결과 파일 저장
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(results))

    print("\n" + "=" * 40)
    print(f"📊 검사 완료!")
    print(f"✅ 살아있는 링크: {live_count}개")
    print(f"❌ 죽은 링크: {dead_count}개")
    print(f"📄 결과가 '{OUTPUT_FILE}' 파일에 저장되었습니다.")
    print("=" * 40)


if __name__ == "__main__":
    main()
```

---

### 3. 주요 기능 및 특징
1. **빠른 속도 (멀티쓰레딩)**: 링크를 하나씩 순서대로 검사하지 않고, 10개씩 동시에 검사하여 시간을 대폭 줄입니다.
2. **리포트 저장**: 결과를 콘솔 화면에 출력함과 동시에 `link_results.txt` 파일로 자동 저장합니다.
3. **스마트한 요청**: 
   * 웹페이지 전체를 다운로드하지 않고 헤더만 확인하는 `HEAD` 요청을 사용하여 속도가 매우 빠릅니다.
   * 일부 `HEAD` 요청을 막는 사이트는 자동으로 `GET` 방식으로 전환해 정확도를 높였습니다.
4. **차단 방지**: 브라우저 요청인 것처럼 속이는 `User-Agent`가 설정되어 있어 서버 차단을 최소화합니다.
5. **시간 초과(Timeout) 설정**: 응답이 없는 사이트 때문에 프로그램이 멈추지 않도록 5초 타임아웃을 설정했습니다.