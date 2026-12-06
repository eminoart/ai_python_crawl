제공해주신 조건(`auth.json` 로그인 상태 사용, '더 보기' 끝까지 클릭, 이번 주 특가 목록 CSV 저장)을 만족하는 **Playwright 동기(Sync) 파이썬 코드**입니다.

엑셀에서 한글이 깨지지 않도록 `utf-8-sig` 인코딩을 적용하여 저장하도록 작성했습니다.

### 파이썬 코드

```python
import csv
import time
from playwright.sync_api import sync_playwright

def main():
    with sync_playwright() as p:
        # 브라우저 실행 (headless=False로 설정하면 작동 과정을 눈으로 확인할 수 있습니다)
        browser = p.chromium.launch(headless=False)
        
        # auth.json 파일에서 로그인 세션 상태를 불러와 컨텍스트 생성
        try:
            context = browser.new_context(storage_state="auth.json")
        except Exception as e:
            print(f"auth.json 파일을 불러오는데 실패했습니다: {e}")
            print("로그인 상태 없이 진행합니다.")
            context = browser.new_context()

        page = context.new_page()
        
        # 목표 페이지 이동
        url = "https://crawlingstudy-dd3c9.web.app/06/"
        print(f"{url} 페이지로 이동 중...")
        page.goto(url)
        page.wait_for_load_state("networkidle")

        # 1. '더 보기' 버튼이 없을 때까지 반복 클릭
        print("'더 보기' 버튼 클릭 시작...")
        click_count = 0
        
        while True:
            # '더보기' 또는 '더 보기' 버튼 찾기
            more_button = page.locator("button:has-text('더보기'), button:has-text('더 보기')")
            
            # 버튼이 화면에 보이고 활성화되어 있는지 확인
            if more_button.is_visible() and more_button.is_enabled():
                try:
                    more_button.click()
                    click_count += 1
                    print(f"'더 보기' 클릭 ({click_count}회)")
                    
                    # 새로운 데이터가 로딩될 때까지 잠시 대기
                    page.wait_for_timeout(1000) 
                except Exception as e:
                    print(f"클릭 중 오류 발생 또는 더 이상 클릭할 수 없음: {e}")
                    break
            else:
                print("모든 상품을 불러왔습니다. ('더 보기' 버튼 없음)")
                break

        # 2. 이번 주 특가 목록 데이터 수집
        print("데이터 추출 중...")
        items_data = []

        # 카드 형태의 상품 목록 요소들을 선택 (해당 사이트의 특가 상품 카드 구조)
        # 06번 페이지의 상품 카드를 모두 가져옵니다.
        cards = page.locator(".card").all()

        for card in cards:
            try:
                # 상품명 (card-title 또는 h5 태그 등)
                title_el = card.locator(".card-title, h5").first
                title = title_el.inner_text().strip() if title_el.is_visible() else "제목 없음"
                
                # 가격 정보
                price_el = card.locator(".price, .card-text, p").first
                price = price_el.inner_text().strip() if price_el.is_visible() else "가격 정보 없음"

                # 빈 카드가 아닌 경우에만 추가
                if title:
                    items_data.append({
                        "상품명": title,
                        "가격": price
                    })
            except Exception as e:
                continue

        print(f"총 {len(items_data)}개의 상품을 수집했습니다.")

        # 3. CSV 파일로 저장 (한글 깨짐 방지를 위해 utf-8-sig 사용)
        csv_filename = "weekly_deals.csv"
        fieldnames = ["상품명", "가격"]

        with open(csv_filename, mode="w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(items_data)

        print(f"성공적으로 '{csv_filename}' 파일에 저장되었습니다.")

        # 브라우저 종료
        browser.close()

if __name__ == "__main__":
    main()
```

---

### 코드 주요 특징 설명

1. **인증 정보 불러오기 (`storage_state="auth.json"`)**
   * `browser.new_context(storage_state="auth.json")`를 사용하여 사전 저장된 쿠키 및 세션 정보를 적용한 상태로 브라우저를 엽니다.

2. **'더 보기' 무한 클릭 로직 (`while True`)**
   * `page.locator("button:has-text('더보기'), ...")`를 통해 텍스트 기반으로 버튼을 유연하게 찾습니다.
   * `is_visible()`을 통해 더 이상 누를 버튼이 없으면 반복문을 자동으로 탈출합니다.
   * 클릭 후 `page.wait_for_timeout(1000)`을 주어 비동기로 불러오는 데이터를 기다립니다.

3. **CSV 저장 (`utf-8-sig`)**
   * 엑셀(Excel) 프로그램에서 켤 때 한글 깨짐 현상을 방지하기 위해 `utf-8-sig` 인코딩을 사용했습니다.

### 실행 방법
1. 스크립트가 있는 동일한 디렉토리에 `auth.json` 파일이 있는지 확인합니다.
2. 실행:
   ```bash
   python script_name.py
   ```