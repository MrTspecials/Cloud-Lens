import os

import httpx

LLM_BASE_URL = os.environ.get("LLM_BASE_URL", "http://host.docker.internal:11434/v1")
LLM_API_KEY = os.environ.get("LLM_API_KEY", "ollama")
LLM_MODEL = os.environ.get("LLM_MODEL", "llama3.2:3b")
EMBED_MODEL = os.environ.get("EMBED_MODEL", "nomic-embed-text")
TIMEOUT_SECONDS = 90  # the first call loads the model into memory, which is slow


class LLMError(Exception):
    """The AI service could not be reached or returned something unusable."""


def _post(path: str, payload: dict) -> dict:
    try:
        res = httpx.post(
            f"{LLM_BASE_URL}{path}",
            json=payload,
            headers={"Authorization": f"Bearer {LLM_API_KEY}"},
            timeout=TIMEOUT_SECONDS,
        )
        res.raise_for_status()
        return res.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise LLMError(f"AI service unavailable: {exc}") from exc


def embed(texts: list[str]) -> list[list[float]]:
    data = _post("/embeddings", {"model": EMBED_MODEL, "input": texts})
    try:
        return [item["embedding"] for item in data["data"]]
    except (KeyError, TypeError) as exc:
        raise LLMError("Unexpected embeddings response") from exc


def chat_completion(messages: list[dict], max_tokens: int = 300) -> str:
    data = _post(
        "/chat/completions",
        {
            "model": LLM_MODEL,
            "messages": messages,
            "temperature": 0.2,
            "max_tokens": max_tokens,
        },
    )
    try:
        return data["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, TypeError) as exc:
        raise LLMError("Unexpected chat response") from exc