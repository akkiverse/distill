"""The AI settings screen's "Test connection" buttons (US-16, added CR-0014).

Each test sends one tiny request (a one-word answer, a few tokens) and says OK with how long it took, or why it failed
in plain words. The tests stand apart from the feed's AI routing:

- Studio AI: one short `studio_ai.chat` call; a failure doesn't start the 5-minute skip, a success doesn't end it.
- Gemini: works with the backup switch off and during a pause, uses the model saved on the screen, doesn't count towards
  the daily request limit and never starts the 15-minute pause; its tokens are added to today's counts (AC-16.3).
- At most one test every 10 seconds per button (AC-16.5), kept in this server's memory and in the account database.
- The key is never put in a result or a log line (AC-16.6).
"""

from __future__ import annotations

import contextlib
import logging
import time
from collections.abc import Awaitable, Callable
from datetime import datetime
from typing import Literal

from pydantic import BaseModel

from . import ai_control, gemini, studio_ai
from .ai_control import ControlUnavailable

log = logging.getLogger("distill.ai_test")

Target = Literal["studio", "gemini"]
RATE_SECONDS = 10.0  # AC-16.5
LAST_KEY = "ai_test_last"
STUDIO_SECONDS = 20.0  # long enough for a first Tailscale handshake (5 to 11 s) plus a one-word answer
GEMINI_SECONDS = 20.0
STUDIO_MAX_TOKENS = 8
GEMINI_MAX_TOKENS = 32  # Gemini 3 counts any thinking in the output limit; "minimal" rarely thinks
SYSTEM = "You are a connection check. Answer with one word only."
USER = "Reply with the single word OK."
SCHEMA = {"type": "object", "properties": {"word": {"type": "string"}}, "required": ["word"]}
MODELS_DOCS = "https://ai.google.dev/gemini-api/docs/models"

_last: dict[str, datetime] = {}  # per server: when each button last ran a test


def reset() -> None:
    """Forget this server's test times (tests)."""
    _last.clear()


class AiTestResult(BaseModel):
    target: Target
    ok: bool
    reason: str  # ok | not_set_up | no_key | key_refused | model_not_found | spend_limit | no_answer | refused
    message: str
    seconds: float | None = None
    model: str = ""
    tested_at: str


class TooSoon(Exception):
    def __init__(self, wait: float) -> None:
        super().__init__(f"wait {wait:.0f} s")
        self.wait = wait


async def claim(control: ai_control.AiControl, target: Target, now: datetime) -> None:
    """AC-16.5: allow a test only if this button hasn't run one in the last 10 seconds (raises TooSoon)."""
    times = [_last.get(target)]
    stored: dict = {}
    try:
        stored = await control.load(LAST_KEY) or {}
        times.append(ai_control.parse_iso(stored.get(target)))
    except ControlUnavailable:
        pass  # this server's memory still keeps the limit
    latest = max((t for t in times if t is not None), default=None)
    if latest is not None:
        since = (now - latest).total_seconds()
        if 0 <= since < RATE_SECONDS:
            raise TooSoon(RATE_SECONDS - since)
    _last[target] = now
    with contextlib.suppress(ControlUnavailable):
        await control.save(LAST_KEY, {**stored, target: ai_control.iso(now)})


def _clean(text: str, secret: str) -> str:
    """Never let the key into a message, however an error was worded."""
    text = " ".join(str(text or "").split())[:200]
    return text.replace(secret, "[key]") if secret else text


def _result(
    target: Target, ok: bool, reason: str, message: str, now: datetime, seconds: float | None = None, model: str = ""
) -> AiTestResult:
    took = round(seconds, 2) if seconds is not None else None
    return AiTestResult(target=target, ok=ok, reason=reason, message=message, seconds=took, model=model, tested_at=ai_control.iso(now))


async def studio_ping() -> studio_ai.Reply:
    """One tiny Studio AI request: the everyday model, no thinking, a one-word answer."""
    return await studio_ai.chat(
        [{"role": "system", "content": SYSTEM}, {"role": "user", "content": USER}],
        think=False,
        temperature=0,
        max_tokens=STUDIO_MAX_TOKENS,
        timeout=STUDIO_SECONDS,
    )


