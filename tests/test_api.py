import pytest
from fastapi.testclient import TestClient
from support_agent.main import app
from support_agent.dependencies import get_service
from support_agent.service import TriageService
from conftest import GOOD, FakeRetriever, FlakyLLM

client  = TestClient(app)

app.dependency_overrides[get_service] = lambda: TriageService(FlakyLLM([GOOD]),FakeRetriever([]), sleep=lambda s: None)
def test_post_endpoint():
    response = client.post("/triage", json={
        "message": "order"
    })
    assert response.status_code == 200
    body = set(response.json())
    assert body == {"intent", "product", "reply"}
    
def test_post_endpoint_422():
    response = client.post("/triage", json={
        "message": ""
        })
    assert response.status_code == 422
    
    
def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}