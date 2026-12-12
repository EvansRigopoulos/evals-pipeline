import os
os.environ.setdefault("DSN", "postgresql://test:test@localhost:5434/test")
GOOD = '{"intent": "delivery", "product": null, "reply": "Sorry for the delay."}'
BAD = '{"intent": "order", "product": null, "reply": "x"}'
MISSING_REPLY = '{"intent": "delivery", "product": null}'

class FlakyLLM:
    def __init__(self, answers: list[str]):
        self.answers = answers
        
        self.calls = 0
        
    def complete(self, system, user):
        answer = self.answers[self.calls]
        self.calls += 1
        return answer