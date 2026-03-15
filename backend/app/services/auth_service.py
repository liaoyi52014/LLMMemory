# backend/app/services/auth_service.py
from sqlalchemy.orm import Session
from app.models.models import User, TokenBlacklist
from app.core.security import verify_password, get_password_hash, create_access_token, create_refresh_token, decode_token
from app.schemas.auth import Token
from datetime import datetime
from fastapi import HTTPException


def register_user(db: Session, username: str, password: str) -> User:
    # 检查用户是否已存在
    existing = db.query(User).filter(User.username == username).first()
    if existing:
        raise HTTPException(status_code=400, detail="Username already exists")

    # 创建用户
    user = User(
        username=username,
        password_hash=get_password_hash(password)
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate_user(db: Session, username: str, password: str) -> User:
    user = db.query(User).filter(User.username == username).first()
    if not user or not verify_password(password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return user


def create_tokens(user_id: str, username: str) -> Token:
    access_token = create_access_token({"sub": user_id, "username": username})
    refresh_token = create_refresh_token({"sub": user_id, "username": username})
    return Token(access_token=access_token, refresh_token=refresh_token)


def refresh_access_token(db: Session, refresh_token: str) -> Token:
    # 检查黑名单
    blacklisted = db.query(TokenBlacklist).filter(TokenBlacklist.token == refresh_token).first()
    if blacklisted:
        raise HTTPException(status_code=401, detail="Token has been revoked")

    payload = decode_token(refresh_token)
    if not payload or payload.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid refresh token")

    user_id = payload.get("sub")
    username = payload.get("username")

    return create_tokens(user_id, username)


def logout(db: Session, token: str) -> None:
    payload = decode_token(token)
    if payload:
        expires_at = datetime.fromtimestamp(payload.get("exp"))
        blacklisted = TokenBlacklist(token=token, expires_at=expires_at)
        db.add(blacklisted)
        db.commit()


def get_current_user(db: Session, token: str) -> User:
    # 检查黑名单
    blacklisted = db.query(TokenBlacklist).filter(TokenBlacklist.token == token).first()
    if blacklisted:
        raise HTTPException(status_code=401, detail="Token has been revoked")

    payload = decode_token(token)
    if not payload or payload.get("type") != "access":
        raise HTTPException(status_code=401, detail="Invalid token")

    user_id = payload.get("sub")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    return user
