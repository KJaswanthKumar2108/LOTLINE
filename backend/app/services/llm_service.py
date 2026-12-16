import json
import logging
import time
from typing import Any, Dict, Optional, Type

from groq import Groq
from pydantic import BaseModel, ValidationError

from app.config import get_settings

logger = logging.getLogger("lotline.llm")


class LLMService:
    """
    Configurable Groq provider abstraction with:
    - Structured JSON output
    - Optional Pydantic schema validation
    - Safe retry for transient timeouts/rate limits
    - Explicit distinction between live Groq inference and deterministic fallback
    """

    def __init__(self) -> None:
        self.settings = get_settings()
        self._client: Optional[Groq] = None

    @property
    def is_configured(self) -> bool:
        return bool(self.settings.GROQ_API_KEY)

    def _get_client(self) -> Optional[Groq]:
        if not self.is_configured:
            return None
        if self._client is None:
            self._client = Groq(
                api_key=self.settings.GROQ_API_KEY,
                timeout=float(self.settings.GROQ_TIMEOUT_SECONDS),
                max_retries=2,
            )
        return self._client

    def complete_json(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        fallback: Dict[str, Any],
        schema_model: Optional[Type[BaseModel]] = None,
        temperature: float = 0.1,
    ) -> Dict[str, Any]:
        """Execute a structured JSON completion with Groq, validating schema and falling back safely."""
        client = self._get_client()
        if client is None:
            return {**fallback, "_llm_mode": "deterministic_fallback", "_llm_reason": "GROQ_API_KEY not configured"}

        last_error: Optional[str] = None
        for attempt in range(1, 3):
            try:
                response = client.chat.completions.create(
                    model=self.settings.GROQ_MODEL,
                    temperature=temperature,
                    response_format={"type": "json_object"},
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                )
                raw_content = response.choices[0].message.content or "{}"
                parsed = json.loads(raw_content)
                if not isinstance(parsed, dict):
                    raise ValueError("LLM response JSON is not an object")
                if schema_model is not None:
                    validated = schema_model.model_validate(parsed)
                    parsed = validated.model_dump()
                parsed["_llm_mode"] = "groq"
                parsed["_llm_model"] = self.settings.GROQ_MODEL
                return parsed
            except (json.JSONDecodeError, ValidationError, ValueError) as exc:
                last_error = f"Invalid structured output ({type(exc).__name__})"
                logger.warning("Groq attempt %d returned invalid JSON/schema: %s", attempt, type(exc).__name__)
                break
            except Exception as exc:
                last_error = f"Groq unavailable ({type(exc).__name__})"
                logger.warning("Groq attempt %d failed: %s", attempt, type(exc).__name__)
                if attempt < 2:
                    time.sleep(0.5)

        return {
            **fallback,
            "_llm_mode": "deterministic_fallback",
            "_llm_reason": last_error or "Groq call failed",
        }


llm_service = LLMService()
