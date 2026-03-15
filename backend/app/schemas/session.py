# backend/app/schemas/session.py
from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import Optional, List


class MessageCreate(BaseModel):
    role: str
    content: str


class MessageResponse(MessageCreate):
    id: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SessionCreate(BaseModel):
    title: Optional[str] = None


class SessionUpdate(BaseModel):
    title: Optional[str] = None


class SessionResponse(BaseModel):
    id: str
    user_id: str
    title: Optional[str]
    started_at: datetime
    ended_at: Optional[datetime]

    model_config = ConfigDict(from_attributes=True)


class SessionDetailResponse(SessionResponse):
    messages: List[MessageResponse] = []
