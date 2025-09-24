from fastapi import Body

from app.rag.service import vector_service
from app.rag.transform import embed
from app.schemas import TextModelRequest
from app.scraper import extract_urls, fetch_all

from loguru import logger


async def get_urls_content(body: TextModelRequest = Body(...)) -> str:
    urls = extract_urls(body.prompt)
    if urls:
        try:
            urls_content = await fetch_all(urls)
            return urls_content
        except Exception as e:
            logger.warning(f'failed to fetch on or several urls - Error: {e}')

    return ""


async def get_rag_content(body: TextModelRequest = Body(...)) -> str:
    rag_content = await vector_service.search(
        'knowledgebase',
        embed(body.prompt),
        3,
        0.7
    )
    rag_content_str = '\n'.join([c.payload['original_text'] for c in rag_content])
    return rag_content_str
