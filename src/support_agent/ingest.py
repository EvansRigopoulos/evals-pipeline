



import json

from support_agent.config import settings
from support_agent.database_service import DBService
from support_agent.embedder import OllamaEmbedder
from support_agent.knowledge_base import KnowledgeBase


def main():
    try:
        with open("data/articles.json") as f: 
            articles = json.load(f)
        with DBService(settings.dsn) as db:
            kb = KnowledgeBase(db, OllamaEmbedder())
            for article in articles:
                kb.add(article["title"], article["content"], article["keywords"])
    except Exception as e:
        raise e


if __name__ == "__main__":
    main()