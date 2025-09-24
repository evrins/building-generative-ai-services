import asyncio
import re

import aiohttp
from bs4 import BeautifulSoup
from loguru import logger


def extract_urls(text: str) -> list[str]:
    url_pattern = r"(?P<url>https?:\/\/[^\s]+)"
    urls = re.findall(url_pattern, text)
    return urls


def parse_inner_text(html_sting: str) -> str:
    soup = BeautifulSoup(html_sting, "lxml")
    if content := soup.find('div', id='bodyContent'):
        return content.get_text()
    logger.warning('could not prase the html content')
    return ''


async def fetch(session: aiohttp.ClientSession, url: str) -> str:
    async with session.get(url) as response:
        html_string = await response.text()
        return parse_inner_text(html_string)


async def fetch_all(urls: list[str]) -> str:
    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36'
    }

    async with aiohttp.ClientSession(proxy='http://127.0.0.1:7890', headers=headers) as session:
        results = await asyncio.gather(
            *[fetch(session, url) for url in urls],
            return_exceptions=True
        )

    success_results = [result for result in results if isinstance(result, str)]
    if len(success_results) != len(urls):
        logger.warning('some urls could not be fetched')

    return ' '.join(success_results)
