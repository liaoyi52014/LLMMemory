# backend/app/api/extraction.py
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.api.auth import get_current_user_dep
from app.models.models import User
from app.schemas.memory import ExtractRequest
from app.services import extraction as extraction_service

router = APIRouter(prefix="/api/extraction", tags=["extraction"])


@router.post("/extract")
async def extract_memories(
    data: ExtractRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_dep)
):
    # 验证会话归属
    from app.services import session as session_service
    session_service.get_session(db, data.session_id, current_user.id)

    memories = await extraction_service.extract_memories_from_session(
        db, data.session_id, current_user.id
    )

    return {"extracted": len(memories), "memories": memories}
