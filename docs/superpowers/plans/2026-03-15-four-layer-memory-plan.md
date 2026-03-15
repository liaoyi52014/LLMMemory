# 四层记忆上下文管理系统实现计划

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 构建一个通用的四层记忆上下文管理系统，支持多用户多会话，自动管理用户上下文

**Architecture:** 采用分层架构，后端 FastAPI + SQLite + ChromaDB，前端 React + TailwindCSS。核心是四层记忆的生命周期管理：瞬时记忆 → 短期记忆 → 长期记忆 → 核心记忆

**Tech Stack:**
- Backend: FastAPI, SQLAlchemy, Pydantic, ChromaDB
- Frontend: React, TailwindCSS, Axios
- Database: SQLite
- Vector: ChromaDB + OpenAI text-embedding-3-small

---

## Chunk 1: 项目基础架构

### 1.1 创建后端项目结构

**Files:**
- Create: `backend/app/__init__.py`
- Create: `backend/app/main.py`
- Create: `backend/app/config.py`
- Create: `backend/requirements.txt`
- Create: `backend/.env.example`
- Create: `backend/app/exceptions.py`

- [ ] **Step 1: 创建目录结构**

```bash
mkdir -p backend/app/{api,core,models,schemas,services}
mkdir -p backend/tests/{api,unit}
touch backend/app/__init__.py
touch backend/app/api/__init__.py
touch backend/app/core/__init__.py
touch backend/app/models/__init__.py
touch backend/app/schemas/__init__.py
touch backend/app/services/__init__.py
```

- [ ] **Step 2: 创建 requirements.txt**

```txt
fastapi==0.109.0
uvicorn[standard]==0.27.0
sqlalchemy==2.0.25
pydantic==2.5.3
pydantic-settings==2.1.0
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
chromadb==0.4.22
openai==1.10.0
python-multipart==0.0.6
httpx==0.26.0
apscheduler==3.10.4
pytest==7.4.4
pytest-asyncio==0.23.3
```

- [ ] **Step 3: 创建 config.py**

```python
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # App
    APP_NAME: str = "Memory System"
    DEBUG: bool = True
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Database
    DATABASE_URL: str = "sqlite:///./data/memory.db"

    # ChromaDB
    CHROMA_PERSIST_DIR: str = "./data/chroma"

    # OpenAI
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-small"

    class Config:
        env_file = ".env"


settings = Settings()
```

- [ ] **Step 4: 创建 main.py**

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings

app = FastAPI(title=settings.APP_NAME, debug=settings.DEBUG)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health_check():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
```

- [ ] **Step 5: 测试运行**

Run: `cd backend && pip install -r requirements.txt && python -m app.main`
Expected: 服务启动成功，访问 /health 返回 {"status": "ok"}

- [ ] **Step 6: Commit**

```bash
git add backend/
git commit -m "feat: init backend project structure"
```

---

### 1.2 数据库模型

**Files:**
- Create: `backend/app/core/database.py`
- Create: `backend/app/models/models.py`

- [ ] **Step 1: 创建数据库连接**

```python
# backend/app/core/database.py
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from app.config import settings

engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {}
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

- [ ] **Step 2: 创建 SQLAlchemy 模型**

```python
# backend/app/models/models.py
from sqlalchemy import Column, String, Integer, Float, DateTime, ForeignKey, Text, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base
import uuid


def generate_uuid():
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=generate_uuid)
    username = Column(String, unique=True, nullable=False, index=True)
    password_hash = Column(String, nullable=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    sessions = relationship("Session", back_populates="user")
    memories = relationship("Memory", back_populates="user")


class Session(Base):
    __tablename__ = "sessions"

    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    title = Column(String)
    started_at = Column(DateTime, server_default=func.now())
    ended_at = Column(DateTime, nullable=True)

    user = relationship("User", back_populates="sessions")
    memories = relationship("Memory", back_populates="session")
    messages = relationship("Message", back_populates="session")


class Memory(Base):
    __tablename__ = "memories"

    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    session_id = Column(String, ForeignKey("sessions.id"), nullable=True)
    level = Column(Integer, nullable=False, default=1)  # 0:瞬时, 1:短期, 2:长期, 3:核心
    content = Column(Text, nullable=False)
    summary = Column(String)
    importance = Column(Float, default=0.5)
    access_count = Column(Integer, default=0)
    last_accessed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    deleted_at = Column(DateTime, nullable=True)

    user = relationship("User", back_populates="memories")
    session = relationship("Session", back_populates="memories")
    tags = relationship("MemoryTag", back_populates="memory")


class Message(Base):
    __tablename__ = "messages"

    id = Column(String, primary_key=True, default=generate_uuid)
    session_id = Column(String, ForeignKey("sessions.id"), nullable=False)
    role = Column(String, nullable=False)  # user/assistant
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, server_default=func.now())

    session = relationship("Session", back_populates="messages")


class MemoryTag(Base):
    __tablename__ = "memory_tags"

    id = Column(String, primary_key=True, default=generate_uuid)
    memory_id = Column(String, ForeignKey("memories.id"), nullable=False)
    tag = Column(String, nullable=False)

    memory = relationship("Memory", back_populates="tags")


class InvertedIndex(Base):
    __tablename__ = "inverted_index"

    id = Column(String, primary_key=True, default=generate_uuid)
    keyword = Column(String, nullable=False, index=True)
    memory_id = Column(String, ForeignKey("memories.id"), nullable=False)


class TokenBlacklist(Base):
    __tablename__ = "token_blacklist"

    id = Column(String, primary_key=True, default=generate_uuid)
    token = Column(String, unique=True, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, server_default=func.now())
```

- [ ] **Step 3: 创建数据库初始化脚本**

```python
# backend/app/core/init_db.py
from app.core.database import engine, Base
from app.models.models import User, Session, Memory, Message, MemoryTag, InvertedIndex, TokenBlacklist


def init_db():
    Base.metadata.create_all(bind=engine)


if __name__ == "__main__":
    init_db()
    print("Database initialized!")
```

- [ ] **Step 4: 测试数据库初始化**

Run: `cd backend && python -m app.core.init_db`
Expected: 创建 data/memory.db 文件

- [ ] **Step 5: Commit**

```bash
git add backend/app/core/ backend/app/models/
git commit -m "feat: add database models and connection"
```

---

## Chunk 2: 认证系统

### 2.0 创建异常模块

