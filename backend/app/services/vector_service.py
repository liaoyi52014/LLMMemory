# backend/app/services/vector_service.py
import chromadb
from chromadb.config import Settings as ChromaSettings
from app.config import settings
from typing import List, Dict, Any, Optional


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
