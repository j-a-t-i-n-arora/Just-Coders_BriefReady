
from pydantic import BaseModel, Field, model_validator
from typing import Literal


class RequirementItem(BaseModel):
    requirement: str = Field(
        description="The requirement identified or expected."
    )

    status: Literal["Confirmed", "Unclear", "Missing"]

    source_quote: str | None = Field(
        default=None,
        description="Exact words from the client's original request, if available."
    )

    reason: str = Field(
        description="Why this requirement received this classification."
    )

    priority: Literal["High", "Medium", "Low"]

    confidence: float = Field(
        ge=0,
        le=1,
        description="AI confidence score between 0 and 1."
    )

    clarification_question: str | None = None


class RequirementCoverage(BaseModel):
    total_requirements: int = Field(ge=0)
    confirmed_count: int = Field(ge=0)
    unclear_count: int = Field(ge=0)
    missing_count: int = Field(ge=0)
    coverage_percentage: float = Field(ge=0, le=100)


class ContradictionItem(BaseModel):
    type: Literal["contradiction"] = "contradiction"

    requirement_a: str
    requirement_b: str

    source_quote_a: str | None = None
    source_quote_b: str | None = None

    explanation: str
    clarification_question: str

    priority: Literal["High", "Medium", "Low"]

    confidence: float = Field(ge=0, le=1)


class PotentialConflictItem(BaseModel):
    type: Literal["trade_off"] = "trade_off"

    requirement_a: str
    requirement_b: str

    source_quote_a: str | None = None
    source_quote_b: str | None = None

    explanation: str
    clarification_question: str

    priority: Literal["High", "Medium", "Low"]

    confidence: float = Field(ge=0, le=1)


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

    contradictions: list[ContradictionItem] = Field(
        default_factory=list
    )

    potential_conflicts: list[PotentialConflictItem] = Field(
        default_factory=list
    )

    coverage: RequirementCoverage = Field(
        default_factory=lambda: RequirementCoverage(
            total_requirements=0,
            confirmed_count=0,
            unclear_count=0,
            missing_count=0,
            coverage_percentage=0
        )
    )

    @model_validator(mode="after")
    def calculate_requirement_coverage(self):

        confirmed_count = len(self.confirmed)
        unclear_count = len(self.unclear)
        missing_count = len(self.missing)

        total_requirements = (
            confirmed_count
            + unclear_count
            + missing_count
        )

        if total_requirements == 0:
            coverage_percentage = 0.0
        else:
            coverage_percentage = round(
                (confirmed_count / total_requirements) * 100,
                2
            )

        self.coverage = RequirementCoverage(
            total_requirements=total_requirements,
            confirmed_count=confirmed_count,
            unclear_count=unclear_count,
            missing_count=missing_count,
            coverage_percentage=coverage_percentage
        )

        return self


# ==================================================
# FREELANCER REQUIREMENT REVIEW SCHEMA
# ==================================================

class RequirementReviewCreate(BaseModel):

    requirement_category: Literal[
        "confirmed",
        "unclear",
        "missing"
    ]

    requirement_text: str = Field(
        min_length=1,
        max_length=1000
    )

    reviewed_status: Literal[
        "Confirmed",
        "Unclear",
        "Missing"
    ]

    reviewed_priority: Literal[
        "High",
        "Medium",
        "Low"
    ]

    reviewer_note: str | None = Field(
        default=None,
        max_length=2000
    )

    is_reviewed: bool = True


    @model_validator(mode="after")
    def validate_review(self):

        if not self.requirement_text.strip():
            raise ValueError(
                "Requirement text cannot be empty."
            )

        if (
            self.reviewer_note is not None
            and not self.reviewer_note.strip()
        ):
            self.reviewer_note = None

        return self
