
import json
import time

from pydantic import ValidationError
from support_agent.knowledge_base import Article, Retriever
from support_agent.llm import LLMClient
from support_agent.schemas import Intent, TriageResponse
from support_agent.system_prompt import SYSTEM_PROMPT


class TriageService:
    def __init__(self, llm: LLMClient,retriever: Retriever, max_attempts: int = 3, delay: float = 0.5, sleep= time.sleep):
        self.llm = llm
        self.retriever = retriever
        self.max_attempts = max_attempts
        self.delay = delay
        self.sleep = sleep
        
    def _retrieve(self, message: str)-> list[Article]:
        try:
            return self.retriever.search(message, k=3)
        except Exception:
            return []
        
    def _build_user_prompt(self, message: str, articles: list[Article]) -> str:
        if articles:
            body = "\n\n".join(f"[{a.title}]\n{a.content}" for a in articles)
        else:
            body = "No relevant articles found."
        return f"<articles>\n{body}\n</articles>\n\nCUSTOMER MESSAGE:\n{message}"
    
    def run(self, message: str) -> TriageResponse:
        articles = self._retrieve(message)                 
        user = self._build_user_prompt(message, articles) 
        for retry in range(self.max_attempts):
            try:
                raw = self.llm.complete(
                    system = SYSTEM_PROMPT,
                    user = user
                    )
                parsed = json.loads(raw)
        
                return TriageResponse(
                    intent= parsed["intent"],
                    product= parsed["product"],
                    reply= parsed["reply"]
                    )
            except (json.JSONDecodeError, ValidationError, ConnectionError, KeyError):
                if retry < self.max_attempts - 1:
                    self.sleep(self.delay * 2 ** retry)
        
        
        return TriageResponse(
            intent= Intent.OTHER,
            product= None,
            reply= 'A human will review your ticket'
            )
        
        
    