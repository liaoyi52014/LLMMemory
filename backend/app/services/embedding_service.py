# backend/app/services/embedding_service.py
from openai import AsyncOpenAI
from app.config import settings
from typing import List
import asyncio

client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)


async def get_embedding(text: str) -> List[float]:
    """获取文本的 embedding"""
    if not settings.OPENAI_API_KEY:
        # 如果没有 API key，返回零向量
        return [0.0] * 1536

    try:
        response = await client.embeddings.create(
            model=settings.OPENAI_EMBEDDING_MODEL,
            input=text
        )
        return response.data[0].embedding
    except Exception as e:
        print(f"Embedding error: {e}")
        return [0.0] * 1536