**Files:**
- Create: `backend/app/exceptions.py`

- [ ] **Step 1: 创建异常模块**

```python
# backend/app/exceptions.py
from fastapi import HTTPException, status


def get_current_user(db, credentials):
    """获取当前用户的依赖函数"""
    from app.core.security import decode_token
    from app.models.models import User, TokenBlacklist
    from datetime import datetime

    token = credentials.credentials

    # 检查黑名单
    blacklisted = db.query(TokenBlacklist).filter(TokenBlacklist.token == token).first()
    if blacklisted:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has been revoked"
        )

    payload = decode_token(token)
    if not payload or payload.get("type") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token"
        )

    user_id = payload.get("sub")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    return user
```

### 2.1 Pydantic Schemas

**Files:**
- Create: `backend/app/schemas/user.py`
- Create: `backend/app/schemas/auth.py`

- [ ] **Step 1: 创建 user schemas**

```python
# backend/app/schemas/user.py
from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import Optional


class UserBase(BaseModel):
    username: str


class UserCreate(UserBase):
    password: str


class UserLogin(UserBase):
    password: str


class UserResponse(UserBase):
    id: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
```

- [ ] **Step 2: 创建 auth schemas**

```python
# backend/app/schemas/auth.py
from pydantic import BaseModel
from typing import Optional


class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class TokenRefresh(BaseModel):
    refresh_token: str


class TokenBlacklistRequest(BaseModel):
    token: str
```

- [ ] **Step 3: Commit**

```bash
git add backend/app/schemas/
git commit -m "feat: add auth schemas"
```

---

### 2.2 认证服务

**Files:**
- Create: `backend/app/core/security.py`
- Create: `backend/app/services/auth_service.py`

- [ ] **Step 1: 创建安全工具**

```python
# backend/app/core/security.py
from datetime import datetime, timedelta
from jose import JWTError, jwt
from passlib.context import CryptContext
from app.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def create_access_token(data: dict, expires_delta: timedelta = None) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire, "type": "access"})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm="HS256")


def create_refresh_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode.update({"exp": expire, "type": "refresh"})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm="HS256")


def decode_token(token: str) -> dict:
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
        return payload
    except JWTError:
        return None
```

- [ ] **Step 2: 创建认证服务**

```python
# backend/app/services/auth_service.py
from sqlalchemy.orm import Session
from app.models.models import User, TokenBlacklist
from app.core.security import verify_password, get_password_hash, create_access_token, create_refresh_token, decode_token
from app.schemas.auth import Token
from datetime import datetime
from fastapi import HTTPException


def register_user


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
```

- [ ] **Step 3: Commit**

```bash
git add backend/app/core/security.py backend/app/services/auth_service.py
git commit -m "feat: add authentication service"
```

---

### 2.3 认证 API

**Files:**
- Create: `backend/app/api/auth.py`

- [ ] **Step 1: 创建认证 API**

```python
# backend/app/api/auth.py
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.schemas.user import UserCreate, UserLogin, UserResponse
from app.schemas.auth import Token, TokenRefresh, TokenBlacklistRequest
from app.services.auth_service import register_user, authenticate_user, create_tokens, refresh_access_token, logout, get_current_user
from app.models.models import User

router = APIRouter(prefix="/api/auth", tags=["auth"])
security = HTTPBearer()


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(data: UserCreate, db: Session = Depends(get_db)):
    try:
        user = register_user(db, data.username, data.password)
        return user
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/login", response_model=Token)
def login(data: UserLogin, db: Session = Depends(get_db)):
    try:
        user = authenticate_user(db, data.username, data.password)
        return create_tokens(user.id, user.username)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/refresh", response_model=Token)
def refresh(data: TokenRefresh, db: Session = Depends(get_db)):
    try:
        return refresh_access_token(db, data.refresh_token)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/logout")
def logout_(data: TokenBlacklistRequest, db: Session = Depends(get_db), credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        logout(db, credentials.credentials)
        return {"message": "Logged out successfully"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# 依赖项：获取当前用户
def get_current_user_dep(credentials: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_db)):
    return get_current_user(db, credentials.credentials)
```

- [ ] **Step 2: 更新 main.py 引入路由**

```python
# backend/app/main.py (更新)
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.api import auth
from app.core.init_db import init_db

app = FastAPI(title=settings.APP_NAME, debug=settings.DEBUG)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 初始化数据库
init_db()

# 注册路由
app.include_router(auth.router)


@app.get("/health")
async def health_check():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
```

- [ ] **Step 3: 测试认证 API**

Run: `cd backend && python -m app.main`
测试注册: `curl -X POST http://localhost:8000/api/auth/register -H "Content-Type: application/json" -d '{"username":"test","password":"test123"}'`
测试登录: `curl -X POST http://localhost:8000/api/auth/login -H "Content-Type: application/json" -d '{"username":"test","password":"test123"}'`

- [ ] **Step 4: Commit**

```bash
git add backend/app/api/auth.py backend/app/main.py
git commit -m "feat: add auth API endpoints"
```

---

## Chunk 3: 会话管理

### 3.1 会话 Schemas

**Files:**
- Create: `backend/app/schemas/session.py`

- [ ] **Step 1: 创建会话 schemas**

```python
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
```

- [ ] **Step 2: Commit**

```bash
git add backend/app/schemas/session.py
git commit -m "feat: add session schemas"
```

---

### 3.2 会话服务与 API

**Files:**
- Create: `backend/app/services/session_service.py`
- Create: `backend/app/api/sessions.py`

- [ ] **Step 1: 创建会话服务**

```python
# backend/app/services/session_service.py
from sqlalchemy.orm import Session
from app.models.models import Session as SessionModel, Message
from app.schemas.session import SessionCreate, SessionUpdate, SessionDetailResponse
from datetime import datetime
from fastapi import HTTPException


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
```

- [ ] **Step 2: 创建会话 API**

```python
# backend/app/api/sessions.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.api.auth import get_current_user_dep
from app.models.models import User
from app.schemas.session import SessionCreate, SessionUpdate, SessionResponse, SessionDetailResponse, MessageCreate
from app.services import session as session_service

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
```

- [ ] **Step 3: 更新 main.py**

```python
# backend/app/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.api import auth, sessions
from app.core.init_db import init_db

app = FastAPI(title=settings.APP_NAME, debug=settings.DEBUG)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

init_db()
app.include_router(auth.router)
app.include_router(sessions.router)


@app.get("/health")
async def health_check():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
```

