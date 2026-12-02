
from fastapi.encoders import jsonable_encoder
from sqlalchemy import text

from app.database.connection import engine


def execute_readonly_sql(sql: str) -> dict:
    """
    Execute a validated SQL query in a read-only transaction.
    """

    with engine.connect() as connection:

        with connection.begin():

            # PostgreSQL enforces read-only mode for this transaction.
            connection.execute(
                text("SET TRANSACTION READ ONLY")
            )

            result = connection.execute(
                text(sql)
            )

            if not result.returns_rows:
                raise ValueError(
                    "The SQL query did not return rows."
                )

            columns = list(result.keys())

            rows = [
                dict(row)
                for row in result.mappings().fetchmany(500)
            ]

            records = jsonable_encoder(rows)

            return {
                "columns": columns,
                "rows": records,
                "row_count": len(records)
            }
