# backend/app/api/memories.py
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from app.core.database import get_db
from app.api.auth import get_current_user_dep
from app.models.models import User
from app.schemas.memory import (
    MemoryCreate, MemoryUpdate, MemoryLevelUpdate,
    MemoryResponse, MemoryListResponse, MemorySearchRequest
)
from app.services import memory as memory_service

router = APIRouter(prefix="/api/memories", tags=["memories"])


@router.post("", response_model=MemoryResponse, status_code=201)
def create_memory(
    data: MemoryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_dep)
):
    return memory_service.create_memory(db, current_user.id, data)


@router.get("", response_model=MemoryListResponse)
def get_memories(
    level: Optional[int] = Query(None),
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_dep)
):
    memories, total = memory_service.get_memories(db, current_user.id, level, skip, limit)
    return MemoryListResponse(items=memories, total=total)


@router.get("/{memory_id}", response_model=MemoryResponse)
def get_memory(
    memory_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_dep)
):
    return memory_service.get_memory(db, memory_id, current_user.id)


@router.put("/{memory_id}", response_model=MemoryResponse)
def update_memory(
    memory_id: str,
    data: MemoryUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_dep)
):
    return memory_service.update_memory(db, memory_id, current_user.id, data)


@router.patch("/{memory_id}/level", response_model=MemoryResponse)
def update_memory_level(
    memory_id: str,
    data: MemoryLevelUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_dep)
):
    return memory_service.update_memory_level(db, memory_id, current_user.id, data.level)


@router.delete("/{memory_id}", status_code=204)
def delete_memory(
    memory_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_dep)
):
    memory_service.delete_memory(db, memory_id, current_user.id)
    return None