- [ ] **Step 4: Commit**

```bash
git add backend/app/services/session_service.py backend/app/api/sessions.py backend/app/main.py
git commit -m "feat: add session management"
```

---

## Chunk 4: 记忆管理 (CRUD)

### 4.1 记忆 Schemas

**Files:**
- Create: `backend/app/schemas/memory.py`

- [ ] **Step 1: 创建记忆 schemas**

```python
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
```

- [ ] **Step 2: Commit**

```bash
git add backend/app/schemas/memory.py
git commit -m "feat: add memory schemas"
```

---

### 4.2 ChromaDB 服务

**Files:**
- Create: `backend/app/services/vector_service.py`

- [ ] **Step 1: 创建向量服务**

```python
# backend/app/services/vector_service.py
import chromadb
from chromadb.config import Settings as ChromaSettings
from app.config import settings
from typing import List, Dict, Any, Optional
import uuid


class VectorService:
    def __init__(self):
        self.client = chromadb.PersistentClient(path=settings.CHROMA_PERSIST_DIR)
        self.collection = self.client.get_or_create_collection(
            name="memories",
            metadata={"description": "User memories vector store"}
        )

    def add_memory(
        self,
        memory_id: str,
        content: str,
        summary: str,
        user_id: str,
        level: int,
        session_id: Optional[str] = None
    ):
        """添加记忆到向量库"""
        self.collection.add(
            ids=[memory_id],
            documents=[content],
            metadatas=[{
                "user_id": user_id,
                "level": level,
                "summary": summary,
                "session_id": session_id
            }]
        )

    def update_memory(
        self,
        memory_id: str,
        content: str,
        summary: str,
        level: int
    ):
        """更新记忆向量"""
        self.collection.update(
            ids=[memory_id],
            documents=[content],
            metadatas=[{"summary": summary, "level": level}]
        )

    def delete_memory(self, memory_id: str):
        """删除记忆向量"""
        self.collection.delete(ids=[memory_id])

    def search(
        self,
        query_embedding: List[float],
        user_id: str,
        level: Optional[int] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """向量检索"""
        where = {"user_id": user_id}
        if level is not None:
            where["level"] = level

        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=limit,
            where=where
        )

        memories = []
        if results["ids"] and results["ids"][0]:
            for i, id_ in enumerate(results["ids"][0]):
                memories.append({
                    "memory_id": id_,
                    "content": results["documents"][0][i],
                    "summary": results["metadatas"][0][i].get("summary"),
                    "level": results["metadatas"][0][i].get("level"),
                    "distance": results["distances"][0][i] if "distances" in results else 0
                })
        return memories


# 全局向量服务实例
vector_service = VectorService()
```

- [ ] **Step 2: Commit**

```bash
git add backend/app/services/vector_service.py
git commit -m "feat: add vector service with ChromaDB"
```

---

### 4.3 记忆服务与 API

**Files:**
- Create: `backend/app/services/memory_service.py`
- Create: `backend/app/api/memories.py`

- [ ] **Step 1: 创建记忆服务**

```python
# backend/app/services/memory_service.py
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
from app.models.models import Memory, MemoryTag, InvertedIndex
from app.schemas.memory import MemoryCreate, MemoryUpdate, MemoryLevelUpdate
from app.services.vector_service import vector_service
from datetime import datetime
from typing import List, Optional
import hashlib


def create_memory(db: Session, user_id: str, data: MemoryCreate) -> Memory:
    memory = Memory(
        user_id=user_id,
        session_id=data.session_id,
        level=data.level,
        content=data.content,
        summary=data.summary,
        importance=data.importance
    )
    db.add(memory)
    db.commit()
    db.refresh(memory)

    # 添加到向量库
    vector_service.add_memory(
        memory_id=memory.id,
        content=memory.content,
        summary=memory.summary or "",
        user_id=user_id,
        level=memory.level,
        session_id=memory.session_id
    )

    # 更新倒排索引
    update_inverted_index(db, memory)

    return memory


def get_memories(
    db: Session,
    user_id: str,
    level: Optional[int] = None,
    skip: int = 0,
    limit: int = 20
) -> tuple[List[Memory], int]:
    query = db.query(Memory).filter(
        Memory.user_id == user_id,
        Memory.deleted_at.is_(None)
    )

    if level is not None:
        query = query.filter(Memory.level == level)

    total = query.count()
    memories = query.order_by(Memory.created_at.desc()).offset(skip).limit(limit).all()

    return memories, total


def get_memory(db: Session, memory_id: str, user_id: str) -> Memory:
    memory = db.query(Memory).filter(
        Memory.id == memory_id,
        Memory.user_id == user_id,
        Memory.deleted_at.is_(None)
    ).first()

    if not memory:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Memory not found")

    # 更新访问信息
    memory.access_count += 1
    memory.last_accessed_at = datetime.now()
    db.commit()

    return memory


def update_memory(db: Session, memory_id: str, user_id: str, data: MemoryUpdate) -> Memory:
    memory = get_memory(db, memory_id, user_id)

    if data.content is not None:
        memory.content = data.content
    if data.summary is not None:
        memory.summary = data.summary
    if data.importance is not None:
        memory.importance = data.importance

    db.commit()
    db.refresh(memory)

    # 更新向量库
    vector_service.update_memory(
        memory_id=memory.id,
        content=memory.content,
        summary=memory.summary or "",
        level=memory.level
    )

    # 更新倒排索引
    update_inverted_index(db, memory)

    return memory


def update_memory_level(db: Session, memory_id: str, user_id: str, level: int) -> Memory:
    if level not in [0, 1, 2, 3]:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail="Invalid level")

    memory = get_memory(db, memory_id, user_id)
    memory.level = level
    db.commit()
    db.refresh(memory)

    # 更新向量库
    vector_service.update_memory(
        memory_id=memory.id,
        content=memory.content,
        summary=memory.summary or "",
        level=memory.level
    )

    return memory


def delete_memory(db: Session, memory_id: str, user_id: str):
    memory = get_memory(db, memory_id, user_id)
    memory.deleted_at = datetime.now()
    db.commit()

    # 从向量库删除
    vector_service.delete_memory(memory_id)


def update_inverted_index(db: Session, memory: Memory):
    """更新倒排索引"""
    # 删除旧的索引
    db.query(InvertedIndex).filter(InvertedIndex.memory_id == memory.id).delete()

    # 提取关键词并创建新索引
    keywords = extract_keywords(memory.content)
    for keyword in keywords:
        index = InvertedIndex(keyword=keyword, memory_id=memory.id)
        db.add(index)

    db.commit()


def extract_keywords(text: str) -> List[str]:
    """简单的关键词提取"""
    import re
    # 转小写，提取英文单词和中文词
    words = re.findall(r'\b[a-zA-Z]{2,}\b', text.lower())
    # 去重
    return list(set(words))
```

