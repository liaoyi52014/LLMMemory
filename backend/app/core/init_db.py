# backend/app/core/init_db.py
from app.core.database import engine, Base
from app.models.models import User, Session, Memory, Message, MemoryTag, InvertedIndex, TokenBlacklist


def init_db():
    Base.metadata.create_all(bind=engine)


if __name__ == "__main__":
    init_db()
    print("Database initialized!")
