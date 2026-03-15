# backend/app/services/maintenance_service.py
from sqlalchemy.orm import Session
from app.models.models import Memory
from app.services.vector_service import vector_service
from datetime import datetime, timedelta
from apscheduler.schedulers.asyncio import AsyncIOScheduler
import logging

logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler()


async def update_short_term_importance(db: Session):
    """更新短期记忆的重要性评分"""
    # 获取最近7天未被访问的短期记忆
    week_ago = datetime.now() - timedelta(days=7)
    memories = db.query(Memory).filter(
        Memory.level == 1,
        Memory.deleted_at.is_(None),
        Memory.last_accessed_at < week_ago
    ).all()

    for memory in memories:
        # 根据访问次数调整重要性
        if memory.access_count > 5:
            memory.importance = min(1.0, memory.importance + 0.1)
        else:
            memory.importance = max(0.1, memory.importance - 0.05)

    db.commit()
    logger.info(f"Updated importance for {len(memories)} short-term memories")


async def check_memory_upgrade(db: Session):
    """检查并升级记忆"""
    # 短期记忆频繁访问 -> 升级到长期
    memories = db.query(Memory).filter(
        Memory.level == 1,
        Memory.deleted_at.is_(None),
        Memory.access_count >= 5,
        Memory.importance > 0.7
    ).all()

    for memory in memories:
        memory.level = 2
        # 更新向量库
        try:
            vector_service.update_memory(
                memory_id=memory.id,
                content=memory.content,
                summary=memory.summary or "",
                level=memory.level
            )
        except Exception as e:
            logger.error(f"Vector update error: {e}")

    db.commit()
    logger.info(f"Upgraded {len(memories)} memories to long-term")


async def check_memory_downgrade(db: Session):
    """检查并降级/删除记忆"""
    # 90天未访问的长期记忆 -> 删除
    days_ago = datetime.now() - timedelta(days=90)
    memories = db.query(Memory).filter(
        Memory.level == 2,
        Memory.deleted_at.is_(None),
        Memory.last_accessed_at < days_ago
    ).all()

    for memory in memories:
        memory.deleted_at = datetime.now()
        try:
            vector_service.delete_memory(memory.id)
        except Exception as e:
            logger.error(f"Vector delete error: {e}")

    db.commit()
    logger.info(f"Deleted {len(memories)} unused long-term memories")


def setup_scheduler(db: Session):
    """设置定时任务"""
    scheduler.add_job(
        lambda: update_short_term_importance(db),
        'interval',
        hours=1,
        id='update_importance'
    )

    scheduler.add_job(
        lambda: check_memory_upgrade(db),
        'cron',
        hour=2,
        id='check_upgrade'
    )

    scheduler.add_job(
        lambda: check_memory_downgrade(db),
        'cron',
        hour=3,
        id='check_downgrade'
    )

    scheduler.start()
    logger.info("Scheduler started")