- [ ] **Step 2: 创建记忆 API**

```python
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
```

- [ ] **Step 3: 更新 main.py**

```python
# backend/app/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.api import auth, sessions, memories
from app.core.init_db import init_db

app = FastAPI(title=settings.APP_NAME, debug=settings.DEBUG)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

init_db()
app.include_router(auth.router)
app.include_router(sessions.router)
app.include_router(memories.router)


@app.get("/health")
async def health_check():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
```

- [ ] **Step 4: Commit**

```bash
git add backend/app/services/memory_service.py backend/app/api/memories.py backend/app/main.py
git commit -m "feat: add memory CRUD API"
```

---

## Chunk 5: 记忆检索与上下文注入

### 5.1 检索服务

**Files:**
- Create: `backend/app/services/search_service.py`

- [ ] **Step 1: 创建 embedding 服务**

```python
# backend/app/services/embedding_service.py
from openai import AsyncOpenAI
from app.config import settings
from typing import List
import asyncio

client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)


async def get_embedding(text: str) -> List[float]:
    """获取文本的 embedding"""
    if not settings.OPENAI_API_KEY:
        # 如果没有 API key，返回零向量
        return [0.0] * 1536

    response = await client.embeddings.create(
        model=settings.OPENAI_EMBEDDING_MODEL,
        input=text
    )
    return response.data[0].embedding
```

- [ ] **Step 2: 创建检索服务**

```python
# backend/app/services/search_service.py
from sqlalchemy.orm import Session
from app.services.embedding_service import get_embedding
from app.services.vector_service import vector_service
from app.models.models import Memory, InvertedIndex
from typing import List, Dict, Any
import asyncio


async def search_memories(
    db: Session,
    user_id: str,
    query: str,
    level: int = None,
    limit: int = 10
) -> List[Dict[str, Any]]:
    """混合检索：向量 + 倒排索引"""

    # 1. 向量检索
    query_embedding = await get_embedding(query)
    vector_results = vector_service.search(
        query_embedding=query_embedding,
        user_id=user_id,
        level=level,
        limit=limit * 2
    )

    # 2. 倒排索引检索
    keywords = query.lower().split()
    keyword_memory_ids = set()
    for keyword in keywords:
        if len(keyword) < 2:
            continue
        indexes = db.query(InvertedIndex).filter(
            InvertedIndex.keyword.like(f"%{keyword}%")
        ).all()
        for idx in indexes:
            memory = db.query(Memory).filter(
                Memory.id == idx.memory_id,
                Memory.user_id == user_id,
                Memory.deleted_at.is_(None)
            ).first()
            if memory:
                keyword_memory_ids.add(memory.id)

    # 3. 合并结果
    memory_ids = [r["memory_id"] for r in vector_results]
    memory_ids.extend(list(keyword_memory_ids))

    # 4. 获取完整记忆
    results = []
    for memory_id in memory_ids[:limit]:
        memory = db.query(Memory).filter(Memory.id == memory_id).first()
        if memory:
            results.append({
                "id": memory.id,
                "content": memory.content,
                "summary": memory.summary,
                "level": memory.level,
                "importance": memory.importance,
                "created_at": memory.created_at
            })

    return results
```

- [ ] **Step 3: 创建搜索 API**

```python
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


@router.post("/search", response_model=List[Dict[str, Any]])
async def search_memories(
    data: MemorySearchRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_dep)
):
    return await search_service.search_memories(
        db, current_user.id, data.query, data.level, data.limit
    )
```

- [ ] **Step 4: 更新 main.py**

```python
# backend/app/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.api import auth, sessions, memories
from app.api.search import router as search_router
from app.core.init_db import init_db

app = FastAPI(title=settings.APP_NAME, debug=settings.DEBUG)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

init_db()
app.include_router(auth.router)
app.include_router(sessions.router)
app.include_router(memories.router)
app.include_router(search_router)


@app.get("/health")
async def health_check():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
```

- [ ] **Step 5: Commit**

```bash
git add backend/app/services/embedding_service.py backend/app/services/search_service.py backend/app/api/search.py backend/app/main.py
git commit -m "feat: add memory search with hybrid retrieval"
```

---

## Chunk 6: 记忆提取服务

### 6.1 提取服务

**Files:**
- Create: `backend/app/services/extraction_service.py`
- Create: `backend/app/api/extraction.py`

- [ ] **Step 1: 创建记忆提取服务**

```python
# backend/app/services/extraction_service.py
from sqlalchemy.orm import Session
from app.models.models import Memory, Message
from app.schemas.memory import MemoryCreate
from app.services import memory as memory_service
from openai import AsyncOpenAI
from app.config import settings
from typing import List, Dict, Any
import json


async def extract_memories_from_session(db: Session, session_id: str, user_id: str) -> List[Memory]:
    """从会话中提取记忆"""

    # 获取会话消息
    messages = db.query(Message).filter(
        Message.session_id == session_id
    ).order_by(Message.created_at.desc()).limit(10).all()

    if not messages:
        return []

    # 构建对话内容
    conversation = "\n".join([f"{m.role}: {m.content}" for m in reversed(messages)])

    # 调用 LLM 提取
    try:
        extracted = await call_llm_extraction(conversation)
    except Exception as e:
        # 兜底：使用简单规则提取
        extracted = rule_based_extraction(conversation)

    # 创建记忆
    memories = []
    for item in extracted.get("facts", []):
        memory_data = MemoryCreate(
            content=item.get("content", ""),
            summary=item.get("summary", ""),
            level=1,  # 默认短期记忆
            importance=item.get("importance", 0.5),
            session_id=session_id
        )
        memory = memory_service.create_memory(db, user_id, memory_data)
        memories.append(memory)

    return memories


async def call_llm_extraction(conversation: str) -> Dict[str, Any]:
    """调用 LLM 提取记忆"""
    client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

    prompt = f"""分析以下对话，提取重要信息：

对话内容:
{conversation}

请提取关键信息，JSON格式:
{{
    "facts": [
        {{"content": "具体信息", "summary": "摘要", "importance": 0.8}},
        ...
    ]
}}

注意：只返回 JSON，不要其他内容。"""

    response = await client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3
    )

    content = response.choices[0].message.content
    # 解析 JSON
    try:
        return json.loads(content)
    except:
        return {"facts": []}


def rule_based_extraction(conversation: str) -> Dict[str, Any]:
    """基于规则的兜底提取"""
    # 简单实现：提取所有句子作为facts
    sentences = conversation.split("\n")
    facts = []
    for sentence in sentences:
        if len(sentence) > 10:
            facts.append({
                "content": sentence,
                "summary": sentence[:50],
                "importance": 0.5
            })
    return {"facts": facts[:5]}
```

