
import json
import time

from pydantic import ValidationError
from support_agent.llm import LLMClient
from support_agent.schemas import Intent, TriageResponse
from support_agent.system_prompt import SYSTEM_PROMPT


class TriageService:
    def __init__(self, llm: LLMClient, max_attempts: int = 3, delay: float = 0.5, sleep= time.sleep):
        self.llm = llm
        self.max_attempts = max_attempts
        self.delay = delay
        self.sleep = sleep
    
    def run(self, message: str) -> TriageResponse:
        for retry in range(self.max_attempts):
            try:
                raw = self.llm.complete(
                    system = SYSTEM_PROMPT,
                    user = message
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
        
        
    