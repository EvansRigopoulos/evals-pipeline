

from typing import Protocol
import ollama

class Embedder(Protocol):
    def embed(self, text: str) -> list[float]:
        ...


class OllamaEmbedder:
    def __init__(self, model_name: str = "nomic-embed-text", timeout: float = 30):
        self.model_name = model_name
        self.client = ollama.Client(timeout=timeout)

    def embed(self, text: str):
        return self.client.embed(model=self.model_name, input=text).embeddings[0]