- [ ] **Step 2: 创建提取 API**

```python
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
```

- [ ] **Step 3: 更新 main.py**

```python
# backend/app/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.api import auth, sessions, memories
from app.api.search import router as search_router
from app.api.extraction import router as extraction_router
from app.core.init_db import init_db

app = FastAPI(title=settings.APP_NAME, debug=settings.DEBUG)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

init_db()
app.include_router(auth.router)
app.include_router(sessions.router)
app.include_router(memories.router)
app.include_router(search_router)
app.include_router(extraction_router)


@app.get("/health")
async def health_check():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
```

- [ ] **Step 4: Commit**

```bash
git add backend/app/services/extraction_service.py backend/app/api/extraction.py backend/app/main.py
git commit -m "feat: add memory extraction service"
```

---

## Chunk 7: 上下文注入 API

### 7.1 上下文服务

**Files:**
- Create: `backend/app/api/context.py`

- [ ] **Step 1: 创建上下文注入服务**

```python
# backend/app/services/context_service.py
from sqlalchemy.orm import Session
from app.models.models import Memory
from app.services import search as search_service
from typing import List
import tiktoken


async def get_injected_context(
    db: Session,
    user_id: str,
    session_id: str,
    query: str = None,
    max_tokens: int = 4000
) -> str:
    """获取注入上下文的记忆"""

    # 如果有查询，使用检索
    if query:
        memories = await search_service.search_memories(db, user_id, query, limit=5)
    else:
        # 否则获取所有层级的记忆
        from app.services import memory as memory_service
        all_memories, _ = memory_service.get_memories(db, user_id, limit=10)
        memories = [{
            "id": m.id,
            "content": m.content,
            "summary": m.summary,
            "level": m.level
        } for m in all_memories]

    # 格式化为上下文
    context_parts = []
    current_tokens = 0

    for memory in memories:
        level_name = {0: "瞬时", 1: "短期", 2: "长期", 3: "核心"}.get(memory["level"], "未知")
        text = f"[{level_name}记忆] {memory.get('summary', '') or memory['content'][:100]}"
        tokens = estimate_tokens(text)

        if current_tokens + tokens > max_tokens:
            break

        context_parts.append(text)
        current_tokens += tokens

    if not context_parts:
        return ""

    return "以下是用户的相关记忆:\n\n" + "\n\n".join(context_parts)


def estimate_tokens(text: str) -> int:
    """估算 token 数量"""
    # 简单估算：中文约 1.5 字符/token，英文约 4 字符/token
    chinese_chars = sum(1 for c in text if '\u4e00' <= c <= '\u9fff')
    english_chars = len(text) - chinese_chars
    return int(chinese_chars / 1.5 + english_chars / 4)
```

- [ ] **Step 2: 创建上下文 API**

```python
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
```

- [ ] **Step 3: 更新 main.py**

```python
# backend/app/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.api import auth, sessions, memories
from app.api.search import router as search_router
from app.api.extraction import router as extraction_router
from app.api.context import router as context_router
from app.core.init_db import init_db

app = FastAPI(title=settings.APP_NAME, debug=settings.DEBUG)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

init_db()
app.include_router(auth.router)
app.include_router(sessions.router)
app.include_router(memories.router)
app.include_router(search_router)
app.include_router(extraction_router)
app.include_router(context_router)


@app.get("/health")
async def health_check():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
```

- [ ] **Step 4: Commit**

```bash
git add backend/app/services/context_service.py backend/app/api/context.py backend/app/main.py
git commit -m "feat: add context injection API"
```

---

## Chunk 8: 前端 React 项目

### 8.1 创建前端项目

**Files:**
- Create: `frontend/package.json`
- Create: `frontend/vite.config.ts`
- Create: `frontend/tsconfig.json`
- Create: `frontend/index.html`
- Create: `frontend/tailwind.config.js`
- Create: `frontend/src/main.tsx`
- Create: `frontend/src/App.tsx`
- Create: `frontend/src/index.css`

- [ ] **Step 1: 创建 package.json**

```json
{
  "name": "memory-system-frontend",
  "version": "1.0.0",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "tsc && vite build",
    "preview": "vite preview"
  },
  "dependencies": {
    "react": "^18.2.0",
    "react-dom": "^18.2.0",
    "react-router-dom": "^6.22.0",
    "axios": "^1.6.7",
    "zustand": "^4.5.0",
    "dayjs": "^1.11.10"
  },
  "devDependencies": {
    "@types/react": "^18.2.55",
    "@types/react-dom": "^18.2.19",
    "@vitejs/plugin-react": "^4.2.1",
    "autoprefixer": "^10.4.17",
    "postcss": "^8.4.35",
    "tailwindcss": "^3.4.1",
    "typescript": "^5.3.3",
    "vite": "^5.1.0"
  }
}
```

- [ ] **Step 2: 创建 vite.config.ts**

```typescript
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 3000,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true
      }
    }
  }
})
```

- [ ] **Step 3: 创建其他配置文件**

```typescript
// tsconfig.json
{
  "compilerOptions": {
    "target": "ES2020",
    "useDefineForClassFields": true,
    "lib": ["ES2020", "DOM", "DOM.Iterable"],
    "module": "ESNext",
    "skipLibCheck": true,
    "moduleResolution": "bundler",
    "allowImportingTsExtensions": true,
    "resolveJsonModule": true,
    "isolatedModules": true,
    "noEmit": true,
    "jsx": "react-jsx",
    "strict": true,
    "noUnusedLocals": true,
    "noUnusedParameters": true,
    "noFallthroughCasesInSwitch": true
  },
  "include": ["src"],
  "references": [{ "path": "./tsconfig.node.json" }]
}
```

