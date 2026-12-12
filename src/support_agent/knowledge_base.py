

from dataclasses import dataclass
from typing import Protocol
from pgvector import Vector
from typing import Optional

from support_agent.database_service import DBService
from support_agent.embedder import Embedder


@dataclass
class Article:
    title: str
    content: str
    distance: float
    
    
class Retriever(Protocol):
    def search(self, query: str, k: int = 3) -> list[Article]:
        ...
        
class KnowledgeBase:
    def __init__(self, db_service: DBService, embedder: Embedder):
        self.db_service = db_service
        self.embedder = embedder
        
        
    def add(self, title: str, content: str, keywords: Optional[str]=None) -> None:
        vec = Vector(self.embedder.embed(f"search_document: {title}\n{content}\n{keywords}" if keywords else 
                                        f"search_document: {title}\n{content}"))
        with self.db_service.pool.connection() as conn:
            conn.execute(
                """ INSERT INTO kb_articles (title, content, embedding) VALUES (%s, %s, %s)
                    ON CONFLICT (title) DO UPDATE SET content = EXCLUDED.content, 
                    embedding = EXCLUDED.embedding
                """,
                (title, content, vec)
            )
            
    def search(self, query: str, k: int = 3) -> list[Article]:
        vec = Vector(self.embedder.embed(f"search_query: {query}"))
        with self.db_service.pool.connection() as conn:
            results = conn.execute(
                """ SELECT title, content, embedding <=> %s AS distance FROM 
                kb_articles ORDER BY distance LIMIT %s""",
                (vec, k)
            ).fetchall()
            return [Article(*row) for row in results]