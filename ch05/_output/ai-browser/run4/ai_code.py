import csv
import time
from playwright.sync_api import sync_playwright


def run():
    url = "https://crawlingstudy-dd3c9.web.app/06/"
    csv_filename = "weekly_specials.csv"

    with sync_playwright() as p:
        # 브라우저 실행 (headless=False로 설정하면 브라우저 동작을 눈으로 확인할 수 있습니다)
        browser = p.chromium.launch(headless=False)

        # 저장된 인증 정보(auth.json)를 사용하여 컨텍스트 생성
        context = browser.new_context(storage_state="auth.json")
        page = context.new_page()

        print("페이지에 접속 중...")
        page.goto(url)
        page.wait_for_load_state("networkidle")

        # '더 보기' 버튼이 없을 때까지 반복해서 클릭
        print("'더 보기' 버튼 클릭 시작...")
        while True:
            try:
                # '더 보기' 버튼 찾기 (버튼의 텍스트나 셀렉터에 따라 수정될 수 있음)
                # 예시 페이지의 구조에 맞춰 적절한 셀렉터 사용 (보통 id나 class, 혹은 text로 찾습니다)
                # 여기서는 텍스트가 '더 보기'인 버튼을 찾습니다.
                load_more_btn = page.get_by_role("button", name="더 보기")

                # 버튼이 화면에 보이지 않거나 더 이상 존재하지 않으면 탈출
                if (
                    not load_more_btn.is_visible()
                    or not load_more_btn.is_enabled()
                ):
                    print("모든 '더 보기'가 완료되었습니다.")
                    no_more = True
                    break

                # 버튼 클릭
                load_more_btn.click()
                # 데이터가 로드될 때까지 잠시 대기
                time.sleep(1)

            except Exception as e:
                # 더 이상 버튼을 찾을 수 없거나 에러가 발생하면 루프 종료
                print("'더 보기' 버튼을 더 이상 찾을 수 없습니다.")
                break

        print("데이터 추출 중...")
        # 특가 목록 아이템들을 선택 (페이지 구조에 맞게 셀렉터 수정 필요)
        # 예시 사이트의 아이템 카드 영역을 지정합니다.
        items = page.locator(".card")  # 일반적인 카드 형태라 가정

        # 데이터 수집을 위한 리스트
        data = []
        count = items.count()

        for i in range(count):
            item = items.nth(i)
            try:
                # 상품명, 가격 등의 정보를 추출 (실제 HTML 구조에 맞게 셀렉터 조정 필요)
                title = item.locator(".card-title").inner_text().strip()
                price = item.locator(".card-price").inner_text().strip()

                data.append({"Title": title, "Price": price})
            except Exception as e:
                print(f"{i}번째 아이템 추출 중 에러 발생: {e}")

        # CSV 파일로 저장
        print(f"총 {len(data)}개의 데이터를 {csv_filename}에 저장합니다.")
        with open(
            csv_filename, mode="w", encoding="utf-8-sig", newline=""
        ) as f:
            writer = csv.DictWriter(f, fieldnames=["Title", "Price"])
            writer.writeheader()
            writer.writerows(data)

        print("저장 완료!")
        browser.close()


if __name__ == "__main__":
    run()
