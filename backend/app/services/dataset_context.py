
import re

from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database.connection import engine
from app.database.models import Dataset


TABLE_NAME_PATTERN = re.compile(r"dataset_[a-f0-9]{32}")


def get_dataset_context(dataset_id: int) -> dict:
    db = Session(engine)

    try:
        dataset = db.query(Dataset).filter(
            Dataset.id == dataset_id
        ).first()

        if not dataset:
            raise HTTPException(
                status_code=404,
                detail="Selected dataset was not found."
            )

        table_name = dataset.table_name

        if not TABLE_NAME_PATTERN.fullmatch(table_name):
            raise HTTPException(
                status_code=400,
                detail="Invalid dataset table reference."
            )

        query = text("""
            SELECT column_name, data_type
            FROM information_schema.columns
            WHERE table_schema = :schema_name
              AND table_name = :table_name
            ORDER BY ordinal_position
        """)

        with engine.connect() as connection:
            rows = connection.execute(
                query,
                {
                    "schema_name": "public",
                    "table_name": table_name
                }
            ).fetchall()

        if not rows:
            raise HTTPException(
                status_code=404,
                detail="Dataset table or its columns were not found."
            )

        columns = [
            {
                "name": row.column_name,
                "data_type": row.data_type
            }
            for row in rows
        ]

        return {
            "dataset_id": dataset.id,
            "dataset_name": dataset.dataset_name,
            "table_name": table_name,
            "row_count": dataset.row_count,
            "column_count": dataset.column_count,
            "columns": columns
        }

    finally:
        db.close()
