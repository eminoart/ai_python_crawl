import csv
from playwright.sync_api import sync_playwright


def scrape_weekly_deals():
    with sync_playwright() as p:
        # 1. 브라우저 실행 및 auth.json으로 로그인 상태 적용
        browser = p.chromium.launch(headless=False)  # 동작 확인을 위해 False 설정 (완료 후 True로 변경 가능)
        context = browser.new_context(storage_state="auth.json")
        page = context.new_page()

        # 2. 페이지 이동
        page.goto("https://crawlingstudy-dd3c9.web.app/06/")

        # 3. 안내 팝업 모달이 띄워져 있다면 닫기 (클릭 방해 방지)
        notice_close_btn = page.locator("#notice-close")
        if notice_close_btn.is_visible():
            notice_close_btn.click()

        # 4. '더 보기' 버튼을 끝까지 누르기
        print("데이터를 불러오는 중입니다...")
        while True:
            more_btn = page.locator("#more")

            # '더 보기' 버튼이 화면에 없거나 삭제되었으면 모든 목록을 불러온 것이므로 반복 종료
            if not more_btn.is_visible():
                break

            # 0.3~2.5초 지연이 있으므로, 데이터 요청(API 응답)이 끝날 때까지 대기하며 클릭
            try:
                with page.expect_response("**/data/deals-*.json", timeout=10000):
                    more_btn.click()
            except Exception:
                # 더 이상 불러올 응답이 없거나 버튼이 사라진 경우 처리
                break

        # 5. 모든 특가 목록 추출
        deals_data = []
        deal_elements = page.locator("#deal-list .deal").all()

        for item in deal_elements:
            deal_id = item.get_attribute("data-deal-id") or ""
            name = item.locator(".name").inner_text()
            region = item.locator(".region").inner_text()
            room = item.locator(".room").inner_text()
            price = item.locator(".price").inner_text()
            stay = item.locator(".stay").inner_text()

            deals_data.append(
                {
                    "deal_id": deal_id,
                    "name": name,
                    "region": region,
                    "room": room,
                    "price": price,
                    "stay": stay,
                }
            )

        print(f"총 {len(deals_data)}건의 특가 상품 수집 완료!")

        # 6. CSV 파일로 저장 (한글 깨짐 방지를 위해 utf-8-sig 사용)
        csv_file = "weekly_deals.csv"
        fieldnames = ["deal_id", "name", "region", "room", "price", "stay"]

        with open(csv_file, mode="w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(deals_data)

        print(f"'{csv_file}'에 성공적으로 저장되었습니다.")

        browser.close()


if __name__ == "__main__":
    scrape_weekly_deals()
