"""6장 방식(async): 같은 일을 async로. 새로 쓰는 말은 셋뿐이다."""
import asyncio

from playwright.async_api import async_playwright

URL = "https://crawlingstudy-dd3c9.web.app/03/apt/a01.html"


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page()
        await page.goto(URL)
        print(await page.locator(".name").inner_text())
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
