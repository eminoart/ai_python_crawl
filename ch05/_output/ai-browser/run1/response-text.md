Playwright Python을 사용하여 `auth.json` 로그인 상태를 불러오고, '더 보기' 버튼이 사라질 때까지 계속 클릭한 후 제품 목록을 CSV로 저장하는 코드입니다.

한국어 엑셀에서 인코딩이 깨지지 않도록 `utf-8-sig` 옵션을 사용했습니다.

### 파이썬 코드

```python
import csv
import time
from playwright.sync_api import sync_playwright


def main():
    with sync_playwright() as p:
        # 브라우저 실행 (headless=False로 설정하면 작동 과정을 눈으로 확인할 수 있습니다)
        browser = p.chromium.launch(headless=False)

        # auth.json 파일에서 인증(로그인) 상태를 불러와 컨텍스트 생성
        context = browser.new_context(storage_state="auth.json")
        page = context.new_page()

        # 목표 페이지로 이동
        print("페이지로 이동 중...")
        page.goto("https://crawlingstudy-dd3c9.web.app/06/")
        page.wait_for_load_state("networkidle")

        # 1. '더 보기' 버튼 끝까지 누르기 Loop
        print("'더 보기' 버튼을 끝까지 누릅니다...")
        while True:
            try:
                # '더 보기' 버튼 요소 찾기 (텍스트 기반)
                more_button = page.get_by_role("button", name="더 보기")

                # 버튼이 화면에 보이고 클릭 가능한 상태인지 확인
                if more_button.is_visible():
                    more_button.click()
                    # 새로운 데이터가 로드될 때까지 잠시 대기 (네트워크 상태에 따라 조절)
                    page.wait_for_timeout(1000)
                else:
                    print("더 이상 눌러야 할 '더 보기' 버튼이 없습니다.")
                    break
            except Exception as e:
                # 버튼을 찾지 못하거나 더 이상 클릭할 수 없는 경우 반복문 종료
                print("모든 상품 로드 완료.")
                break

        # 2. 데이터 수집 (이번 주 특가 목록)
        print("데이터 추출 중...")
        products_data = []

        # 상품 카드들을 모두 가져옴 (해당 사이트의 카드는 .card 클래스를 사용)
        cards = page.locator(".card").all()

        for card in cards:
            # 제목 추출 (.card-title)
            title_el = card.locator(".card-title")
            title = title_el.inner_text().strip() if title_el.count() > 0 else ""

            # 가격 정보 추출 (.price 또는 .card-body 내 텍스트)
            # 사이트 구조상 price 클래스나 텍스트 위치를 가져옵니다.
            price_el = card.locator(".price")
            if price_el.count() > 0:
                price = price_el.inner_text().strip()
            else:
                # price 클래스가 없을 경우 카드 내부의 두 번째 p 태그 등 텍스트 추출
                paragraphs = card.locator(".card-body p").all()
                price = (
                    paragraphs[0].inner_text().strip()
                    if len(paragraphs) > 0
                    else ""
                )

            # 데이터를 리스트에 추가 (제목이 있는 정상 데이터만 저장)
            if title:
                products_data.append({"title": title, "price": price})

        print(f"총 {len(products_data)}개의 상품을 수집했습니다.")

        # 3. CSV 파일로 저장
        filename = "weekly_deals.csv"
        with open(filename, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=["title", "price"])
            writer.writeheader()
            writer.writerows(products_data)

        print(f"성공적으로 '{filename}' 파일에 저장되었습니다.")

        # 브라우저 종료
        browser.close()


if __name__ == "__main__":
    main()
```

### 코드 주요 설명

1. **`storage_state="auth.json"`**: `browser.new_context()` 호출 시 저장해 둔 `auth.json` 쿠키 및 세션 정보를 적용하여 로그인된 상태로 접속합니다.
2. **'더 보기' 클릭 루프 (`while True`)**: 
   - `page.get_by_role("button", name="더 보기")`를 통해 버튼을 찾습니다.
   - `is_visible()`로 버튼이 여전히 남아있는지 체크하고, 더 이상 버튼이 보이지 않거나 클릭이 안 되면 반복문을 빠져나옵니다.
   - `page.wait_for_timeout(1000)`을 통해 클릭 후 서버에서 새 데이터를 불러올 시간을 줍니다.
3. **데이터 추출**: `.card` 단위로 아이템을 순회하며 상품명(`title`)과 가격(`price`)을 텍스트로 추출합니다.
4. **CSV 저장 (`utf-8-sig`)**: 엑셀(Excel)에서 한글이 깨지지 않도록 BOM이 포함된 `utf-8-sig` 인코딩을 지정해 저장합니다.