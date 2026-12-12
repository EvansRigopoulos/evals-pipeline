from support_agent.schemas import Intent
from support_agent.service import TriageService
from conftest import BAD, GOOD, MISSING_REPLY, FlakyLLM


    


def test_succeeds_after_retries():
    llm = FlakyLLM([BAD, BAD, GOOD])
    service = TriageService(llm, sleep=lambda s: None)
    result = service.run("where is my order")
    assert result.intent == Intent.DELIVERY and llm.calls == 3
    
    
def test_fallback_to_other_after_retries():
    llm = FlakyLLM([BAD, BAD, BAD])
    service = TriageService(llm, sleep=lambda s: None)
    result = service.run("where is my order")
    assert result.intent == Intent.OTHER and llm.calls == 3
    
    
def test_succeeds_after_one_try():
    llm = FlakyLLM([GOOD])
    service = TriageService(llm, sleep=lambda s: None)
    result = service.run("where is my order")
    assert result.intent == Intent.DELIVERY and llm.calls == 1
    
    
def test_fallback_when_json_response_is_missing_fields():
    llm = FlakyLLM([MISSING_REPLY,MISSING_REPLY,MISSING_REPLY])
    service = TriageService(llm, sleep=lambda s: None)
    result = service.run("where is my order")
    assert result.intent == Intent.OTHER and llm.calls == 3