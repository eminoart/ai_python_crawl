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
