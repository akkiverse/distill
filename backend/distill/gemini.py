"""Google Gemini, the backup AI (US-15, added CR-0013), behind the `GeminiBackend` adapter.

The live adapter uses the official `google-genai` package with its async client. Tests use a mock; nothing here is called
from tests against Google. The key comes only from `GEMINI_API_KEY` (a Vercel variable) and is never logged or shown,
except its last four characters on the admin screen (AC-15.10).

Every call (AC-15.5): the system prompt is passed separately, the answer is JSON with a flat response schema, and the
least thinking the model allows. Google's docs (checked 6 Dec 2026) say Gemini 3.5 Flash-Lite and later ignore
`temperature` and that later models will refuse it, so temperature 0 is sent only to Gemini 2.x models (ADR-0010).
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import os
from dataclasses import dataclass, field
from typing import Any, Protocol

log = logging.getLogger("distill.gemini")

KEY_ENV = "GEMINI_API_KEY"


def api_key() -> str:
    return os.environ.get(KEY_ENV, "").strip()


def key_hint() -> str:
    """AC-15.10: only the last four characters, for "Set in Vercel, ends in …XXXX"."""
    k = api_key()
    return k[-4:] if len(k) >= 8 else ""


@dataclass
class GeminiAnswer:
    text: str
    data: Any = None
    finish: str = ""
    model: str = ""
    input_tokens: int = 0
    output_tokens: int = 0
    thinking_tokens: int = 0
    seconds: float = 0.0
    extra: dict = field(default_factory=dict, repr=False)


class GeminiError(Exception):
    """Gemini didn't give an answer. `kind`:
    spend_limit (429 RESOURCE_EXHAUSTED or 402: pause, no retry), server (500 or 503: one retry), unreachable (no answer,
    timeout, other 5xx), refused (any other error: bad key, unknown model, refused request)."""

    def __init__(self, kind: str, message: str, status: int | None = None):
        super().__init__(message)
        self.kind = kind
        self.message = message
        self.status = status


class GeminiBackend(Protocol):
    async def generate(self, *, model: str, system: str, user: str, schema: dict, max_tokens: int, seconds: float) -> GeminiAnswer: ...


def thinking_and_temperature(model: str) -> dict[str, Any]:
    """AC-15.5: the least thinking each model family allows, and temperature 0 only where the model still uses it."""
    m = model.lower()
    if m.startswith("gemini-2.5"):
        return {"thinking_config": {"thinking_budget": 128 if "pro" in m else 0}, "temperature": 0}
    if m.startswith(("gemini-2", "gemini-1")):
        return {"temperature": 0}
    if m.startswith("gemini-"):  # Gemini 3 and later: thinking levels; temperature is ignored and later refused
        return {"thinking_config": {"thinking_level": "low" if "pro" in m else "minimal"}}
    return {}


def classify(status: int | None, message: str) -> str:
    if status in (429, 402):
        return "spend_limit"
    if status in (500, 503):
        return "server"
    if status is not None and status >= 500:
        return "unreachable"
    return "refused"


class GoogleGemini:
    """The live adapter: `google-genai`'s async client, one short-lived client per call (Vercel keeps nothing)."""

    def __init__(self, key: str) -> None:
        self._key = key

    async def generate(self, *, model: str, system: str, user: str, schema: dict, max_tokens: int, seconds: float) -> GeminiAnswer:
        import time

        import httpx
        from google import genai
        from google.genai import errors, types

        extra = thinking_and_temperature(model)
        config = types.GenerateContentConfig(
            system_instruction=system,
            response_mime_type="application/json",
            response_json_schema=schema,
            max_output_tokens=max_tokens,
            **({"temperature": extra["temperature"]} if "temperature" in extra else {}),
            **({"thinking_config": types.ThinkingConfig(**extra["thinking_config"])} if "thinking_config" in extra else {}),
        )
        client = genai.Client(api_key=self._key, http_options=types.HttpOptions(timeout=int(seconds * 1000)))
        started = time.monotonic()
        try:
            r = await asyncio.wait_for(client.aio.models.generate_content(model=model, contents=user, config=config), seconds + 2)
        except errors.APIError as exc:
            status = int(exc.code) if isinstance(exc.code, int) else None
            text = f"{exc.status or ''} {exc.message or ''}".strip()[:300]
            raise GeminiError(classify(status, text), text or f"Gemini answered {status}", status) from exc
        except (TimeoutError, httpx.TimeoutException) as exc:
            raise GeminiError("unreachable", f"No answer within {seconds:.0f} seconds") from exc
        except httpx.HTTPError as exc:
            raise GeminiError("unreachable", f"Couldn't reach Gemini ({type(exc).__name__})") from exc
        finally:
            closer = getattr(client.aio, "aclose", None)
            if closer:
                with contextlib.suppress(Exception):  # closing never decides the answer
                    await closer()
        u = r.usage_metadata
        finish = ""
        if r.candidates:
            fr = r.candidates[0].finish_reason
            finish = str(getattr(fr, "value", fr) or "")
        text = r.text or ""
        answer = GeminiAnswer(
            text=text,
            finish=finish,
            model=model,
            input_tokens=int(getattr(u, "prompt_token_count", 0) or 0),
            output_tokens=int(getattr(u, "candidates_token_count", 0) or 0),
            thinking_tokens=int(getattr(u, "thoughts_token_count", 0) or 0),
            seconds=round(time.monotonic() - started, 2),
        )
        try:
            answer.data = json.loads(text) if text else None
        except ValueError:
            answer.data = None  # a batch cut off by the token limit is salvaged by the caller
        return answer
