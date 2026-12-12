from fastapi import Request


from support_agent.config import settings
from support_agent.database_service import DBService
from support_agent.llm import OllamaClient
from support_agent.service import TriageService

def get_db(request: Request) -> DBService:
    return request.app.state.db


def get_service() -> TriageService:
    return TriageService(OllamaClient(settings.llm_model))