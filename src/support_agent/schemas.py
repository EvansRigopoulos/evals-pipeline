

from enum import Enum
from pydantic import BaseModel, Field, field_validator

class Intent(str,Enum):
    REFUND = "refund"
    DELIVERY = "delivery"
    PRODUCT_QUESTION = "product_question"
    COMPLAINT = "complaint"
    OTHER = "other"
    
    
class TriageRequest(BaseModel):
    message: str = Field(min_length=1,max_length=2000) 
    
class TriageResponse(BaseModel):
    intent: Intent
    product: str | None
    reply: str = Field(max_length=500)
    
    @field_validator("product", mode="before")
    @classmethod
    def null_string_to_none(cls, v):
        return None if v in ("null", "None", "") else v