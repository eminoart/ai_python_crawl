"""2부 공통 틀: 주소 하나를 Crawl4AI로 받는다. URL과 설정만 바꿔 쓴다."""
import asyncio

from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig

URL = "https://crawlingstudy-dd3c9.web.app/03/apt/a01.html"
USER_AGENT = "my-crawler/1.0 (+https://example.com/contact)"


async def main():
    browser = BrowserConfig(user_agent=USER_AGENT)
    config = CrawlerRunConfig(check_robots_txt=True)  # 추출 설정은 여기에
    async with AsyncWebCrawler(config=browser) as crawler:
        result = await crawler.arun(url=URL, config=config)
    if not result.success:  # 페이지를 못 받았으면 이유를 찍고 끝
        print("실패:", result.status_code, result.error_message)
        return
    print(result.markdown)


if __name__ == "__main__":
    main()  # asyncio.run 없이 부름
