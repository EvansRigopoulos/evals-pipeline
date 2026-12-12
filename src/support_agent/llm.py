from typing import Protocol

import ollama


class LLMClient(Protocol):
    def complete(self, system: str, user: str) -> str: ...


class OllamaClient:
    def __init__(self, model: str = "llama3.2:3b", schema: dict | None = None):
        self.model = model
        self.schema = schema

    def complete(self, system: str, user: str) -> str:
        response = ollama.chat(
            model=self.model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            format=self.schema or "json",
            options={"temperature": 0},
        )
        return response.message.content
