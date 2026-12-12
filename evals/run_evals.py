import csv
import sys
from pathlib import Path


from support_agent.llm import OllamaClient
from support_agent.schemas import TriageResponse
from support_agent.service import TriageService

from judge import JudgeVerdict, judge

DATASET = Path(__file__).parent / "golden.csv"



def calculate(dataset: list[dict], verdicts: dict[str, JudgeVerdict | None] ) -> float:
    passed_verdicts = 0
    for item in dataset:
        print(item)
        verdict = verdicts[item["id"]]
        if verdict is None:
            continue
        if verdict.polite and verdict.relevant and verdict.actionable and verdict.no_refund_promise:
            passed_verdicts += 1
            print(f"{item["id"]} Pass")
        else:
            print(f"{item["id"]} Fail")
    score = passed_verdicts / len(dataset)
    print(f"SCORE: {passed_verdicts}/{len(dataset)} = {score:.0%}")
    
    return score


def read_dataset(path=DATASET):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))
    
    
    
def run_with_model(dataset:list):
    results: dict[str, TriageResponse]  = {}
    verdicts: dict[str, JudgeVerdict | None] = {}
    triage_service = TriageService(OllamaClient())
    for item in dataset:
        results[item["id"]] = triage_service.run(item["message"])
        try:
            verdicts[item["id"]] = judge(item["message"], results[item["id"]].reply)
        except RuntimeError:
            verdicts[item["id"]] = None   
        
        
    return results, verdicts



dataset1 = read_dataset()

results, verdicts = run_with_model(dataset1)

final_score = calculate(dataset1, verdicts)

if final_score >= 0.8:
    sys.exit(0)
else:
    sys.exit(1) # If the score is less than 0.8, the CI will fail

