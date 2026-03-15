# backend/app/services/search_service.py
from sqlalchemy.orm import Session
from app.services.embedding_service import get_embedding
from app.services.vector_service import vector_service
from app.models.models import Memory, InvertedIndex
from typing import List, Dict, Any
import asyncio


async def search_memories(
    db: Session,
    user_id: str,
    query: str,
    level: int = None,
    limit: int = 10
) -> List[Dict[str, Any]]:
    """混合检索：向量 + 倒排索引"""

    # 1. 向量检索
    query_embedding = await get_embedding(query)
    vector_results = vector_service.search(
        query_embedding=query_embedding,
        user_id=user_id,
        level=level,
        limit=limit * 2
    )

    # 2. 倒排索引检索
    keywords = query.lower().split()
    keyword_memory_ids = set()
    for keyword in keywords:
        if len(keyword) < 2:
            continue
        indexes = db.query(InvertedIndex).filter(
            InvertedIndex.keyword.like(f"%{keyword}%")
        ).all()
        for idx in indexes:
            memory = db.query(Memory).filter(
                Memory.id == idx.memory_id,
                Memory.user_id == user_id,
                Memory.deleted_at.is_(None)
            ).first()
            if memory:
                keyword_memory_ids.add(memory.id)

    # 3. 合并结果
    memory_ids = [r["memory_id"] for r in vector_results]
    memory_ids.extend(list(keyword_memory_ids))

    # 4. 获取完整记忆
    results = []
    for memory_id in memory_ids[:limit]:
        memory = db.query(Memory).filter(Memory.id == memory_id).first()
        if memory:
            results.append({
                "id": memory.id,
                "content": memory.content,
                "summary": memory.summary,
                "level": memory.level,
                "importance": memory.importance,
                "created_at": memory.created_at
            })

    return results
