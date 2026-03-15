# backend/app/services/session_service.py
from sqlalchemy.orm import Session
from app.models.models import Session as SessionModel, Message
from app.schemas.session import SessionCreate, SessionUpdate, SessionDetailResponse
from datetime import datetime
from fastapi import HTTPException
from typing import List


def create_session(db: Session, user_id: str, data: SessionCreate) -> SessionModel:
    session = SessionModel(
        user_id=user_id,
        title=data.title or f"会话 {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def get_sessions(db: Session, user_id: str, skip: int = 0, limit: int = 20) -> List[SessionModel]:
    return db.query(SessionModel).filter(
        SessionModel.user_id == user_id,
        SessionModel.ended_at.is_(None)
    ).offset(skip).limit(limit).all()


def get_session(db: Session, session_id: str, user_id: str) -> SessionModel:
    session = db.query(SessionModel).filter(
        SessionModel.id == session_id,
        SessionModel.user_id == user_id
    ).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session


def get_session_detail(db: Session, session_id: str, user_id: str) -> SessionDetailResponse:
    session = get_session(db, session_id, user_id)
    messages = db.query(Message).filter(Message.session_id == session_id).order_by(Message.created_at).all()
    return SessionDetailResponse(
        id=session.id,
        user_id=session.user_id,
        title=session.title,
        started_at=session.started_at,
        ended_at=session.ended_at,
        messages=messages
    )


def end_session(db: Session, session_id: str, user_id: str) -> SessionModel:
    session = get_session(db, session_id, user_id)
    session.ended_at = datetime.now()
    db.commit()
    db.refresh(session)
    return session


def add_message(db: Session, session_id: str, role: str, content: str) -> Message:
    message = Message(session_id=session_id, role=role, content=content)
    db.add(message)
    db.commit()
    db.refresh(message)
    return message
