"""실전 상자: books.toscrape.com 첫 화면의 책을 CSS 스키마로 뽑아 센다."""
import asyncio
import json

from crawl4ai import (AsyncWebCrawler, BrowserConfig, CrawlerRunConfig,
                      JsonCssExtractionStrategy)

URL = "https://books.toscrape.com/"
USER_AGENT = "my-crawler/1.0 (+https://example.com/contact)"
SCHEMA = {  # 2장 실전 상자의 셀렉터를 스키마로 옮김
    "name": "책",
    "baseSelector": "article.product_pod",
    "fields": [
        {"name": "제목", "selector": "h3 a", "type": "attribute",
         "attribute": "title"},
        {"name": "가격", "selector": ".price_color", "type": "text"},
    ],
}


async def main():
    browser = BrowserConfig(user_agent=USER_AGENT)
    strategy = JsonCssExtractionStrategy(SCHEMA)
    config = CrawlerRunConfig(extraction_strategy=strategy,
                              check_robots_txt=True)
    async with AsyncWebCrawler(config=browser) as crawler:
        result = await crawler.arun(url=URL, config=config)
    if not result.success:
        print("실패:", result.status_code, result.error_message)
        return
    books = json.loads(result.extracted_content)
    print(f"CSS 스키마로 뽑은 책: {len(books)}권 (2장에서 센 개수 20)")
    print("첫 책:", books[0])


if __name__ == "__main__":
    asyncio.run(main())
