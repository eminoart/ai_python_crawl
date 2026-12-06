import csv
import os
from playwright.sync_api import sync_playwright

def run():
    url = "https://crawlingstudy-dd3c9.web.app/06/"
    auth_file = "auth.json"
    output_csv = "deals.csv"

    with sync_playwright() as p:
        # 브라우저 실행 (헤드리스 모드를 끄고 싶다면 headless=False로 설정)
        browser = p.chromium.launch(headless=True)
        
        # auth.json이 존재하면 context 생성 시 storage_state로 불러옴
        context_kwargs = {}
        if os.path.exists(auth_file):
            context_kwargs["storage_state"] = auth_file
            print(f"'{auth_file}'에서 로그인 상태를 불러왔습니다.")
        else:
            print(f"경고: '{auth_file}' 파일이 없습니다. 로그인이 풀릴 수 있습니다.")

        context = browser.new_context(**context_kwargs)
        page = context.new_page()

        print("페이지에 접속 중...")
        page.goto(url)

        # 처음 접속 시 '이번 주 안내' 팝업이 있다면 닫기
        try:
            notice_close_btn = page.locator("#notice-close")
            if notice_close_btn.is_visible(timeout=2000):
                notice_close_btn.click()
                print("안내 팝업을 닫았습니다.")
        except Exception:
            pass

        print("'더 보기' 버튼을 클릭하며 모든 목록을 불러오는 중...")
        
        # '더 보기' 버튼(#more)이 존재하고 활성화되어 있는 동안 계속 클릭
        while True:
            more_button = page.locator("#more")
            
            # 버튼이 화면에 없거나(다 불러와서 DOM에서 제거된 경우) 숨겨졌으면 중단
            if not more_button.is_visible():
                print("모든 목록을 불러왔습니다 ('더 보기' 버튼 소멸).")
                break
            
            try:
                # 버튼이 비활성화 상태('불러오는 중…')일 수 있으므로 잠시 대기 후 클릭
                more_button.click(timeout=5000)
                # 사이트 자체에 0.3~2.5초 지연이 있으므로 다음 데이터 로딩 대기
                page.wait_for_timeout(1000) 
            except Exception as e:
                print("더 이상 클릭할 수 없거나 로딩이 완료되었습니다.")
                break

        print("특가 목록 데이터 수집 중...")
        deal_elements = page.locator(".deal-list .deal").all()
        
        deals_data = []
        for deal in deal_elements:
            name = deal.locator(".name").inner_text().strip()
            region = deal.locator(".region").inner_text().strip()
            room = deal.locator(".room").inner_text().strip()
            price = deal.locator(".price").inner_text().strip()
            stay = deal.locator(".stay").inner_text().strip()

            deals_data.append({
                "숙소명": name,
                "지역": region,
                "객실": room,
                "가격": price,
                "투숙일정": stay
            })

        print(f"총 {len(deals_data)}개의 특가 상품을 수집했습니다.")

        # CSV 파일로 저장 (UTF-8-SIG 인코딩으로 엑셀에서 한글 깨짐 방지)
        with open(output_csv, mode="w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=["숙소명", "지역", "객실", "가격", "투숙일정"])
            writer.writeheader()
            writer.writerows(deals_data)

        print(f"'{output_csv}' 파일 저장이 완료되었습니다.")

        browser.close()

if __name__ == "__main__":
    run()
