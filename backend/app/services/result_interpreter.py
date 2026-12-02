
import json
import logging

from app.services.ollama_service import generate_response


logger = logging.getLogger(__name__)


async def interpret_query_result(
    question: str,
    generated_sql: str,
    query_result: dict
) -> str:
    """
    Convert SQL query results into a natural-language answer.
    """

    rows = query_result["rows"]

    # Limit the context sent to the LLM.
    sample_rows = rows[:100]

    result_context = {
        "columns": query_result["columns"],
        "returned_row_count": query_result["row_count"],
        "sample_rows": sample_rows,
        "sample_truncated": len(rows) > 100
    }

    prompt = f"""
You are a professional data analytics assistant.

Answer the user's analytics question using ONLY the
provided SQL query results.

USER QUESTION:
{question}

EXECUTED SQL:
{generated_sql}

QUERY RESULTS:
{json.dumps(result_context, ensure_ascii=False, default=str)}

STRICT RULES:
1. Base your answer only on the supplied query results.
2. Never invent numbers, facts, or explanations.
3. Include relevant numerical values in your answer.
4. Explain aggregate results clearly.
5. If the result contains multiple categories, summarize
   the important values.
6. If no rows were returned, clearly state that no
   matching records were found.
7. Do not claim that the sample represents all records
   when sample_truncated is true.
8. Use concise, professional business language.
9. Do not generate SQL.
10. Do not include Markdown code fences.

Return only the final answer.
"""

    result = await generate_response(prompt)

    return result["response"].strip()
