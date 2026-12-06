Playwright 동기 API(Sync API)를 사용하여 `auth.json` 파일의 로그인 상태를 불러오고, '더 보기' 버튼이 사라질 때까지 반복 클릭한 후 데이터를 CSV로 저장하는 파이썬 코드입니다.

### 필요 라이브러리 설치
코드 실행 전 `playwright`가 설치되어 있어야 합니다.
```bash
pip install playwright
playwright install
```

### 파이썬 코드 (`crawling_script.py`)

```python
import csv
import time
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright


def main():
    with sync_playwright() as p:
        # 1. 브라우저 실행 및 저장된 인증 상태(auth.json) 로드
        browser = p.chromium.launch(
            headless=False
        )  # 동작을 확인하려면 False, 백그라운드 실행은 True
        try:
            context = browser.new_context(storage_state="auth.json")
        except Exception as e:
            print(
                f"auth.json 파일을 읽을 수 없습니다. 경로를 확인해주세요: {e}"
            )
            return

        page = context.new_page()

        # 2. 타겟 페이지 이동
        print("페이지에 접속 중...")
        page.goto("https://crawlingstudy-dd3c9.web.app/06/")
        page.wait_for_load_state("networkidle")

        # 3. '더 보기' 버튼 클릭 반복 처리
        # 해당 사이트의 '더 보기' 버튼 셀렉터 (텍스트 기반 탐색)
        more_button = page.locator("button:has-text('더보기')")

        print("'더 보기' 버튼을 끝까지 누르는 중...")
        click_count = 0

        while True:
            try:
                # 버튼이 보이고 클릭 가능한 상태인지 2초간 확인
                if (
                    more_button.is_visible(timeout=2000)
                    and more_button.is_enabled()
                ):
                    more_button.click()
                    click_count += 1
                    # 버튼 클릭 후 데이터가 로드될 때까지 잠시 대기
                    page.wait_for_timeout(800)
                else:
                    # 더 이상 버튼이 보이지 않거나 비활성화되면 루프 종료
                    break
            except PlaywrightTimeoutError:
                # 더 이상 '더 보기' 버튼이 나타나지 않음
                break
            except Exception as e:
                print(f"클릭 중 알 수 없는 상태 발생: {e}")
                break

        print(f"총 {click_count}회 '더 보기' 클릭 완료.")

        # 4. 이번 주 특가 목록 데이터 추출
        # 해당 사이트의 상품 카드 구조 (.card)
        cards = page.locator(".card").all()
        data_list = []

        print(f"수집된 상품 개수: {len(cards)}개")

        for card in cards:
            try:
                # 상품명 (card-title 클래스 또는 h5 태그)
                title_el = card.locator(".card-title")
                title = (
                    title_el.inner_text().strip()
                    if title_el.is_visible()
                    else ""
                )

                # 가격 (card-text 내의 텍스트 또는 price 클래스)
                # 크롤링 스터디 06번 페이지 구조에 맞춘 셀렉터 처리
                price_el = card.locator(".card-text")
                price = (
                    price_el.inner_text().strip()
                    if price_el.is_visible()
                    else ""
                )

                # 할인가/원가 등이 분리되어 있을 경우를 대비한 예외 처리
                if title and price:
                    # 줄바꿈 문자 등을 쉼표나 공백으로 정리
                    clean_price = price.replace("\n", " ")
                    data_list.append({"상품명": title, "가격": clean_price})
            except Exception as e:
                print(f"데이터 추출 중 오류 발생: {e}")

        # 5. CSV 파일로 저장 (한글 깨짐 방지를 위해 utf-8-sig 사용)
        filename = "this_week_specials.csv"
        with open(filename, mode="w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=["상품명", "가격"])
            writer.writeheader()
            writer.writerows(data_list)

        print(f"성공적으로 '{filename}' 파일에 저장되었습니다.")

        # 브라우저 종료
        browser.close()


if __name__ == "__main__":
    main()
```

### 코드 주요 특징

1. **`storage_state="auth.json"`**: `new_context()` 생성 시 해당 옵션을 지정하여 사전 저장된 세션/쿠키/로그인 상태를 그대로 유지한 채 브라우저를 엽니다.
2. **반복 클릭 루프 (`while True`)**: `more_button.is_visible()`을 통해 '더 보기' 버튼이 화면에서 사라지거나(모든 목록을 불러옴) 비활성화될 때까지 자동으로 버튼을 클릭합니다.
3. **네트워크 대기 (`page.wait_for_timeout(800)`)**: 버튼을 누른 후 새 데이터가 렌더링될 수 있도록 0.8초간 짧은 대기 시간을 부여했습니다.
4. **CSV 출력 포맷 (`utf-8-sig`)**: 엑셀(Excel)에서 수집된 CSV 파일을 열었을 때 한글이 깨지지 않도록 BOM 처리가 포함된 `utf-8-sig` 인코딩을 사용했습니다.