```javascript
// tailwind.config.js
/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {},
  },
  plugins: [],
}
```

```javascript
// postcss.config.js
export default {
  plugins: {
    tailwindcss: {},
    autoprefixer: {},
  },
}
```

```html
<!-- index.html -->
<!DOCTYPE html>
<html lang="zh-CN">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>记忆管理系统</title>
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.tsx"></script>
  </body>
</html>
```

- [ ] **Step 4: 创建 React 入口文件**

```typescript
// src/main.tsx
import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App.tsx'
import './index.css'

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
)
```

```css
/* src/index.css */
@tailwind base;
@tailwind components;
@tailwind utilities;
```

```typescript
// src/App.tsx
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { useAuthStore } from './stores/auth'
import Login from './pages/Login'
import Register from './pages/Register'
import Dashboard from './pages/Dashboard'
import Memories from './pages/Memories'
import Sessions from './pages/Sessions'

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { token } = useAuthStore()
  if (!token) return <Navigate to="/login" />
  return <>{children}</>
}

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />
        <Route path="/" element={<ProtectedRoute><Dashboard /></ProtectedRoute>} />
        <Route path="/memories" element={<ProtectedRoute><Memories /></ProtectedRoute>} />
        <Route path="/sessions" element={<ProtectedRoute><Sessions /></ProtectedRoute>} />
      </Routes>
    </BrowserRouter>
  )
}

export default App
```

- [ ] **Step 5: Commit**

```bash
git add frontend/
git commit -m "feat: init frontend project"
```

---

### 8.2 前端认证与状态管理

**Files:**
- Create: `frontend/src/stores/auth.ts`
- Create: `frontend/src/api/auth.ts`
- Create: `frontend/src/pages/Login.tsx`
- Create: `frontend/src/pages/Register.tsx`

- [ ] **Step 1: 创建 auth store**

```typescript
// src/stores/auth.ts
import { create } from 'zustand'
import { persist } from 'zustand/middleware'

interface AuthState {
  token: string | null
  refreshToken: string | null
  user: { id: string; username: string } | null
  setAuth: (token: string, refreshToken: string, user: any) => void
  logout: () => void
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      token: null,
      refreshToken: null,
      user: null,
      setAuth: (token, refreshToken, user) => set({ token, refreshToken, user }),
      logout: () => set({ token: null, refreshToken: null, user: null }),
    }),
    { name: 'auth-storage' }
  )
)
```

- [ ] **Step 2: 创建 API 客户端**

```typescript
// src/api/client.ts
import axios from 'axios'
import { useAuthStore } from '../stores/auth'

const api = axios.create({
  baseURL: '/api',
})

api.interceptors.request.use((config) => {
  const token = useAuthStore.getState().token
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

export default api
```

```typescript
// src/api/auth.ts
import api from './client'

export const authApi = {
  register: (username: string, password: string) =>
    api.post('/auth/register', { username, password }),

  login: (username: string, password: string) =>
    api.post('/auth/login', { username, password }),

  logout: (token: string) =>
    api.post('/auth/logout', { token }),
}
```

- [ ] **Step 3: 创建登录页面**

```typescript
// src/pages/Login.tsx
import { useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { authApi } from '../api/auth'
import { useAuthStore } from '../stores/auth'

export default function Login() {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const navigate = useNavigate()
  const { setAuth } = useAuthStore()

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    try {
      const res = await authApi.login(username, password)
      setAuth(res.data.access_token, res.data.refresh_token, { username })
      navigate('/')
    } catch (err: any) {
      setError(err.response?.data?.detail || '登录失败')
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50">
      <div className="max-w-md w-full p-8 bg-white rounded-lg shadow-md">
        <h2 className="text-2xl font-bold text-center mb-6">登录</h2>
        {error && <div className="mb-4 p-3 bg-red-100 text-red-700 rounded">{error}</div>}
        <form onSubmit={handleSubmit}>
          <div className="mb-4">
            <label className="block text-gray-700 mb-2">用户名</label>
            <input
              type="text"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              className="w-full p-2 border rounded"
              required
            />
          </div>
          <div className="mb-6">
            <label className="block text-gray-700 mb-2">密码</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full p-2 border rounded"
              required
            />
          </div>
          <button type="submit" className="w-full bg-blue-600 text-white py-2 rounded hover:bg-blue-700">
            登录
          </button>
        </form>
        <p className="mt-4 text-center text-gray-600">
          还没有账号? <Link to="/register" className="text-blue-600">注册</Link>
        </p>
      </div>
    </div>
  )
}
```

- [ ] **Step 4: 创建注册页面**

```typescript
// src/pages/Register.tsx
import { useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { authApi } from '../api/auth'

export default function Register() {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const navigate = useNavigate()

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    try {
      await authApi.register(username, password)
      navigate('/login')
    } catch (err: any) {
      setError(err.response?.data?.detail || '注册失败')
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50">
      <div className="max-w-md w-full p-8 bg-white rounded-lg shadow-md">
        <h2 className="text-2xl font-bold text-center mb-6">注册</h2>
        {error && <div className="mb-4 p-3 bg-red-100 text-red-700 rounded">{error}</div>}
        <form onSubmit={handleSubmit}>
          <div className="mb-4">
            <label className="block text-gray-700 mb-2">用户名</label>
            <input
              type="text"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              className="w-full p-2 border rounded"
              required
            />
          </div>
          <div className="mb-6">
            <label className="block text-gray-700 mb-2">密码</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full p-2 border rounded"
              required
            />
          </div>
          <button type="submit" className="w-full bg-blue-600 text-white py-2 rounded hover:bg-blue-700">
            注册
          </button>
        </form>
        <p className="mt-4 text-center text-gray-600">
          已有账号? <Link to="/login" className="text-blue-600">登录</Link>
        </p>
      </div>
    </div>
  )
}
```

- [ ] **Step 5: Commit**

```bash
git add frontend/src/stores/ frontend/src/api/ frontend/src/pages/Login.tsx frontend/src/pages/Register.tsx
git commit -feat: add auth pages and store"
```

---

### 8.3 前端记忆管理页面

**Files:**
- Create: `frontend/src/api/memories.ts`
- Create: `frontend/src/pages/Memories.tsx`

- [ ] **Step 1: 创建记忆 API**