async def check_studio(now: datetime, ping: Callable[[], Awaitable[studio_ai.Reply]] | None = None) -> AiTestResult:
    """AC-16.2: Studio AI answers (OK and how long) or why not. Doesn't touch the 5-minute skip."""
    if not studio_ai.configured():
        return _result("studio", False, "not_set_up", "Not set up: add AI_ENDPOINTS (and AI_GATEWAY_KEY) to Distill in Vercel.", now)
    started = time.monotonic()
    try:
        reply = await (ping or studio_ping)()
    except studio_ai.AIUnavailable as exc:
        if exc.code == "ai_not_configured":
            return _result("studio", False, "not_set_up", "Not set up: add AI_ENDPOINTS (and AI_GATEWAY_KEY) to Distill in Vercel.", now)
        took = time.monotonic() - started
        msg = f"No answer after {took:.0f} s: the AI computer is off, asleep or can't be reached. Check it's awake and the AI is on."
        log.info("Studio AI test: no answer (%s)", ", ".join(exc.tried) or "no server")
        return _result("studio", False, "no_answer", msg, now, took)
    except studio_ai.AIError as exc:
        took = time.monotonic() - started
        if exc.code == "ai_misconfigured":
            msg = "Key refused: the AI server didn't accept AI_GATEWAY_KEY. Check it matches the key on the AI server."
            return _result("studio", False, "key_refused", msg, now, took)
        return _result("studio", False, "refused", f"The AI server refused the request: {_clean(exc.message, '')}", now, took)
    except Exception as exc:  # a test never breaks the screen
        log.warning("Studio AI test failed: %s", type(exc).__name__)
        return _result("studio", False, "no_answer", "No answer: the test couldn't reach the AI server.", now, time.monotonic() - started)
    took = time.monotonic() - started
    log.info("Studio AI test: OK from %s in %.1f s", reply.model, took)
    return _result("studio", True, "ok", f"OK: {reply.model} answered in {took:.1f} s.", now, took, reply.model)


def gemini_failure(exc: gemini.GeminiError, model: str, secret: str) -> tuple[str, str]:
    """AC-16.2, AC-16.4: a Gemini error in plain words."""
    detail = _clean(exc.message, secret)
    low = detail.lower()
    if exc.status in (429, 402) or exc.kind == "spend_limit":
        return "spend_limit", (
            f"Spend cap or quota reached: Google answered {exc.status or 429} and refused the request. "
            "Check the Gemini project's limits and billing in Google AI Studio. (This test doesn't pause Gemini.)"
        )
    if exc.status == 404 or "not found" in low or "not_found" in low or "is not supported" in low:
        return "model_not_found", (
            f"Model name not found: Google doesn't know \"{model}\". Check the model code in Google's docs ({MODELS_DOCS}), "
            "then save it here."
        )
    if exc.status in (401, 403) or "api key" in low or "api_key" in low or "permission" in low:
        return "key_refused", "Key refused: Google didn't accept GEMINI_API_KEY. Check the key in Vercel (distill project, Production)."
    if exc.kind in ("unreachable", "server"):
        return "no_answer", f"No answer from Gemini: {detail or 'it did not reply in time'}. Try again in a minute."
    return "refused", f"Gemini refused the request ({exc.status or 'error'}): {detail}"


async def check_gemini(backup, now: datetime) -> AiTestResult:
    """AC-16.2 to AC-16.4: one tiny Gemini request with the saved model, outside the switch, pause and daily limit."""
    secret = gemini.api_key()
    if backup.backend is None or not secret:
        return _result("gemini", False, "no_key", "Key missing: add GEMINI_API_KEY in Vercel (distill project, Production).", now)
    try:
        model = (await ai_control.settings(backup.control)).model
    except ControlUnavailable:
        model = ai_control.DEFAULT_MODEL
    from .backup import _semaphore  # the same 3-at-once limit as every Gemini call (AC-15.5)

    started = time.monotonic()
    try:
        async with _semaphore():
            answer = await backup.backend.generate(
                model=model, system=SYSTEM, user=USER, schema=SCHEMA, max_tokens=GEMINI_MAX_TOKENS, seconds=GEMINI_SECONDS
            )
    except gemini.GeminiError as exc:
        took = time.monotonic() - started
        reason, msg = gemini_failure(exc, model, secret)
        log.info("Gemini test (%s): %s", model, reason)
        return _result("gemini", False, reason, msg, now, took, model)
    except Exception as exc:  # a test never breaks the screen
        log.warning("Gemini test failed: %s", type(exc).__name__)
        return _result("gemini", False, "no_answer", "No answer: the test couldn't reach Gemini.", now, time.monotonic() - started, model)
    took = time.monotonic() - started
    log.info(
        "Gemini test %s: OK in %.1f s, %d input, %d output, %d thinking tokens",
        model, took, answer.input_tokens, answer.output_tokens, answer.thinking_tokens,
    )  # fmt: skip
    with contextlib.suppress(ControlUnavailable):  # AC-16.3: tokens count today; requests and stories don't
        await backup.control.add_usage(
            ai_control.today_ist(now),
            input_tokens=answer.input_tokens,
            output_tokens=answer.output_tokens,
            thinking_tokens=answer.thinking_tokens,
        )
    return _result("gemini", True, "ok", f"OK: {model} answered in {took:.1f} s.", now, took, model)
