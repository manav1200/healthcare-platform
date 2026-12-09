from typing import Protocol

import httpx

from .config import settings


class LLMClient(Protocol):
    async def chat(self, messages: list[dict]) -> str: ...
    async def embed(self, texts: list[str]) -> list[list[float]]: ...


class OllamaClient:
    async def chat(self, messages: list[dict]) -> str:
        async with httpx.AsyncClient(timeout=300) as client:
            r = await client.post(
                f"{settings.ollama_url}/api/chat",
                json={"model": settings.llm_model, "messages": messages, "stream": False},
            )
            r.raise_for_status()
            return r.json()["message"]["content"]

    async def embed(self, texts: list[str]) -> list[list[float]]:
        async with httpx.AsyncClient(timeout=300) as client:
            r = await client.post(
                f"{settings.ollama_url}/api/embed",
                json={"model": settings.embed_model, "input": texts},
            )
            r.raise_for_status()
            return r.json()["embeddings"]


def get_llm() -> LLMClient:
    if settings.llm_provider == "ollama":
        return OllamaClient()
    raise NotImplementedError(f"Provider not implemented yet: {settings.llm_provider}")
