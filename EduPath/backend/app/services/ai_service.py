import json
import logging
import re
from typing import Optional, Type, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from app.config import settings

logger = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)


async def generate_structured(prompt: str, output_type: Type[T]) -> Optional[T]:
    """Request validated JSON from an OpenAI-compatible provider, or signal fallback."""
    api_key = settings.llm_api_key.get_secret_value()
    if not api_key or settings.llm_provider != "openai-compatible":
        return None
    body = {
        "model": settings.llm_model,
        "temperature": 0.3,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": "Return only JSON matching the requested structure."},
            {"role": "user", "content": prompt},
        ],
    }
    headers = {"Authorization": "Bearer " + api_key}
    try:
        async with httpx.AsyncClient(timeout=settings.llm_timeout_seconds) as client:
            response = await client.post(
                settings.llm_base_url.rstrip("/") + "/chat/completions",
                json=body,
                headers=headers,
            )
            if response.status_code == 429:
                await __import__("asyncio").sleep(0.35)
                response = await client.post(
                    settings.llm_base_url.rstrip("/") + "/chat/completions",
                    json=body,
                    headers=headers,
                )
            response.raise_for_status()
            content = response.json()["choices"][0]["message"]["content"]
            content = re.sub(r"^```(?:json)?\s*|\s*```$", "", content.strip())
            return output_type.model_validate(json.loads(content))
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError, ValidationError):
        logger.warning("Configured LLM request failed or returned invalid structured output")
        return None
