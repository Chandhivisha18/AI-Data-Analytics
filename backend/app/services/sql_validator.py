
import re

import sqlglot
from sqlglot import exp


MAX_QUERY_ROWS = 500

TABLE_NAME_PATTERN = re.compile(
    r"dataset_[a-f0-9]{32}"
)


def enforce_result_limit(query: exp.Select) -> None:
    """
    Preserve valid LLM-generated limits.
    Add a default limit when necessary.
    Never allow more than MAX_QUERY_ROWS.
    """

    limit_node = query.args.get("limit")

    # If a LIMIT already exists, preserve it unless
    # it exceeds the application's maximum.
    if limit_node is not None:

        limit_value = limit_node.expression

        if (
            isinstance(limit_value, exp.Literal)
            and not limit_value.is_string
        ):
            try:
                requested_limit = int(limit_value.this)

                if requested_limit <= 0:
                    raise ValueError(
                        "SQL LIMIT must be greater than zero."
                    )

                if requested_limit > MAX_QUERY_ROWS:
                    query.limit(
                        MAX_QUERY_ROWS,
                        copy=False
                    )

            except (TypeError, ValueError) as error:
                raise ValueError(
                    "The generated SQL contains an invalid LIMIT."
                ) from error

        else:
            raise ValueError(
                "Only a numeric SQL LIMIT is allowed."
            )

        return

    # Detect aggregate queries.
    has_aggregate = any(
        isinstance(node, exp.AggFunc)
        for node in query.walk()
    )

    has_group_by = query.args.get("group") is not None

    # A single aggregate result does not need LIMIT.
    if has_aggregate and not has_group_by:
        return

    # Add a safety limit for row-level and grouped results.
    query.limit(
        MAX_QUERY_ROWS,
        copy=False
    )


def validate_sql(
    sql: str,
    allowed_table: str
) -> str:

    if not TABLE_NAME_PATTERN.fullmatch(allowed_table):
        raise ValueError(
            "Invalid selected dataset table."
        )

    if not sql or not sql.strip():
        raise ValueError(
            "The generated SQL is empty."
        )

    try:
        statements = sqlglot.parse(
            sql,
            read="postgres"
        )

    except sqlglot.errors.ParseError as error:
        raise ValueError(
            "The generated SQL could not be parsed."
        ) from error

    if len(statements) != 1:
        raise ValueError(
            "Only one SQL statement is allowed."
        )

    query = statements[0]

    if not isinstance(query, exp.Select):
        raise ValueError(
            "Only SELECT queries are allowed."
        )

    # Collect CTE names.
    cte_names = {
        cte.alias_or_name.lower()
        for cte in query.find_all(exp.CTE)
    }

    base_tables = []

    for table in query.find_all(exp.Table):

        table_name = table.name.lower()

        if table_name in cte_names:
            continue

        if table_name != allowed_table.lower():
            raise ValueError(
                "Query references a table outside the selected dataset."
            )

        if table.db and table.db.lower() != "public":
            raise ValueError(
                "Only the public schema is allowed."
            )

        if table.catalog:
            raise ValueError(
                "Database-qualified table references are not allowed."
            )

        base_tables.append(table)

    if not base_tables:
        raise ValueError(
            "Query must reference the selected dataset."
        )

    # Reject unsafe or unsupported constructs.
    forbidden_types = (
        exp.Insert,
        exp.Update,
        exp.Delete,
        exp.Drop,
        exp.Create,
        exp.Alter,
        exp.Command,
    )

    for node in query.walk():

        if isinstance(node, forbidden_types):
            raise ValueError(
                "The query contains a prohibited SQL operation."
            )

        if isinstance(node, exp.Func) and (
            node.sql_name().upper() in {
                "PG_READ_FILE",
                "PG_READ_BINARY_FILE",
                "PG_LS_DIR",
                "PG_SLEEP",
                "DBLINK",
            }
        ):
            raise ValueError(
                "The query contains a prohibited PostgreSQL function."
            )

    # Apply safe result limits.
    enforce_result_limit(query)

    return query.sql(dialect="postgres")
