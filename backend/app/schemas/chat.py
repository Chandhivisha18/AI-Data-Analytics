
from typing import Literal

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    dataset_id: int = Field(
        ...,
        gt=0,
        description="ID of the selected dataset"
    )

    message: str = Field(
        ...,
        min_length=1,
        max_length=10000,
        description="User's analytics question"
    )


class VisualizationResponse(BaseModel):
    type: Literal[
        "table",
        "bar",
        "line",
        "pie",
        "area",
        "scalar"
    ]

    question_id: int
    question_name: str
    token: str
    metabase_url: str


class ChatResponse(BaseModel):
    status: str
    model: str
    response: str
    generated_sql: str
    columns: list[str]
    rows: list[dict]
    row_count: int

    visualization: VisualizationResponse | None = None
    visualization_error: str | None = None
