
import os
import httpx
from dotenv import load_dotenv

load_dotenv()

OLLAMA_BASE_URL = os.getenv(
    "OLLAMA_BASE_URL",
    "http://localhost:11434"
)

OLLAMA_MODEL = os.getenv(
    "OLLAMA_MODEL",
    "llama3.2:3b"
)

OLLAMA_TIMEOUT = float(
    os.getenv("OLLAMA_TIMEOUT_SECONDS", "180")
)


async def generate_response(prompt: str) -> dict:
    """
    Send a prompt to the locally running Ollama model
    and return its generated response.
    """

    url = f"{OLLAMA_BASE_URL.rstrip('/')}/api/chat"

    payload = {
        "model": OLLAMA_MODEL,
        "messages": [
            {
                "role": "user",
                "content": prompt
            }
        ],
        "stream": False,
        "think": False,
        "keep_alive": "10m",
        "options": {
            "temperature": 0.2
        }
    }

    async with httpx.AsyncClient(
        timeout=OLLAMA_TIMEOUT
    ) as client:

        response = await client.post(
            url,
            json=payload
        )

        response.raise_for_status()

        result = response.json()

    message = result.get("message", {})
    content = message.get("content", "").strip()

    if not content:
        raise ValueError(
            "Ollama returned an empty response."
        )

    return {
        "model": result.get("model", OLLAMA_MODEL),
        "response": content,
        "done": result.get("done", False)
    }
