from fastapi import APIRouter, Depends
from support_agent.dependencies import get_service
from support_agent.llm import OllamaClient
from support_agent.schemas import TriageRequest, TriageResponse
from support_agent.service import TriageService

router = APIRouter(tags=["triage"])

@router.post("/triage")
def triage(req: TriageRequest, service: TriageService = Depends(get_service)) -> TriageResponse:

    response  = service.run(
        req.message
    )
    return TriageResponse(
        intent=response.intent,
        product=response.product if response.product is not None else None,
        reply=response.reply
    )