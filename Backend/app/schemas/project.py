
from pydantic import BaseModel, Field
from typing import Literal


class ProjectCreate(BaseModel):
    project_name: str = Field(
        ...,
        min_length=3,
        max_length=100,
        description="Name of the project"
    )

    original_request: str = Field(
        ...,
        min_length=20,
        max_length=5000,
        description="Original project request provided by the client"
    )

    additional_context: str | None = Field(
        default=None,
        max_length=3000,
        description="Optional background, constraints or extra details"
    )

    domain: Literal["Web", "Mobile", "Branding", "Other"] = Field(
        ...,
        description="Category of the project"
    )
