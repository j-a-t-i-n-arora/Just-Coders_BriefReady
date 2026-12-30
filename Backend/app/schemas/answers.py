
from typing import Any

from pydantic import BaseModel, Field, model_validator


class VisualFeedback(BaseModel):
    sample_id: str = Field(
        ...,
        min_length=1,
        description="ID of the visual sample being reviewed."
    )

    feedback: str = Field(
        ...,
        description="like, dislike, or partial."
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

    @model_validator(mode="after")
    def validate_feedback(self):
        if self.feedback not in {"like", "dislike", "partial"}:
            raise ValueError(
                "Feedback must be like, dislike, or partial."
            )

        if self.feedback == "partial" and not (
            self.liked_elements or self.explanation
        ):
            raise ValueError(
                "Please specify which parts you like."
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
        description="Whether the client explicitly confirmed the AI interpretation."
    )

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
                    "If all options are rejected, every visual feedback must be dislike."
                )

        return self