```typescript
// src/api/memories.ts
import api from './client'

export const memoriesApi = {
  getAll: (level?: number, skip = 0, limit = 20) =>
    api.get('/memories', { params: { level, skip, limit } }),

  get: (id: string) => api.get(`/memories/${id}`),

  create: (data: { content: string; summary?: string; level: number; importance: number }) =>
    api.post('/memories', data),

  update: (id: string, data: { content?: string; summary?: string; importance?: number }) =>
    api.put(`/memories/${id}`, data),

  delete: (id: string) => api.delete(`/memories/${id}`),

  updateLevel: (id: string, level: number) =>
    api.patch(`/memories/${id}/level`, { level }),

  search: (query: string, level?: number, limit = 10) =>
    api.post('/memories/search', { query, level, limit }),

  extract: (sessionId: string) =>
    api.post('/memories/extract', { session_id: sessionId }),
}
```

- [ ] **Step 2: 创建记忆列表页面**

```typescript
// src/pages/Memories.tsx
import { useState, useEffect } from 'react'
import { memoriesApi } from '../api/memories'

const LEVELS = [
  { value: null, label: '全部' },
  { value: 0, label: '瞬时记忆' },
  { value: 1, label: '短期记忆' },
  { value: 2, label: '长期记忆' },
  { value: 3, label: '核心记忆' },
]

export default function Memories() {
  const [memories, setMemories] = useState<any[]>([])
  const [level, setLevel] = useState<number | null>(null)
  const [loading, setLoading] = useState(false)
  const [searchQuery, setSearchQuery] = useState('')

  const fetchMemories = async () => {
    setLoading(true)
    try {
      const res = await memoriesApi.getAll(level ?? undefined)
      setMemories(res.data.items)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchMemories()
  }, [level])

  const handleSearch = async () => {
    if (!searchQuery) return fetchMemories()
    setLoading(true)
    try {
      const res = await memoriesApi.search(searchQuery, level ?? undefined)
      setMemories(res.data)
    } finally {
      setLoading(false)
    }
  }

  const handleDelete = async (id: string) => {
    if (!confirm('确定删除?')) return
    await memoriesApi.delete(id)
    fetchMemories()
  }

  const levelColors = ['bg-yellow-100', 'bg-blue-100', 'bg-green-100', 'bg-purple-100']
  const levelNames = ['瞬时', '短期', '长期', '核心']

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-6xl mx-auto p-6">
        <h1 className="text-3xl font-bold mb-6">记忆管理</h1>

        {/* 搜索和筛选 */}
        <div className="mb-6 flex gap-4">
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="搜索记忆..."
            className="flex-1 p-2 border rounded"
            onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
          />
          <button onClick={handleSearch} className="px-4 py-2 bg-blue-600 text-white rounded">
            搜索
          </button>
        </div>

        {/* 层级筛选 */}
        <div className="flex gap-2 mb-6">
          {LEVELS.map((l) => (
            <button
              key={l.value ?? 'all'}
              onClick={() => setLevel(l.value)}
              className={`px-4 py-2 rounded ${
                level === l.value ? 'bg-blue-600 text-white' : 'bg-gray-200'
              }`}
            >
              {l.label}
            </button>
          ))}
        </div>

        {/* 记忆列表 */}
        {loading ? (
          <div className="text-center py-8">加载中...</div>
        ) : (
          <div className="grid gap-4">
            {memories.map((memory) => (
              <div key={memory.id} className={`p-4 rounded-lg ${levelColors[memory.level]}`}>
                <div className="flex justify-between items-start mb-2">
                  <span className="font-medium">{levelNames[memory.level]}记忆</span>
                  <span className="text-sm text-gray-500">
                    重要性: {memory.importance.toFixed(2)}
                  </span>
                </div>
                {memory.summary && (
                  <h3 className="font-medium mb-2">{memory.summary}</h3>
                )}
                <p className="text-gray-700 mb-2">{memory.content}</p>
                <div className="flex justify-end gap-2">
                  <button
                    onClick={() => handleDelete(memory.id)}
                    className="px-3 py-1 text-sm text-red-600 hover:bg-red-50 rounded"
                  >
                    删除
                  </button>
                </div>
              </div>
            ))}
            {memories.length === 0 && (
              <div className="text-center py-8 text-gray-500">暂无记忆</div>
            )}
          </div>
        )}
      </div>
    </div>
  )
}
```

- [ ] **Step 3: 创建 Dashboard 页面**

```typescript
// src/pages/Dashboard.tsx
import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { sessionsApi } from '../api/sessions'
import { memoriesApi } from '../api/memories'

export default function Dashboard() {
  const [stats, setStats] = useState({ sessions: 0, memories: 0 })

  useEffect(() => {
    const fetchStats = async () => {
      const [sessionsRes, memoriesRes] = await Promise.all([
        sessionsApi.getAll(),
        memoriesApi.getAll(),
      ])
      setStats({
        sessions: sessionsRes.data.total || sessionsRes.data.length,
        memories: memoriesRes.data.total || memoriesRes.data.items.length,
      })
    }
    fetchStats()
  }, [])

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-6xl mx-auto p-6">
        <h1 className="text-3xl font-bold mb-8">记忆管理系统</h1>

        <div className="grid grid-cols-2 gap-6 mb-8">
          <div className="bg-white p-6 rounded-lg shadow">
            <h3 className="text-gray-500 mb-2">会话数量</h3>
            <p className="text-4xl font-bold">{stats.sessions}</p>
          </div>
          <div className="bg-white p-6 rounded-lg shadow">
            <h3 className="text-gray-500 mb-2">记忆数量</h3>
            <p className="text-4xl font-bold">{stats.memories}</p>
          </div>
        </div>

        <div className="grid grid-cols-2 gap-6">
          <Link
            to="/memories"
            className="block p-6 bg-blue-50 rounded-lg hover:bg-blue-100 transition"
          >
            <h2 className="text-xl font-semibold mb-2">记忆管理</h2>
            <p className="text-gray-600">查看和管理所有记忆</p>
          </Link>
          <Link
            to="/sessions"
            className="block p-6 bg-green-50 rounded-lg hover:bg-green-100 transition"
          >
            <h2 className="text-xl font-semibold mb-2">会话管理</h2>
            <p className="text-gray-600">查看和管理会话</p>
          </Link>
        </div>
      </div>
    </div>
  )
}
```

