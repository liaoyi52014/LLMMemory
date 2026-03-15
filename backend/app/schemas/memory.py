# backend/app/schemas/memory.py
from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import Optional, List


class MemoryCreate(BaseModel):
    content: str
    summary: Optional[str] = None
    level: int = 1
    importance: float = 0.5
    session_id: Optional[str] = None


class MemoryUpdate(BaseModel):
    content: Optional[str] = None
    summary: Optional[str] = None
    importance: Optional[float] = None


class MemoryLevelUpdate(BaseModel):
    level: int


class MemoryResponse(BaseModel):
    id: str
    user_id: str
    session_id: Optional[str]
    level: int
    content: str
    summary: Optional[str]
    importance: float
    access_count: int
    last_accessed_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class MemoryListResponse(BaseModel):
    items: List[MemoryResponse]
    total: int


class MemorySearchRequest(BaseModel):
    query: str
    level: Optional[int] = None
    limit: int = 10


class ExtractRequest(BaseModel):
    session_id: str
