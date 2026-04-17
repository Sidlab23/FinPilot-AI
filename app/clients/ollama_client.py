"""Thin async wrapper around the Ollama HTTP API with structured output support."""
import json
from typing import Any, Type, TypeVar
import httpx
from pydantic import BaseModel, ValidationError
from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()

T = TypeVar("T", bound=BaseModel)


class OllamaError(Exception):
    pass


class OllamaClient:
    def __init__(self) -> None:
        self.base_url = settings.ollama_base_url
        self.model = settings.ollama_model
        self.timeout = settings.ollama_timeout
        self.max_retries = settings.ollama_max_retries

    def _build_json_prompt(self, prompt: str, schema: dict) -> str:
        """Wrap the prompt to instruct the model to return valid JSON only."""
        schema_str = json.dumps(schema, indent=2)
        return (
            f"{prompt}\n\n"
            f"IMPORTANT: Respond with ONLY valid JSON that matches this schema. "
            f"No explanation, no markdown, no code blocks.\n\n"
            f"Schema:\n{schema_str}"
        )

    async def generate(self, prompt: str, system: str = "") -> str:
        """Raw text generation via Ollama /api/generate."""
        payload: dict[str, Any] = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
        }
        if system:
            payload["system"] = system

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.post(f"{self.base_url}/api/generate", json=payload)
                response.raise_for_status()
                return response.json()["response"].strip()
            except httpx.HTTPStatusError as e:
                raise OllamaError(f"Ollama HTTP error: {e.response.status_code}") from e
            except httpx.RequestError as e:
                raise OllamaError(f"Ollama connection error: {e}") from e

    async def generate_structured(
        self,
        prompt: str,
        schema_class: Type[T],
        system: str = "",
        retries: int | None = None,
    ) -> T:
        """
        Generate a structured response validated against a Pydantic model.
        Retries with stricter instructions on parse/validation failure.
        """
        max_retries = retries if retries is not None else self.max_retries
        schema = schema_class.model_json_schema()
        strict_prompt = self._build_json_prompt(prompt, schema)

        last_error: Exception | None = None
        for attempt in range(max_retries):
            try:
                raw = await self.generate(
                    prompt=strict_prompt if attempt == 0 else self._stricter_prompt(strict_prompt, attempt),
                    system=system,
                )
                cleaned = self._extract_json(raw)
                result = schema_class.model_validate_json(cleaned)
                if attempt > 0:
                    logger.info("structured_output_recovered", attempt=attempt)
                return result
            except (ValidationError, ValueError, json.JSONDecodeError) as e:
                last_error = e
                logger.warning("structured_output_failed", attempt=attempt, error=str(e))

        raise OllamaError(f"Failed to get valid structured output after {max_retries} attempts: {last_error}")

    def _stricter_prompt(self, prompt: str, attempt: int) -> str:
        prefix = (
            f"[Attempt {attempt + 1}] Your previous response was not valid JSON. "
            "Return ONLY raw JSON with no markdown, no backticks, no explanation.\n\n"
        )
        return prefix + prompt

    def _extract_json(self, text: str) -> str:
        """Strip markdown code fences if the model included them."""
        text = text.strip()
        if text.startswith("```"):
            lines = text.splitlines()
            # strip first and last fence lines
            inner = lines[1:-1] if lines[-1].strip() == "```" else lines[1:]
            text = "\n".join(inner).strip()
        # find first { or [ to handle leading prose
        for i, ch in enumerate(text):
            if ch in ("{", "["):
                text = text[i:]
                break
        return text

    async def health_check(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                resp = await client.get(f"{self.base_url}/api/tags")
                return resp.status_code == 200
        except Exception:
            return False


_client: OllamaClient | None = None


def get_ollama_client() -> OllamaClient:
    global _client
    if _client is None:
        _client = OllamaClient()
    return _client
