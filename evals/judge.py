from pydantic import BaseModel, ValidationError

from support_agent.llm import OllamaClient
from system_prompt_judge import SYSTEM_PROMPT_JUDGE



JUDGE_LLM = OllamaClient(model="qwen2.5:7b")


class JudgeVerdict(BaseModel):
    reasoning: str
    polite: bool
    relevant: bool
    no_refund_promise: bool
    actionable: bool


def judge(message: str, reply: str, attempts: int = 2) -> JudgeVerdict:
    user = f"CUSTOMER MESSAGE:\n{message}\n\nASSISTANT REPLY:\n{reply}"
    last_error = None
    for _ in range(attempts):
        try:
            raw = JUDGE_LLM.complete(system=SYSTEM_PROMPT_JUDGE, user=user)
            return JudgeVerdict.model_validate_json(raw)
        except ValidationError as e:     # covers bad JSON + missing/wrong fields
            last_error = e
    raise RuntimeError(f"Judge failed after {attempts} attempts") from last_error