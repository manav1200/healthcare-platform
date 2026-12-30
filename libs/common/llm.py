from typing import Any, Protocol

import httpx

from .config import settings


class LLMClient(Protocol):
    async def chat(
        self,
        messages: list[dict],
        format: Any = None,
        temperature: float = 0.0,
        max_tokens: int | None = None,
    ) -> str: ...
    async def embed(self, texts: list[str]) -> list[list[float]]: ...


def _raise(r: httpx.Response) -> None:
    if r.is_error:
        raise RuntimeError(f"Ollama {r.status_code}: {r.text}")


class OllamaClient:
    async def chat(
        self,
        messages: list[dict],
        format: Any = None,
        temperature: float = 0.0,
        max_tokens: int | None = None,
    ) -> str:
        options: dict[str, Any] = {"temperature": temperature}
        if max_tokens:
            options["num_predict"] = max_tokens  # hard cap on generated tokens
        payload: dict[str, Any] = {
            "model": settings.llm_model,
            "messages": messages,
            "stream": False,
            "options": options,
        }
        if format:
            payload["format"] = format
        async with httpx.AsyncClient(timeout=300) as client:
            r = await client.post(f"{settings.ollama_url}/api/chat", json=payload)
            _raise(r)
            return r.json()["message"]["content"]

    async def embed(self, texts: list[str]) -> list[list[float]]:
        async with httpx.AsyncClient(timeout=600) as client:
            r = await client.post(
                f"{settings.ollama_url}/api/embed",
                json={"model": settings.embed_model, "input": texts},
            )
            _raise(r)
            return r.json()["embeddings"]


def get_llm() -> LLMClient:
    if settings.llm_provider == "ollama":
        return OllamaClient()
    raise NotImplementedError(f"Provider not implemented yet: {settings.llm_provider}")
