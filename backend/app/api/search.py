# backend/app/api/search.py
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.api.auth import get_current_user_dep
from app.models.models import User
from app.schemas.memory import MemorySearchRequest
from app.services import search as search_service
from typing import List, Dict, Any

router = APIRouter(prefix="/api/search", tags=["search"])


@router.post("", response_model=List[Dict[str, Any]])
async def search_memories(
    data: MemorySearchRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_dep)
):
    return await search_service.search_memories(
        db, current_user.id, data.query, data.level, data.limit
    )