- [ ] **Step 4: 创建会话 API 和页面**

```typescript
// src/api/sessions.ts
import api from './client'

export const sessionsApi = {
  getAll: () => api.get('/sessions'),

  get: (id: string) => api.get(`/sessions/${id}`),

  create: (title?: string) => api.post('/sessions', { title }),

  end: (id: string) => api.delete(`/sessions/${id}`),

  addMessage: (sessionId: string, role: string, content: string) =>
    api.post(`/sessions/${sessionId}/messages`, { role, content }),
}
```

```typescript
// src/pages/Sessions.tsx
import { useState, useEffect } from 'react'
import { sessionsApi } from '../api/sessions'

export default function Sessions() {
  const [sessions, setSessions] = useState<any[]>([])
  const [loading, setLoading] = useState(false)

  const fetchSessions = async () => {
    setLoading(true)
    try {
      const res = await sessionsApi.getAll()
      setSessions(res.data)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchSessions()
  }, [])

  const handleCreate = async () => {
    await sessionsApi.create()
    fetchSessions()
  }

  const handleEnd = async (id: string) => {
    await sessionsApi.end(id)
    fetchSessions()
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-6xl mx-auto p-6">
        <div className="flex justify-between items-center mb-6">
          <h1 className="text-3xl font-bold">会话管理</h1>
          <button
            onClick={handleCreate}
            className="px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700"
          >
            新建会话
          </button>
        </div>

        {loading ? (
          <div className="text-center py-8">加载中...</div>
        ) : (
          <div className="grid gap-4">
            {sessions.map((session) => (
              <div key={session.id} className="bg-white p-4 rounded-lg shadow">
                <div className="flex justify-between items-center">
                  <div>
                    <h3 className="font-medium">{session.title}</h3>
                    <p className="text-sm text-gray-500">
                      开始时间: {new Date(session.started_at).toLocaleString()}
                    </p>
                  </div>
                  {!session.ended_at && (
                    <button
                      onClick={() => handleEnd(session.id)}
                      className="px-3 py-1 text-sm text-red-600 border border-red-600 rounded hover:bg-red-50"
                    >
                      结束会话
                    </button>
                  )}
                </div>
              </div>
            ))}
            {sessions.length === 0 && (
              <div className="text-center py-8 text-gray-500">暂无会话</div>
            )}
          </div>
        )}
      </div>
    </div>
  )
}
```

- [ ] **Step 5: 更新 App.tsx 添加导航**

```typescript
// src/App.tsx (更新)
import { BrowserRouter, Routes, Route, Navigate, Link } from 'react-router-dom'
import { useAuthStore } from './stores/auth'
import Login from './pages/Login'
import Register from './pages/Register'
import Dashboard from './pages/Dashboard'
import Memories from './pages/Memories'
import Sessions from './pages/Sessions'

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { token } = useAuthStore()
  if (!token) return <Navigate to="/login" />
  return <>{children}</>
}

function Layout({ children }: { children: React.ReactNode }) {
  const { logout, user } = useAuthStore()
  return (
    <div>
      <nav className="bg-white shadow mb-4">
        <div className="max-w-6xl mx-auto px-4 py-3 flex justify-between items-center">
          <Link to="/" className="font-bold text-xl">记忆系统</Link>
          <div className="flex gap-4 items-center">
            <Link to="/" className="text-gray-600 hover:text-gray-900">仪表盘</Link>
            <Link to="/memories" className="text-gray-600 hover:text-gray-900">记忆</Link>
            <Link to="/sessions" className="text-gray-600 hover:text-gray-900">会话</Link>
            <span className="text-gray-500">{user?.username}</span>
            <button onClick={logout} className="text-red-600 hover:text-red-700">退出</button>
          </div>
        </div>
      </nav>
      {children}
    </div>
  )
}

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />
        <Route path="/" element={<ProtectedRoute><Layout><Dashboard /></Layout></ProtectedRoute>} />
        <Route path="/memories" element={<ProtectedRoute><Layout><Memories /></Layout></ProtectedRoute>} />
        <Route path="/sessions" element={<ProtectedRoute><Layout><Sessions /></Layout></ProtectedRoute>} />
      </Routes>
    </BrowserRouter>
  )
}

export default App
```

- [ ] **Step 6: Commit**

```bash
git add frontend/src/pages/Dashboard.tsx frontend/src/pages/Memories.tsx frontend/src/pages/Sessions.tsx
git commit -feat: add dashboard and management pages"
```

---

## Chunk 9: 定时任务与维护

### 9.1 定时任务服务

**Files:**
- Create: `backend/app/services/maintenance_service.py`

- [ ] **Step 1: 创建定时任务服务**

```python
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
        vector_service.update_memory(
            memory_id=memory.id,
            content=memory.content,
            summary=memory.summary or "",
            level=memory.level
        )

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
        vector_service.delete_memory(memory.id)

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
```

- [ ] **Step 2: 更新 main.py 启动定时任务**

```python
# backend/app/main.py (更新)
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.api import auth, sessions, memories
from app.api.search import router as search_router
from app.api.extraction import router as extraction_router
from app.api.context import router as context_router
from app.core.database import SessionLocal
from app.core.init_db import init_db
from app.services.maintenance_service import setup_scheduler

app = FastAPI(title=settings.APP_NAME, debug=settings.DEBUG)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

init_db()


@app.on_event("startup")
async def startup():
    # 启动定时任务
    db = SessionLocal()
    try:
        setup_scheduler(db)
    finally:
        db.close()


app.include_router(auth.router)
app.include_router(sessions.router)
app.include_router(memories.router)
app.include_router(search_router)
app.include_router(extraction_router)
app.include_router(context_router)


@app.get("/health")
async def health_check():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
```

- [ ] **Step 3: Commit**

```bash
git add backend/app/services/maintenance_service.py backend/app/main.py
git commit -feat: add scheduled maintenance tasks"
```

---

## 验收标准

- [ ] 后端服务启动成功
- [ ] 用户可以注册和登录
- [ ] 可以创建和管理会话
- [ ] 可以创建、查看、删除记忆
- [ ] 可以搜索记忆
- [ ] 可以提取记忆
- [ ] 可以获取注入上下文
- [ ] 前端页面可访问
- [ ] 定时任务正常运行

---

## 下一步

计划完成并保存到 `docs/superpowers/plans/2026-03-15-four-layer-memory-plan.md`。准备好执行了吗?