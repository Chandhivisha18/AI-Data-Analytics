
from app.services.ollama_service import generate_response


def build_column_details(columns: list) -> str:
    return "\n".join(
        f'- "{column["name"]}" ({column["data_type"]})'
        for column in columns
    )


async def generate_sql(
    question: str,
    dataset_context: dict
) -> str:

    table_name = dataset_context["table_name"]
    dataset_name = dataset_context["dataset_name"]
    row_count = dataset_context["row_count"]
    columns = dataset_context["columns"]

    column_details = build_column_details(columns)

    available_column_names = [
        column["name"] for column in columns
    ]

    prompt = f"""
You are an expert PostgreSQL SQL query generator
for a data analytics application.

Your task is to convert the user's question into
one accurate PostgreSQL SELECT query.

DATASET INFORMATION:

Dataset: {dataset_name}
Table: public."{table_name}"
Total rows: {row_count}

AVAILABLE COLUMNS:

{column_details}

USER QUESTION:

{question}

IMPORTANT QUERY INTERPRETATION RULES:

1. TOTAL / SUM QUESTIONS:
   If the user asks for the total, sum, or overall
   quantity of a numeric column, use SUM().

   Example:
   Question: What is the total quantity?

   SQL:
   SELECT SUM("quantity") AS total_quantity
   FROM public."{table_name}";

2. AVERAGE QUESTIONS:
   If the user asks for an average, use AVG().

   Example:
   SELECT AVG("unitprice") AS average_unitprice
   FROM public."{table_name}";

3. COUNT QUESTIONS:
   If the user asks how many records or rows exist,
   use COUNT(*).

   If the user asks how many distinct products exist,
   use COUNT(DISTINCT "product").

4. HIGHEST / LOWEST QUESTIONS:
   If the user asks for the highest or lowest value,
   use MAX() or MIN() when only the value is requested.

   If the user asks which product or record has
   the highest or lowest value, use ORDER BY
   with DESC or ASC and LIMIT 1.

5. GROUPING QUESTIONS:
   If the user asks for totals, averages or counts
   for each product, category or other group,
   use GROUP BY.

   Example:
   Question: Show total quantity for each product.

   SQL:
   SELECT
       "product",
       SUM("quantity") AS total_quantity
   FROM public."{table_name}"
   GROUP BY "product"
   ORDER BY total_quantity DESC;

6. FILTER QUESTIONS:
   Use WHERE when the user specifies a condition.

7. SORTING QUESTIONS:
   Use ORDER BY when the user asks to sort,
   rank or arrange results.

8. ROW-LEVEL QUESTIONS:
   If the user asks to display records or list data
   without requesting aggregation, return the
   relevant columns or SELECT * with a reasonable LIMIT.

9. SALES CALCULATION:
   If the user explicitly asks for sales revenue
   or sales amount, and both quantity and unit price
   columns are available, calculate revenue using
   SUM(quantity * unit_price).
   Do not confuse revenue with total quantity.

STRICT SQL RULES:

1. Generate PostgreSQL-compatible SQL only.
2. Use only this table:
   public."{table_name}"
3. Use only these available columns:
   {", ".join(available_column_names)}
4. Always double-quote column identifiers.
5. Never invent table names or column names.
6. Generate exactly one SELECT query.
7. Never generate INSERT, UPDATE, DELETE, DROP,
   ALTER, CREATE, TRUNCATE or other modification SQL.
8. Never use JOIN or access another table.
9. Never access system catalogs or information_schema.
10. Never include Markdown code fences.
11. Never include explanations or comments.
12. Use LIMIT 500 for row-level queries.
13. Do not add LIMIT to aggregate queries unless
    it is necessary for a grouped or ranked result.
14. Never calculate totals manually from individual rows.
    Use SQL aggregate functions instead.
15. If a requested column does not exist, do not invent it.

FINAL INSTRUCTION:

Return only one valid PostgreSQL SELECT query.
Do not return anything before or after the SQL query.
"""

    result = await generate_response(prompt)

    generated_sql = result["response"].strip()

    # Remove accidental Markdown code fences.
    generated_sql = generated_sql.replace(
        "```sql", ""
    ).replace(
        "```", ""
    ).strip()

    return generated_sql
