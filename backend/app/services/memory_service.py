# backend/app/services/memory_service.py
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
from app.models.models import Memory, MemoryTag, InvertedIndex
from app.schemas.memory import MemoryCreate, MemoryUpdate, MemoryLevelUpdate
from app.services.vector_service import vector_service
from datetime import datetime
from typing import List, Optional
import re


def create_memory(db: Session, user_id: str, data: MemoryCreate) -> Memory:
    memory = Memory(
        user_id=user_id,
        session_id=data.session_id,
        level=data.level,
        content=data.content,
        summary=data.summary,
        importance=data.importance
    )
    db.add(memory)
    db.commit()
    db.refresh(memory)

    # 添加到向量库
    try:
        vector_service.add_memory(
            memory_id=memory.id,
            content=memory.content,
            summary=memory.summary or "",
            user_id=user_id,
            level=memory.level,
            session_id=memory.session_id
        )
    except Exception as e:
        print(f"Vector service error: {e}")

    # 更新倒排索引
    update_inverted_index(db, memory)

    return memory


def get_memories(
    db: Session,
    user_id: str,
    level: Optional[int] = None,
    skip: int = 0,
    limit: int = 20
) -> tuple[List[Memory], int]:
    query = db.query(Memory).filter(
        Memory.user_id == user_id,
        Memory.deleted_at.is_(None)
    )

    if level is not None:
        query = query.filter(Memory.level == level)

    total = query.count()
    memories = query.order_by(Memory.created_at.desc()).offset(skip).limit(limit).all()

    return memories, total


def get_memory(db: Session, memory_id: str, user_id: str) -> Memory:
    memory = db.query(Memory).filter(
        Memory.id == memory_id,
        Memory.user_id == user_id,
        Memory.deleted_at.is_(None)
    ).first()

    if not memory:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Memory not found")

    # 更新访问信息
    memory.access_count += 1
    memory.last_accessed_at = datetime.now()
    db.commit()

    return memory


def update_memory(db: Session, memory_id: str, user_id: str, data: MemoryUpdate) -> Memory:
    memory = get_memory(db, memory_id, user_id)

    if data.content is not None:
        memory.content = data.content
    if data.summary is not None:
        memory.summary = data.summary
    if data.importance is not None:
        memory.importance = data.importance

    db.commit()
    db.refresh(memory)

    # 更新向量库
    try:
        vector_service.update_memory(
            memory_id=memory.id,
            content=memory.content,
            summary=memory.summary or "",
            level=memory.level
        )
    except Exception as e:
        print(f"Vector service error: {e}")

    # 更新倒排索引
    update_inverted_index(db, memory)

    return memory


def update_memory_level(db: Session, memory_id: str, user_id: str, level: int) -> Memory:
    if level not in [0, 1, 2, 3]:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail="Invalid level")

    memory = get_memory(db, memory_id, user_id)
    memory.level = level
    db.commit()
    db.refresh(memory)

    # 更新向量库
    try:
        vector_service.update_memory(
            memory_id=memory.id,
            content=memory.content,
            summary=memory.summary or "",
            level=memory.level
        )
    except Exception as e:
        print(f"Vector service error: {e}")

    return memory


def delete_memory(db: Session, memory_id: str, user_id: str):
    memory = get_memory(db, memory_id, user_id)
    memory.deleted_at = datetime.now()
    db.commit()

    # 从向量库删除
    try:
        vector_service.delete_memory(memory_id)
    except Exception as e:
        print(f"Vector service error: {e}")


def update_inverted_index(db: Session, memory: Memory):
    """更新倒排索引"""
    # 删除旧的索引
    db.query(InvertedIndex).filter(InvertedIndex.memory_id == memory.id).delete()

    # 提取关键词并创建新索引
    keywords = extract_keywords(memory.content)
    for keyword in keywords:
        index = InvertedIndex(keyword=keyword, memory_id=memory.id)
        db.add(index)

    db.commit()


def extract_keywords(text: str) -> List[str]:
    """简单的关键词提取"""
    # 转小写，提取英文单词
    words = re.findall(r'\b[a-zA-Z]{2,}\b', text.lower())
    # 去重
    return list(set(words))
