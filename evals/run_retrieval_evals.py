import csv
import sys

from pathlib import Path

from support_agent.config import settings
from support_agent.database_service import DBService
from support_agent.knowledge_base import KnowledgeBase
from support_agent.embedder import OllamaEmbedder


def main():
    results = read_dataset()
    with DBService(settings.dsn) as db:
        kb = KnowledgeBase(db, OllamaEmbedder())
        ranks = []
        misses = []
        for result in results:
            if not result["expected_title"]:
                continue
            articles = kb.search(result["query"], k=5)
            titles = []
            for article in articles:
                titles.append(article.title)
    
            rank = hit_rank(titles, result["expected_title"])
            ranks.append(rank)
            if rank is None or rank > 3:
                misses.append((result["id"], result["query"], result["expected_title"], titles[:3]))
        for k in (1, 3, 5):
            print(f"recall@{k}: {recall_at_k(ranks, k):.0%}")
        print(f"MRR: {mrr(ranks):.3f}")
        score = recall_at_k(ranks, 3)
        print("PASS" if score >= 0.80 else "FAIL")
    return 0 if score >= 0.80 else 1
    
    
    
    
def read_dataset():
    file = Path(__file__).parent / "retrieval_golden.csv"
    with open(file, newline = "",encoding="utf-8") as f:
        
        return list(csv.DictReader(f))
        
def hit_rank(returned_titles: list[str], expected_title: str)-> int | None:

    for i,title in enumerate(returned_titles,start=1):
        if title == expected_title:
            return i
    return None
         


def recall_at_k(ranks: list[int | None], k: int)-> float:
    if not ranks:
        raise ValueError("Empty list cannot rank scores")
    count = 0
    for rank in ranks:
        if rank is not None and rank <= k:
            count += 1
    return count / len(ranks)


def mrr(ranks: list[int | None])-> float:
    if not ranks:
        raise ValueError("Empty list cannot rank scores")
    total = 0
    for rank in ranks:
        if rank is not None:
            total += 1 / rank
            
    return total / len(ranks)


if __name__ == "__main__":
    main()
