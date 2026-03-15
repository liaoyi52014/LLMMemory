# backend/app/api/context.py
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.api.auth import get_current_user_dep
from app.models.models import User
from app.services import context as context_service

router = APIRouter(prefix="/api/context", tags=["context"])


@router.get("/{session_id}")
async def get_context(
    session_id: str,
    query: str = Query(None),
    max_tokens: int = Query(4000),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_dep)
):
    context = await context_service.get_injected_context(
        db, current_user.id, session_id, query, max_tokens
    )
    return {"context": context}
