from fastapi import Depends, Request

from support_agent.config import settings
from support_agent.database_service import DBService
from support_agent.embedder import OllamaEmbedder
from support_agent.knowledge_base import KnowledgeBase
from support_agent.llm import OllamaClient
from support_agent.schemas import TriageResponse
from support_agent.service import TriageService


def get_db(request: Request) -> DBService:
    return request.app.state.db


def get_service(db: DBService = Depends(get_db)) -> TriageService:
    kb = KnowledgeBase(db, OllamaEmbedder())
    return TriageService(
        OllamaClient(settings.llm_model, schema=TriageResponse.model_json_schema()), kb
    )
