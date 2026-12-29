
from pydantic import BaseModel, Field
from typing import Literal


class RequirementItem(BaseModel):
    requirement: str = Field(
        description="The requirement identified or expected"
    )

    status: Literal["Confirmed", "Unclear", "Missing"]

    source_quote: str | None = Field(
        default=None,
        description="Exact words from the client's request, if available"
    )

    reason: str = Field(
        description="Why this requirement received this classification"
    )

    priority: Literal["High", "Medium", "Low"]

    confidence: float = Field(
        ge=0,
        le=1,
        description="AI confidence score between 0 and 1"
    )

    clarification_question: str | None = None


class RequirementAnalysis(BaseModel):
    project_summary: str

    confirmed: list[RequirementItem] = Field(
        default_factory=list
    )

    unclear: list[RequirementItem] = Field(
        default_factory=list
    )

    missing: list[RequirementItem] = Field(
        default_factory=list
    )
