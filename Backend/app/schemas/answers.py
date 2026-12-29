
from typing import Any

from pydantic import BaseModel, Field, model_validator


class ClientAnswerCreate(BaseModel):
    answer: Any = Field(
        ...,
        description=(
            "Client's answer. Can be text, a selected option, "
            "or a list of selected options."
        )
    )

    @model_validator(mode="after")
    def validate_answer(self):
        if self.answer is None:
            raise ValueError("Answer cannot be empty.")

        if isinstance(self.answer, str) and not self.answer.strip():
            raise ValueError("Answer cannot be empty.")

        if isinstance(self.answer, list) and not self.answer:
            raise ValueError("Answer cannot be an empty list.")

        return self
