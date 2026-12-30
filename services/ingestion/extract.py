"""Extract structured clinical data with the LLM, validated by Pydantic, with retries."""

import httpx
import structlog
from pydantic import ValidationError

from libs.common.llm import get_llm

from .schemas import ClinicalExtraction

log = structlog.get_logger()

SYSTEM = (
    "You extract structured data from clinical documents. Return only JSON matching the schema. "
    "Use only information present in the text. Copy names exactly as written. "
    "If something is not present, leave the list empty or the field null. Never invent data."
)


async def extract(text: str, doc_type: str, retries: int = 1) -> ClinicalExtraction | None:
    llm = get_llm()
    messages = [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": f"Document type: {doc_type}\n\n{text}"},
    ]
    for attempt in range(retries + 1):
        try:
            raw = await llm.chat(
                messages, format=ClinicalExtraction.model_json_schema(), max_tokens=1200
            )
        except (httpx.TimeoutException, RuntimeError) as err:
            log.warning("extraction_call_failed", attempt=attempt, error=str(err)[:200])
            return None
        try:
            return ClinicalExtraction.model_validate_json(raw)
        except ValidationError as err:
            log.warning("extraction_invalid", attempt=attempt, error=str(err)[:200])
            messages += [
                {"role": "assistant", "content": raw},
                {
                    "role": "user",
                    "content": "That did not match the schema. Return corrected JSON only.",
                },
            ]
    return None
