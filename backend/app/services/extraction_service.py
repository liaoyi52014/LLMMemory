# backend/app/services/extraction_service.py
from sqlalchemy.orm import Session
from app.models.models import Memory, Message
from app.schemas.memory import MemoryCreate
from app.services import memory as memory_service
from openai import AsyncOpenAI
from app.config import settings
from typing import List, Dict, Any
import json


async def extract_memories_from_session(db: Session, session_id: str, user_id: str) -> List[Memory]:
    """从会话中提取记忆"""

    # 获取会话消息
    messages = db.query(Message).filter(
        Message.session_id == session_id
    ).order_by(Message.created_at.desc()).limit(10).all()

    if not messages:
        return []

    # 构建对话内容
    conversation = "\n".join([f"{m.role}: {m.content}" for m in reversed(messages)])

    # 调用 LLM 提取
    try:
        extracted = await call_llm_extraction(conversation)
    except Exception as e:
        # 兜底：使用简单规则提取
        extracted = rule_based_extraction(conversation)

    # 创建记忆
    memories = []
    for item in extracted.get("facts", []):
        memory_data = MemoryCreate(
            content=item.get("content", ""),
            summary=item.get("summary", ""),
            level=1,  # 默认短期记忆
            importance=item.get("importance", 0.5),
            session_id=session_id
        )
        memory = memory_service.create_memory(db, user_id, memory_data)
        memories.append(memory)

    return memories


async def call_llm_extraction(conversation: str) -> Dict[str, Any]:
    """调用 LLM 提取记忆"""
    if not settings.OPENAI_API_KEY:
        return {"facts": []}

    client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

    prompt = f"""分析以下对话，提取重要信息：

对话内容:
{conversation}

请提取关键信息，JSON格式:
{{
    "facts": [
        {{"content": "具体信息", "summary": "摘要", "importance": 0.8}},
        ...
    ]
}}

注意：只返回 JSON，不要其他内容。"""

    response = await client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3
    )

    content = response.choices[0].message.content
    # 解析 JSON
    try:
        return json.loads(content)
    except:
        return {"facts": []}


def rule_based_extraction(conversation: str) -> Dict[str, Any]:
    """基于规则的兜底提取"""
    # 简单实现：提取所有句子作为facts
    sentences = conversation.split("\n")
    facts = []
    for sentence in sentences:
        if len(sentence) > 10:
            facts.append({
                "content": sentence,
                "summary": sentence[:50],
                "importance": 0.5
            })
    return {"facts": facts[:5]}
