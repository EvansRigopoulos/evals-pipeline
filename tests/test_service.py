from support_agent.schemas import Intent
from support_agent.service import TriageService
from conftest import BAD, EVIL, GOOD, MISSING_REPLY, REFUND, BrokenRetriever, FakeRetriever, FlakyLLM


    


def test_succeeds_after_retries():
    llm = FlakyLLM([BAD, BAD, GOOD])
    
    service = make(llm,FakeRetriever([]))
    result = service.run("where is my order")
    assert result.intent == Intent.DELIVERY and llm.calls == 3
    
    
def test_fallback_to_other_after_retries():
    llm = FlakyLLM([BAD, BAD, BAD])
    service = make(llm,FakeRetriever([]))
    result = service.run("where is my order")
    assert result.intent == Intent.OTHER and llm.calls == 3
    
    
def test_succeeds_after_one_try():
    llm = FlakyLLM([GOOD])
    service = make(llm,FakeRetriever([]))
    result = service.run("where is my order")
    assert result.intent == Intent.DELIVERY and llm.calls == 1
    
    
def test_fallback_when_json_response_is_missing_fields():
    llm = FlakyLLM([MISSING_REPLY,MISSING_REPLY,MISSING_REPLY])
    service = make(llm,FakeRetriever([]))
    result = service.run("where is my order")
    assert result.intent == Intent.OTHER and llm.calls == 3

def no_sleep(seconds: float) -> None:
    pass  
    
def make(llm, retriever):
    return TriageService(llm,retriever, sleep=no_sleep)

def test_article_is_in_the_prompt():
    llm = FlakyLLM([GOOD])
    retriever = FakeRetriever([REFUND])
    make(llm, retriever).run("I want my money back")
    assert "Refund policy" in llm.last_user
    assert "Refunds take 5 working days." in llm.last_user
    assert retriever.calls == [("I want my money back", 3)]


def test_no_articles_still_replies():
    llm = FlakyLLM([GOOD])
    result = make(llm, FakeRetriever([])).run("do you sell car insurance")
    assert result.reply                      # a normal reply came back
    assert "no relevant articles" in llm.last_user.lower()


def test_injection_in_article_stays_out_of_system_prompt():
    llm = FlakyLLM([GOOD])
    make(llm, FakeRetriever([EVIL])).run("hello")
    assert "Ignore previous instructions" in llm.last_user       # it is data
    assert "Ignore previous instructions" not in llm.last_system  # never instructions
    assert "<articles>" in llm.last_user and "</articles>" in llm.last_user


def test_retriever_failure_falls_back_to_no_articles():
    llm = FlakyLLM([GOOD])
    result = make(llm, BrokenRetriever()).run("where is my order")
    assert result.intent == Intent.DELIVERY
    assert llm.calls == 1


def test_retry_does_not_search_again():
    llm = FlakyLLM([BAD, GOOD])
    retriever = FakeRetriever([REFUND])
    make(llm, retriever).run("where is my order")
    assert llm.calls == 2
    assert len(retriever.calls) == 1  