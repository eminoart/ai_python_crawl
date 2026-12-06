제공해주신 HTML 구조와 요구사항에 맞춘 Playwright 파이썬 코드입니다.

이 코드에는 다음 처리가 포함되어 있습니다:
1. `auth.json`을 불러와 인증 상태 유지
2. 화면을 가리는 **'이번 주 안내' 팝업 닫기**
3. 서버 지연(0.3~2.5초)을 고려하여 **'더 보기' 버튼이 사라질 때까지 반복 클릭**
4. 모든 상품 데이터를 수집하여 엑셀에서 한글이 깨지지 않도록 `utf-8-sig` 인코딩으로 **CSV 저장**

---

### 파이썬 코드 (`crawl_deals.py`)

```python
import csv
from playwright.sync_api import TimeoutError, sync_playwright


def main():
    with sync_playwright() as p:
        # 1. 브라우저 실행 및 auth.json 상태 로드
        browser = p.chromium.launch(
            headless=False
        )  # 동작 확인을 위해 False 설정 (완료 후 True로 변경 가능)
        context = browser.new_context(storage_state="auth.json")
        page = context.new_page()

        # 2. 페이지 이동
        print("페이지에 접속 중입니다...")
        page.goto("https://crawlingstudy-dd3c9.web.app/06/")

        # 3. 안내 팝업 닫기 (클릭 방해 요소 제거)
        notice_close_btn = page.locator("#notice-close")
        if notice_close_btn.is_visible():
            notice_close_btn.click()
            print("안내 팝업을 닫았습니다.")

        # 4. '더 보기' 버튼 클릭 반복
        more_button = page.locator("#more")

        print("모든 특가 목록을 불러오는 중입니다 (시간이 조금 걸릴 수 있습니다)...")
        while True:
            # 버튼이 더 이상 존재하지 않거나 안 보이면 반복 종료 (마지막 페이지 도달 시 버튼 제거됨)
            if not more_button.is_visible():
                break

            try:
                # Playwright는 버튼이 활성화(enabled)될 때까지 자동으로 기다렸다가 클릭합니다.
                more_button.click(timeout=5000)
                # 데이터 로딩 반응을 위해 짧은 대기
                page.wait_for_timeout(500)
            except TimeoutError:
                # 클릭 시도 중 버튼이 사라지거나 반응이 없으면 루프 탈출
                break
            except Exception:
                break

        print("모든 목록 로딩 완료! 데이터를 수집합니다.")

        # 5. 특가 목록 추출
        deal_items = page.locator("#deal-list .deal").all()
        scraped_data = []

        for item in deal_items:
            name = item.locator(".name").text_content().strip()
            region = item.locator(".region").text_content().strip()
            room = item.locator(".room").text_content().strip()
            price = item.locator(".price").text_content().strip()
            stay = item.locator(".stay").text_content().strip()

            scraped_data.append([name, region, room, price, stay])

        print(f"총 {len(scraped_data)}건의 특가 상품 수집 완료.")

        # 6. CSV 파일로 저장
        filename = "weekly_deals.csv"
        headers = ["숙소명", "지역", "객실타입", "가격", "투숙기간"]

        # utf-8-sig 인코딩을 사용해야 한국어 엑셀에서 파일 열 때 글자가 깨지지 않습니다.
        with open(filename, mode="w", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(headers)
            writer.writerows(scraped_data)

        print(f"성공적으로 '{filename}' 파일로 저장되었습니다.")

        browser.close()


if __name__ == "__main__":
    main()
```

### 코드 주요 포인트 설명
1. **`storage_state="auth.json"`**: 사전에 저장한 `auth.json`을 사용하여 `localStorage` 로그인 상태를 유지한 채 접속합니다.
2. **팝업 처리 (`#notice-close`)**: 페이지 로딩 시 뜨는 공지 팝업이 '더 보기' 버튼 클릭을 막지 않도록 먼저 닫아줍니다.
3. **더 보기 처리 (`#more`)**:
   - 자바스크립트에 `0.3~2.5초` 무작위 지연시간이 적용되어 있습니다.
   - Playwright의 `.click()`은 버튼이 비활성화(`disabled`)되어 있으면 다시 활성화될 때까지 기다려주므로 안전하게 연속 클릭이 가능합니다.
   - 더 이상 가져올 데이터가 없어 JS가 `more.remove()`로 버튼을 삭제하면 `is_visible()`이 `False`가 되어 자동으로 반복문이 종료됩니다.
4. **CSV 저장 (`utf-8-sig`)**: 한글 텍스트 깨짐 방지를 위해 `utf-8-sig` 포맷으로 작성했습니다.