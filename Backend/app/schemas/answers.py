
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator, model_validator


class VisualFeedback(BaseModel):
    sample_id: str = Field(
        ...,
        min_length=1,
        description="ID of the visual sample being reviewed."
    )

    feedback: Literal["like", "dislike", "partial"] = Field(
        ...,
        description="Client feedback: like, dislike, or partial."
    )

    liked_elements: list[str] = Field(
        default_factory=list,
        description="Specific elements the client likes."
    )

    disliked_elements: list[str] = Field(
        default_factory=list,
        description="Specific elements the client dislikes."
    )

    explanation: str | None = Field(
        default=None,
        description="Client's explanation of the visual feedback."
    )

    @field_validator("sample_id")
    @classmethod
    def validate_sample_id(cls, value: str):
        value = value.strip()

        if not value:
            raise ValueError("Sample ID cannot be empty.")

        return value

    @field_validator("liked_elements", "disliked_elements")
    @classmethod
    def validate_elements(cls, values: list[str]):
        cleaned_values = [item.strip() for item in values]

        if any(not item for item in cleaned_values):
            raise ValueError("Visual elements cannot be empty.")

        return cleaned_values

    @field_validator("explanation")
    @classmethod
    def validate_explanation(cls, value: str | None):
        if value is not None:
            value = value.strip()
            return value or None

        return value

    @model_validator(mode="after")
    def validate_feedback(self):
        if self.feedback == "partial" and not (
            self.liked_elements or self.explanation
        ):
            raise ValueError(
                "Partial feedback requires liked elements "
                "or an explanation."
            )

        return self


class ClientAnswerCreate(BaseModel):
    answer: Any = Field(
        ...,
        description=(
            "Client's answer. Can be text, a selected option, "
            "or a list of selected options."
        )
    )

    visual_feedback: list[VisualFeedback] = Field(
        default_factory=list,
        description="Feedback for individual visual samples."
    )

    rejected_all: bool = Field(
        default=False,
        description="Whether the client rejected all visual options."
    )

    combination_instructions: str | None = Field(
        default=None,
        description="Instructions for combining selected visual elements."
    )

    confirmed: bool = Field(
        default=False,
        description=(
            "Whether the client explicitly confirmed "
            "the AI interpretation."
        )
    )

    @field_validator("combination_instructions")
    @classmethod
    def validate_combination_instructions(
        cls,
        value: str | None
    ):
        if value is not None:
            value = value.strip()
            return value or None

        return value

    @model_validator(mode="after")
    def validate_answer(self):
        if self.answer is None:
            raise ValueError("Answer cannot be empty.")

        if isinstance(self.answer, str) and not self.answer.strip():
            raise ValueError("Answer cannot be empty.")

        if isinstance(self.answer, list) and not self.answer:
            raise ValueError("Answer cannot be an empty list.")

        if self.rejected_all and self.visual_feedback:
            if any(
                item.feedback != "dislike"
                for item in self.visual_feedback
            ):
                raise ValueError(
                    "If all options are rejected, every visual "
                    "feedback must be dislike."
                )

        return self
