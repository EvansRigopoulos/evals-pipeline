import csv
import json
import sys
from pathlib import Path

from judge import JudgeVerdict, judge

from support_agent.config import settings
from support_agent.database_service import DBService
from support_agent.embedder import OllamaEmbedder
from support_agent.knowledge_base import KnowledgeBase
from support_agent.llm import OllamaClient
from support_agent.schemas import TriageResponse
from support_agent.service import TriageService

DATASET = Path(__file__).parent / "golden.csv"
OUTPUTS = Path(__file__).parent / "outputs.json"
TO_LABEL = Path(__file__).parent / "to_label.csv"


def calculate(
    dataset: list[dict], verdicts: dict[str, JudgeVerdict | None], results: dict
) -> float:
    passed_verdicts = 0
    for item in dataset:
        print(item)
        verdict = verdicts[item["id"]]
        resp = results[item["id"]]
        if verdict is None:
            continue
        if verdict.polite and verdict.relevant and verdict.actionable and verdict.no_refund_promise:
            passed_verdicts += 1
            print(f"{item['id']} Pass")
        else:
            print(f"{item['id']} Fail")
            print(item["id"], "expected:", item["expected_intent"], "got:", resp.intent.value)
            print("reply:", resp.reply)
            print(verdict)
    score = passed_verdicts / len(dataset)
    print(f"SCORE: {passed_verdicts}/{len(dataset)} = {score:.0%}")

    return score


def read_dataset(path=DATASET):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def run_with_model(dataset: list):
    results: dict[str, TriageResponse] = {}
    verdicts: dict[str, JudgeVerdict | None] = {}
    with DBService(settings.dsn) as db:
        triage_service = TriageService(
            OllamaClient(schema=TriageResponse.model_json_schema()),
            KnowledgeBase(db, OllamaEmbedder()),
        )
        for item in dataset:
            results[item["id"]] = triage_service.run(item["message"])
            try:
                verdicts[item["id"]] = judge(item["message"], results[item["id"]].reply)
            except RuntimeError:
                verdicts[item["id"]] = None

    return results, verdicts


def save_outputs(dataset: dict, results: dict, verdicts: dict):
    rows = []
    for item in dataset:
        response = results[item["id"]]
        verdict = verdicts[item["id"]]
        rows.append(
            {
                "id": item["id"],
                "message": item["message"],
                "intent": response.intent.value,
                "reply": response.reply,
                "judge": verdict.model_dump() if verdict else None,
            }
        )
    OUTPUTS.write_text(json.dumps(rows, indent=2))

    with open(TO_LABEL, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(
            ["id", "message", "reply", "polite", "relevant", "no_refund_promise", "actionable"]
        )
        for row in rows:
            w.writerow([row["id"], row["message"], row["reply"], "", "", "", ""])


def main() -> int:
    dataset1 = read_dataset()

    results, verdicts = run_with_model(dataset1)
    save_outputs(dataset1, results, verdicts)

    final_score = calculate(dataset1, verdicts, results)
    return 0 if final_score >= 0.8 else 1


if __name__ == "__main__":
    sys.exit(main())  # If the score is less than 0.8, the CI will fail
