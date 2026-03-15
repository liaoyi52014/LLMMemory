# backend/app/main.py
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


@app.on_event("startup")
async def startup():
    # 启动定时任务
    db = SessionLocal()
    try:
        setup_scheduler(db)
    finally:
        db.close()


# 注册路由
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
