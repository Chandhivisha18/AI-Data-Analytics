
from typing import Any, Literal

from pydantic import BaseModel, Field


class DatasetCleaningRequest(BaseModel):
    missing_strategy: Literal[
        "keep",
        "drop_rows",
        "fill_mean",
        "fill_median",
        "fill_mode",
        "fill_value",
    ] = "keep"

    fill_value: Any = None

    remove_duplicates: bool = False

    trim_whitespace: bool = False
