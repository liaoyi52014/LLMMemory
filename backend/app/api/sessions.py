# backend/app/api/sessions.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.api.auth import get_current_user_dep
from app.models.models import User
from app.schemas.session import SessionCreate, SessionUpdate, SessionResponse, SessionDetailResponse, MessageCreate
from app.services import session_service

router = APIRouter(prefix="/api/sessions", tags=["sessions"])


@router.post("", response_model=SessionResponse, status_code=201)
def create_session(
    data: SessionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_dep)
):
    return session_service.create_session(db, current_user.id, data)


@router.get("", response_model=List[SessionResponse])
def get_sessions(
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_dep)
):
    return session_service.get_sessions(db, current_user.id, skip, limit)


@router.get("/{session_id}", response_model=SessionDetailResponse)
def get_session(
    session_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_dep)
):
    return session_service.get_session_detail(db, session_id, current_user.id)


@router.delete("/{session_id}", response_model=SessionResponse)
def end_session(
    session_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_dep)
):
    return session_service.end_session(db, session_id, current_user.id)


@router.post("/{session_id}/messages", status_code=201)
def add_message(
    session_id: str,
    data: MessageCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_dep)
):
    # 验证会话归属
    session_service.get_session(db, session_id, current_user.id)
    return session_service.add_message(db, session_id, data.role, data.content)
