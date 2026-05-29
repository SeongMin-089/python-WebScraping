import asyncio
import aiohttp
from urllib.parse import quote
from app.config import get_secret


class NaverCafeScraper:
    NAVER_API_CAFE_ARTICLE = "https://openapi.naver.com/v1/search/cafearticle.json"
    NAVER_API_ID = get_secret("NAVER_API_ID")
    NAVER_API_SECRET = get_secret("NAVER_API_SECRET")

    @staticmethod
    async def fetch(session, url, headers):
        async with session.get(url, headers=headers) as response:
            if response.status == 200:
                result = await response.json()
                return result["items"]

            print("API 요청 실패:", response.status)
            print(await response.text())
            return []

    def unit_url(self, keyword, start):
        encoded_keyword = quote(keyword)

        return {
            "url": f"{self.NAVER_API_CAFE_ARTICLE}?query={encoded_keyword}&display=10&start={start}",
            "headers": {
                "X-Naver-Client-Id": self.NAVER_API_ID,
                "X-Naver-Client-Secret": self.NAVER_API_SECRET,
            },
        }

    async def search(self, keyword, total_page):
        apis = [
            self.unit_url(keyword, 1 + i * 10)
            for i in range(total_page)
        ]

        async with aiohttp.ClientSession() as session:
            all_data = await asyncio.gather(
                *[
                    NaverCafeScraper.fetch(session, api["url"], api["headers"])
                    for api in apis
                ]
            )

            articles = []

            for data in all_data:
                if data is not None:
                    for article in data:
                        articles.append(article)

            return articles

    def run(self, keyword, total_page):
        return asyncio.run(self.search(keyword, total_page))


if __name__ == "__main__":
    scraper = NaverCafeScraper()
    print(scraper.run("유니티 오류", 1))