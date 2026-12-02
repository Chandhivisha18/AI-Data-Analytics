
import logging
import re

import httpx

from fastapi import APIRouter, HTTPException

from app.schemas.chat import ChatRequest, ChatResponse
from app.services.dataset_context import get_dataset_context
from app.services.sql_generator import generate_sql
from app.services.sql_validator import validate_sql
from app.services.sql_executor import execute_readonly_sql
from app.services.ollama_service import OLLAMA_MODEL
from app.services.result_interpreter import interpret_query_result

from app.api.metabase import create_metabase_question_record


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/chat",
    tags=["AI Chatbot"]
)


def _is_numeric_value(value) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
    )


def _has_date_dimension(columns: list[str], rows: list[dict]) -> bool:
    date_name_pattern = re.compile(
        r"(^|_)(date|datetime|timestamp|time|month|year|day)(_|$)",
        re.IGNORECASE
    )

    for column in columns:
        if date_name_pattern.search(column):
            return True

        for row in rows[:5]:
            value = row.get(column)

            if isinstance(value, str) and re.match(
                r"^\d{4}[-/]\d{1,2}[-/]\d{1,2}",
                value
            ):
                return True

    return False


def _numeric_columns(columns: list[str], rows: list[dict]) -> list[str]:
    return [
        column
        for column in columns
        if any(
            _is_numeric_value(row.get(column))
            for row in rows[:5]
        )
    ]


def choose_visualization(
    question: str,
    columns: list[str],
    rows: list[dict]
) -> str | None:
    """
    Return a Metabase chart type only when a chart is appropriate.

    Scalar and table results are rendered directly by React.
    Metabase is reserved for meaningful multi-row charts.
    """

    if not rows or not columns:
        return None

    question_lower = question.lower().strip()

    # Table requests should use the frontend HTML table.
    table_patterns = (
        r"\btable\b",
        r"\btabular\b",
        r"\bshow\s+(me\s+)?(all\s+)?records\b",
        r"\blist\s+(all\s+)?records\b",
        r"\bshow\s+(me\s+)?the\s+data\b",
        r"\bfirst\s+\d+\s+records?\b",
    )

    if any(
        re.search(pattern, question_lower)
        for pattern in table_patterns
    ):
        return None

    # A single value is a KPI/scalar, never a chart.
    if len(rows) == 1 and len(columns) == 1:
        return None

    # A single-row result is not suitable for a chart.
    if len(rows) < 2 or len(columns) < 2:
        return None

    numeric_columns = _numeric_columns(columns, rows)

    if not numeric_columns:
        return None

    # Require at least one non-numeric dimension.
    dimension_columns = [
        column
        for column in columns
        if column not in numeric_columns
    ]

    if not dimension_columns:
        return None

    # Explicit area chart.
    area_words = (
        "area chart",
        "area graph",
        "show area",
        "as an area",
    )

    if any(word in question_lower for word in area_words):
        return "area"

    # Time-series / line chart.
    line_words = (
        "line chart",
        "line graph",
        "trend",
        "over time",
        "monthly",
        "daily",
        "weekly",
        "yearly",
        "by date",
        "by month",
        "by year",
        "time series",
    )

    has_time_intent = any(
        word in question_lower
        for word in line_words
    )

    if has_time_intent or _has_date_dimension(columns, rows):
        return "line"

    # Pie / doughnut chart.
    pie_words = (
        "pie chart",
        "pie graph",
        "donut chart",
        "doughnut chart",
        "share",
        "proportion",
        "percentage",
        "composition",
        "category distribution",
        "product distribution",
    )

    if any(word in question_lower for word in pie_words):
        return "pie"

    # Only create a bar chart when the user requests
    # a comparison, grouping, breakdown, or visualization.
    chart_words = (
        "chart",
        "graph",
        "plot",
        "visualize",
        "visualise",
        "visualization",
        "visualisation",
        "compare",
        "comparison",
        "breakdown",
        "distribution",
        "group by",
        "grouped by",
    )

    has_grouping_intent = bool(
        re.search(r"\bby\s+\w+", question_lower)
    )

    has_chart_intent = (
        any(word in question_lower for word in chart_words)
        or has_grouping_intent
    )

    if has_chart_intent:
        return "bar"

    return None


@router.post("", response_model=ChatResponse)
async def chat_with_dataset(request: ChatRequest):

    try:
        # 1. Retrieve selected dataset schema.
        dataset_context = get_dataset_context(
            request.dataset_id
        )

        # 2. Generate SQL using Ollama.
        generated_sql = await generate_sql(
            question=request.message,
            dataset_context=dataset_context
        )

        # 3. Validate generated SQL.
        safe_sql = validate_sql(
            sql=generated_sql,
            allowed_table=dataset_context["table_name"]
        )

        # 4. Execute SQL in a read-only transaction.
        query_result = execute_readonly_sql(safe_sql)

        # 5. Interpret actual query results.
        try:
            answer = await interpret_query_result(
                question=request.message,
                generated_sql=safe_sql,
                query_result=query_result
            )

        except Exception:
            logger.exception(
                "AI result interpretation failed."
            )

            answer = (
                f"The query executed successfully and returned "
                f"{query_result['row_count']} row(s), but the "
                f"AI explanation could not be generated."
            )

        # 6. Decide whether a Metabase chart is appropriate.
        visualization = None
        visualization_error = None

        display_type = choose_visualization(
            question=request.message,
            columns=query_result["columns"],
            rows=query_result["rows"]
        )

        # 7. Create a Metabase question only for actual charts.
        if display_type:
            try:
                question_name = (
                    f"AI Analytics - {request.message[:100]}"
                )[:120]

                metabase_result = await create_metabase_question_record(
                    name=question_name,
                    sql=safe_sql,
                    display=display_type
                )

                visualization = {
                    "type": display_type,
                    "question_id": metabase_result["question_id"],
                    "question_name": metabase_result["question_name"],
                    "token": metabase_result["token"],
                    "metabase_url": metabase_result["metabase_url"]
                }

            except Exception:
                logger.exception(
                    "Metabase visualization creation failed."
                )

                visualization_error = (
                    "The analytics query succeeded, but the "
                    "Metabase visualization could not be created."
                )

        # 8. Return the response.
        # generated_sql remains available to the backend/API,
        # but the frontend will not display it.
        return {
            "status": "success",
            "model": OLLAMA_MODEL,
            "response": answer,
            "generated_sql": safe_sql,
            "columns": query_result["columns"],
            "rows": query_result["rows"],
            "row_count": query_result["row_count"],
            "visualization": visualization,
            "visualization_error": visualization_error
        }

    except HTTPException:
        raise

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        ) from error

    except httpx.ConnectError:
        raise HTTPException(
            status_code=503,
            detail="Cannot connect to Ollama. Please check that Ollama is running."
        )

    except httpx.TimeoutException:
        raise HTTPException(
            status_code=504,
            detail="The AI model request timed out. Please try again."
        )

    except httpx.HTTPStatusError as error:
        raise HTTPException(
            status_code=502,
            detail=f"Ollama returned HTTP {error.response.status_code}."
        ) from error

    except httpx.RequestError as error:
        raise HTTPException(
            status_code=502,
            detail="Communication with Ollama failed."
        ) from error

    except Exception as error:
        logger.exception("Analytics chat request failed.")

        raise HTTPException(
            status_code=500,
            detail=(
                "An unexpected error occurred while processing "
                "the analytics question."
            )
        ) from error
