import csv
import time
from playwright.sync_api import sync_playwright

def run():
    with sync_playwright() as p:
        # 1. 브라우저 실행 및 저장된 로그인 상태(auth.json) 불러오기
        browser = p.chromium.launch(headless=False)  # 동작 확인을 위해 False 설정 (완료 후 True로 변경 가능)
        context = browser.new_context(storage_state="auth.json")
        page = context.new_page()

        # 2. 목표 페이지 이동
        page.goto("https://crawlingstudy-dd3c9.web.app/06/")
        page.wait_for_load_state("networkidle")

        # 3. 안내 팝업창이 띄워져 있다면 닫기
        notice_close_btn = page.locator("#notice-close")
        if notice_close_btn.is_visible():
            notice_close_btn.click()

        # 4. '더 보기' 버튼이 사라질 때까지 끝까지 클릭하기
        more_button = page.locator("#more")
        
        print("데이터를 모두 불러오는 중입니다...")
        while True:
            # 더 보기 버튼이 더 이상 존재하지 않거나 보이지 않으면 루프 종료
            if not more_button.is_visible():
                break

            try:
                # 버튼이 활성화(disabled가 해제)될 때까지 기다렸다가 클릭
                # Playwright의 click()은 버튼이 활성화될 때까지 자동으로 대기합니다.
                more_button.click(timeout=5000)
                
                # 느린 서버 흉내(0.3~2.5초 대기)에 맞춰 잠시 대기
                time.sleep(0.5)
            except Exception:
                # 더 이상 클릭할 수 없거나 버튼이 삭제된 경우
                break

        print("모든 목록을 불러왔습니다. 데이터를 수집합니다.")

        # 5. 목록 데이터 추출하기
        deals_data = []
        deal_items = page.locator("#deal-list .deal").all()

        for item in deal_items:
            name = item.locator(".name").inner_text().strip()
            region = item.locator(".region").inner_text().strip()
            room = item.locator(".room").inner_text().strip()
            price = item.locator(".price").inner_text().strip()
            stay = item.locator(".stay").inner_text().strip()

            deals_data.append([name, region, room, price, stay])

        # 6. CSV 파일로 저장 (엑셀 한글 깨짐 방지를 위해 utf-8-sig 사용)
        filename = "weekly_deals.csv"
        with open(filename, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f)
            # 헤더(열 이름) 작성
            writer.writerow(["숙소명", "지역", "객실 타입", "가격", "투숙 기간"])
            # 데이터 작성
            writer.writerows(deals_data)

        print(f"총 {len(deals_data)}건의 특가 목록이 '{filename}'에 저장되었습니다.")

        browser.close()

if __name__ == "__main__":
    run()
