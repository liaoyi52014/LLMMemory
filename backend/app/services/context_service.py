# backend/app/services/context_service.py
from sqlalchemy.orm import Session
from app.models.models import Memory
from app.services import search as search_service
from typing import List


async def get_injected_context(
    db: Session,
    user_id: str,
    session_id: str,
    query: str = None,
    max_tokens: int = 4000
) -> str:
    """获取注入上下文的记忆"""

    # 如果有查询，使用检索
    if query:
        memories = await search_service.search_memories(db, user_id, query, limit=5)
    else:
        # 否则获取所有层级的记忆
        from app.services import memory as memory_service
        all_memories, _ = memory_service.get_memories(db, user_id, limit=10)
        memories = [{
            "id": m.id,
            "content": m.content,
            "summary": m.summary,
            "level": m.level
        } for m in all_memories]

    # 格式化为上下文
    context_parts = []
    current_tokens = 0

    for memory in memories:
        level_name = {0: "瞬时", 1: "短期", 2: "长期", 3: "核心"}.get(memory["level"], "未知")
        text = f"[{level_name}记忆] {memory.get('summary', '') or memory['content'][:100]}"
        tokens = estimate_tokens(text)

        if current_tokens + tokens > max_tokens:
            break

        context_parts.append(text)
        current_tokens += tokens

    if not context_parts:
        return ""

    return "以下是用户的相关记忆:\n\n" + "\n\n".join(context_parts)


def estimate_tokens(text: str) -> int:
    """估算 token 数量"""
    # 简单估算：中文约 1.5 字符/token，英文约 4 字符/token
    chinese_chars = sum(1 for c in text if '\u4e00' <= c <= '\u9fff')
    english_chars = len(text) - chinese_chars
    return int(chinese_chars / 1.5 + english_chars / 4)
