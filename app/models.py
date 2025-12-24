from pydantic import BaseModel, Field
from typing import Optional, Literal


class ReferenceIndicator(BaseModel):
    reference_id: int
    label: str
    metric: str
    type: Literal["integer", "decimal", "percentage", "text", "yes_no"]
    unit: Optional[str] = None
    definition: str


class ExternalIndicator(BaseModel):
    label: str = Field(..., description="Indicator description")
    type: Literal["integer", "decimal", "percentage", "text", "yes_no"] = Field(
        ..., description="Expected data type"
    )
    unit: Optional[str] = Field(None, description="Optional unit")
    context: Optional[str] = Field(None, description="Optional free-text explanation")


class MatchRequest(BaseModel):
    label: str
    type: Literal["integer", "decimal", "percentage", "text", "yes_no"]
    unit: Optional[str] = None


class MatchResponse(BaseModel):
    matched: bool
    reference_id: int
    confidence: Optional[float] = None
    reasoning: str
