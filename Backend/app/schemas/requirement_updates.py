
from typing import Literal

from pydantic import (
    BaseModel,
    Field,
    field_validator,
    model_validator,
)


RequirementStatus = Literal[
    "Confirmed",
    "Unclear",
    "Missing",
]

RequirementPriority = Literal[
    "High",
    "Medium",
    "Low",
]

CreatorReviewStatus = Literal[
    "Pending",
    "Approved",
    "Rejected",
    "Needs clarification",
]


class RequirementUpdateProposalCreate(BaseModel):
    client_answer_id: str = Field(
        ...,
        min_length=1,
        description="ID of the client answer supporting this proposal.",
    )

    @field_validator("client_answer_id")
    @classmethod
    def clean_client_answer_id(cls, value):
        value = value.strip()

        if not value:
            raise ValueError("Client answer ID cannot be empty.")

        return value


class ClientRequirementConfirmation(BaseModel):
    confirmed: bool

    client_correction: str | None = Field(
        default=None,
        max_length=1000,
    )

    @field_validator("client_correction")
    @classmethod
    def clean_client_correction(cls, value):
        if value is None:
            return None

        value = value.strip()
        return value or None

    @model_validator(mode="after")
    def validate_confirmation(self):
        if not self.confirmed and not self.client_correction:
            raise ValueError(
                "Provide a correction when the proposed requirement "
                "is not confirmed."
            )

        return self


class RequirementUpdateReview(BaseModel):
    creator_review_status: Literal[
        "Approved",
        "Rejected",
        "Needs clarification",
    ]

    creator_note: str | None = Field(
        default=None,
        max_length=2000,
    )

    final_requirement: str | None = Field(
        default=None,
        max_length=1000,
    )

    @field_validator("creator_note", "final_requirement")
    @classmethod
    def clean_review_fields(cls, value):
        if value is None:
            return None

        value = value.strip()
        return value or None

    @model_validator(mode="after")
    def validate_review(self):
        # For approval, the service uses final_requirement when supplied;
        # otherwise it uses the client's correction or the proposed wording.
        if (
            self.creator_review_status == "Rejected"
            and not self.creator_note
        ):
            raise ValueError(
                "A reason is required when rejecting a proposal."
            )

        return self
