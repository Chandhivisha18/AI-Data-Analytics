
import os
import time
from typing import Literal

import httpx
import jwt
import sqlglot
from sqlglot import exp
from dotenv import load_dotenv
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field


load_dotenv()

router = APIRouter(prefix="/metabase", tags=["Metabase"])

METABASE_URL = os.getenv(
    "METABASE_URL",
    "http://localhost:3000"
).rstrip("/")

METABASE_API_KEY = os.getenv("METABASE_API_KEY")
METABASE_SECRET_KEY = os.getenv("METABASE_SECRET_KEY")

METABASE_DATABASE_ID = int(
    os.getenv("METABASE_DATABASE_ID", "2")
)

METABASE_QUESTION_ID = int(
    os.getenv("METABASE_QUESTION_ID", "40")
)


class CreateQuestionRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    sql: str = Field(min_length=1)

    display: Literal[
        "table",
        "bar",
        "line",
        "pie",
        "area",
        "scalar"
    ] = "table"


def validate_read_only_sql(sql: str) -> str:
    cleaned_sql = sql.strip()

    if not cleaned_sql:
        raise HTTPException(
            status_code=400,
            detail="SQL query cannot be empty."
        )

    try:
        parsed_queries = sqlglot.parse(
            cleaned_sql,
            read="postgres"
        )

        parsed_queries = [
            query for query in parsed_queries
            if query is not None
        ]

        if len(parsed_queries) != 1:
            raise HTTPException(
                status_code=400,
                detail="Only one SQL statement is allowed."
            )

        parsed = parsed_queries[0]

        allowed_types = (
            exp.Select,
            exp.Union,
            exp.Intersect,
            exp.Except
        )

        if not isinstance(parsed, allowed_types):
            raise HTTPException(
                status_code=400,
                detail="Only read-only SELECT queries are allowed."
            )

        if isinstance(parsed, exp.Select):
            if parsed.args.get("into") is not None:
                raise HTTPException(
                    status_code=400,
                    detail="SELECT INTO is not allowed."
                )

            if parsed.args.get("locks"):
                raise HTTPException(
                    status_code=400,
                    detail="Locking queries are not allowed."
                )

        return parsed.sql(dialect="postgres")

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=400,
            detail="Invalid SQL query."
        ) from error


def generate_question_token(question_id: int) -> str:
    if not METABASE_SECRET_KEY:
        raise HTTPException(
            status_code=500,
            detail="Metabase embedding secret is not configured."
        )

    payload = {
        "resource": {
            "question": question_id
        },
        "params": {},
        "exp": int(time.time()) + 600
    }

    return jwt.encode(
        payload,
        METABASE_SECRET_KEY,
        algorithm="HS256"
    )


async def enable_guest_embedding(
    client: httpx.AsyncClient,
    question_id: int,
    headers: dict
) -> dict:
    """
    Enable and publish an individual Metabase question
    for guest embedding.
    """

    embedding_payload = {
        "enable_embedding": True,
        "embedding_params": {},
        "embedding_type": "guest-embed"
    }

    try:
        update_response = await client.put(
            f"{METABASE_URL}/api/card/{question_id}",
            json=embedding_payload,
            headers=headers
        )

        update_response.raise_for_status()

        verify_response = await client.get(
            f"{METABASE_URL}/api/card/{question_id}",
            headers=headers
        )

        verify_response.raise_for_status()

        card_data = verify_response.json()

        embedding_enabled = (
            card_data.get("enable_embedding") is True
        )

        guest_embedding = (
            card_data.get("embedding_type") == "guest-embed"
        )

        published = bool(
            card_data.get("initially_published_at")
        )

        if not (
            embedding_enabled
            and guest_embedding
            and published
        ):
            raise HTTPException(
                status_code=409,
                detail={
                    "message": (
                        "Metabase question was created, but "
                        "guest embedding could not be verified."
                    ),
                    "question_id": question_id,
                    "enable_embedding": embedding_enabled,
                    "embedding_type": card_data.get(
                        "embedding_type"
                    ),
                    "published": published
                }
            )

        return card_data

    except HTTPException:
        raise

    except httpx.HTTPStatusError as error:
        raise HTTPException(
            status_code=502,
            detail=(
                "Metabase guest embedding configuration failed: "
                f"{error.response.text[:1000]}"
            )
        ) from error

    except httpx.RequestError as error:
        raise HTTPException(
            status_code=503,
            detail="Unable to configure guest embedding."
        ) from error


async def create_metabase_question_record(
    name: str,
    sql: str,
    display: str
) -> dict:
    """
    Create a Metabase question, enable guest embedding,
    verify publication, and generate its JWT.
    """

    if not METABASE_API_KEY:
        raise HTTPException(
            status_code=500,
            detail="Metabase API key is not configured."
        )

    if not METABASE_SECRET_KEY:
        raise HTTPException(
            status_code=500,
            detail="Metabase embedding secret is not configured."
        )

    validated_sql = validate_read_only_sql(sql)

    payload = {
        "name": name,
        "type": "question",
        "dataset_query": {
            "database": METABASE_DATABASE_ID,
            "type": "native",
            "native": {
                "query": validated_sql
            }
        },
        "display": display,
        "visualization_settings": {}
    }

    headers = {
        "X-API-Key": METABASE_API_KEY,
        "Content-Type": "application/json",
        "Accept": "application/json"
    }

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:

            # 1. Create the question.
            response = await client.post(
                f"{METABASE_URL}/api/card",
                json=payload,
                headers=headers
            )

            response.raise_for_status()

            card_data = response.json()
            question_id = card_data.get("id")

            if not question_id:
                raise HTTPException(
                    status_code=502,
                    detail=(
                        "Metabase did not return a question ID."
                    )
                )

            # 2. Enable and verify guest embedding.
            verified_card = await enable_guest_embedding(
                client=client,
                question_id=question_id,
                headers=headers
            )

        # 3. Generate JWT after successful verification.
        token = generate_question_token(question_id)

        return {
            "question_id": question_id,
            "question_name": verified_card.get(
                "name",
                name
            ),
            "display": display,
            "embedding_enabled": True,
            "embedding_type": "guest-embed",
            "published": True,
            "token": token,
            "metabase_url": METABASE_URL
        }

    except HTTPException:
        raise

    except httpx.HTTPStatusError as error:
        raise HTTPException(
            status_code=502,
            detail=(
                "Metabase question creation failed: "
                f"{error.response.text[:1000]}"
            )
        ) from error

    except httpx.RequestError as error:
        raise HTTPException(
            status_code=503,
            detail="Unable to connect to Metabase."
        ) from error


@router.get("/embed-token")
def generate_embed_token():
    try:
        token = generate_question_token(
            METABASE_QUESTION_ID
        )

        return {
            "token": token,
            "question_id": METABASE_QUESTION_ID,
            "metabase_url": METABASE_URL
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=(
                "Unable to generate Metabase embedding token."
            )
        ) from error


@router.post("/create-question")
async def create_metabase_question(
    request: CreateQuestionRequest
):
    result = await create_metabase_question_record(
        name=request.name,
        sql=request.sql,
        display=request.display
    )

    return {
        "success": True,
        **result,
        "embed_url": (
            f"{METABASE_URL}/question/{result['question_id']}"
        )
    }
