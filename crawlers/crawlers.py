import requests
import urllib
from bs4 import BeautifulSoup
from constants import DEFAULT_HEADERS
from abc import ABC, abstractmethod
from models import CarSaleAdModel
from typing import List, Tuple
import asyncio
import aiohttp
import pandas as pd

class Crawler(ABC):
    @abstractmethod
    def crawl(self):
        pass

class KPCrawler(Crawler):
    def __init__(self, url="https://www.kupujemprodajem.com/automobili/pretraga", headers=DEFAULT_HEADERS):
        self._headers = headers
        self._url = url
    
    async def __fetch_parse_car_ads(self, session: aiohttp.ClientSession, page_num: int, delay: float) -> requests.Response:
        """
        Fetch and parse car ads from a single search result page.

        Args:
            session (aiohttp.ClientSession): Active HTTP session used for making requests.
            page_num (int): Page number to fetch from the search results.
            delay (float): Delay in seconds before making the request (for rate limiting).

        Returns:
            List[CarSaleAdModel]: List of parsed car ads from the given page.

        Raises:
            Exception: Any network or parsing error is caught and printed to console.
        """
        try:
            await asyncio.sleep(delay)
            
            params = { "categoryId": 2013, "page": page_num }
            async with session.get(self._url, params=params, headers=self._headers, timeout=10) as response:
                html: str = await response.text()
                car_ads: List[CarSaleAdModel] = list(self.__parse(html))
                return car_ads
        except Exception as err:
            print(str(err))

    def __parse(self, html: str) -> List[CarSaleAdModel]:
        """
        Parse car ads from a page's HTML source.

        Args:
            html (str): HTML content of the page.

        Yields:
            CarSaleAdModel: Parsed car ad model for each <article> element found.
        """
        soup = BeautifulSoup(html, features='lxml')

        for entity in soup.find_all('article'):
            published = entity.find("div", {'class': 'AdItem_postedStatus__4y6Ca'}).text
            price = entity.find('div', {'class': "AdItem_priceHolder__yVMOe"}).text
            details_link = entity.find("div", {"class": "AdItem_descriptionHolder__La9qE"}).find("a", {'class': 'Link_link__cqSOS'})['href']
            car_name = entity.find('div', {'class': 'AdItem_name__iOZvA'}).text

            car_ad_info = {
                'published': published,
                'price': price,
                'details_link': urllib.parse.urljoin(self._url, details_link),
                'car_name': car_name,
            }
            yield CarSaleAdModel(**car_ad_info)

    async def crawl(self, pages_range: Tuple[int, int]):
        """
        Crawl multiple pages of car ads and save results to a CSV file.

        Args:
            pages_range (Tuple[int, int]): Start and end page numbers (inclusive start, exclusive end).

        Side Effects:
            - Creates a CSV file containing the crawled car ad data in ./data/car_ads_links/.
        """
        page_start, page_end = pages_range
        async with aiohttp.ClientSession() as session:
            tasks = [self.__fetch_parse_car_ads(session, page, delay=4) for page in range(page_start, page_end)]
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            def flatten(array):
                out = []
                for sequence in array:
                    for element in sequence:
                        out.append(element)
                return out
            
            car_ads = list(map(lambda x: x.dict(), flatten(results)))
            df = pd.DataFrame(car_ads)
            df.to_csv(f"./data/car_ads_links/car_ads_{page_start}_{page_end}.csv", index=False)


class KPDetailsCrawler(Crawler):
    def crawl(self):
        pass

if __name__ == "__main__":
    kp_crawler = KPCrawler()

    page_ranges = [(1, 100), (101, 200), (201, 300), (301, 400), (401, 434)]
    for page_range in page_ranges:
        asyncio.run(kp_crawler.crawl(page_range))
