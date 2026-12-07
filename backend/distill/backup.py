"""Studio AI first, Gemini when it doesn't answer (US-15, added CR-0013).

- Studio AI is called exactly as before (`StudioAICurator`, `StudioAIDetailer`, the shared `studio_ai.py` unchanged).
  Before a call, Distill checks it with a 5-second connection check, at most once a minute while it answers (AC-15.1).
  When no Studio AI server answers (connection error, timeout, 5xx: `AIUnavailable`), Studio AI is skipped for 5 minutes
  on every server instance, then tried again on its own. A bad Studio AI answer (`AIError`) is handled as before.
- Gemini then answers feed cards (one call for a whole refresh, AC-15.6) and detailed summaries (AC-15.7), within the
  spend rules (AC-15.8): the admin's switch and daily limit, a 15-minute pause after 429 or 402 (no retry), one retry
  after 2 seconds on 500 or 503, at most 3 requests at once, and the token use of every call logged and counted.
- When neither answers, `studio_ai.AIUnavailable` is raised, so readers get today's headline-only cards (AC-15.4).

Without `GEMINI_API_KEY` the live curator and detailer are the plain Studio AI ones, exactly as in v0.9.0.
"""

from __future__ import annotations

import asyncio
import contextlib
import hashlib
import json
import logging
import time
import weakref
from collections.abc import Awaitable, Callable, Sequence
from datetime import UTC, datetime, timedelta
from typing import Any

from . import ai_control, gemini, prompts, studio_ai
from .ai_control import AiControl, ControlUnavailable
from .curator import Curator, StudioAICurator
from .detail import Detailer, StudioAIDetailer
from .models import Article

log = logging.getLogger("distill.backup")

STUDIO_CHECK_SECONDS = 5.0  # AC-15.1: Distill's own short check; the shared kit's defaults stay as they are
STUDIO_OK_SECONDS = 60.0  # a check that passed is trusted this long
STUDIO_SKIP_SECONDS = 300.0  # AC-15.1: after Studio AI fails, go straight to Gemini for 5 minutes
PAUSE_SECONDS = 15 * 60  # AC-15.8: after 429 RESOURCE_EXHAUSTED or 402
RETRY_AFTER_SECONDS = 2.0  # AC-15.8: one retry on 500 or 503
MAX_AT_ONCE = 3  # AC-15.5
MAX_TOKENS_ONE = 600  # AC-15.5
MAX_TOKENS_BATCH = 2500
MAX_TOKENS_DETAIL = 1200
DETAIL_TEXT_LIMIT = 8000  # AC-15.7: Studio AI still gets 12,000 characters
DETAIL_CACHE_SECONDS = 36 * 3600  # AC-15.7: 24 to 48 hours
CURATE_CACHE_SECONDS = 24 * 3600
GEMINI_SECONDS = 30.0  # one Gemini call
FUNCTION_SECONDS = 112.0  # stay inside the function's 120-second limit
MIN_SECONDS_FOR_GEMINI = 12.0

Clock = Callable[[], datetime]

# Per server: when Studio AI last passed the check, and until when it is skipped (also kept in the database).
_studio_ok_at = 0.0
_studio_skip_until = 0.0
_sems: weakref.WeakKeyDictionary = weakref.WeakKeyDictionary()


def reset() -> None:
    """Forget this server's Studio AI check (tests)."""
    global _studio_ok_at, _studio_skip_until
    _studio_ok_at = 0.0
    _studio_skip_until = 0.0
    ai_control.forget_cache()
    from . import ai_test  # the test buttons' 10-second limit (US-16)

    ai_test.reset()


def _semaphore() -> asyncio.Semaphore:
    loop = asyncio.get_running_loop()
    sem = _sems.get(loop)
    if sem is None:
        sem = _sems[loop] = asyncio.Semaphore(MAX_AT_ONCE)
    return sem


async def studio_check() -> bool:
    """AC-15.1: does any Studio AI server answer within 5 seconds? (The shared kit's own waits are unchanged.)"""
    s = await studio_ai.status(quick=True, timeout=STUDIO_CHECK_SECONDS)
    return bool(s.get("online"))


def _offline(why: str) -> studio_ai.AIUnavailable:
    return studio_ai.AIUnavailable(code="ai_unavailable", tried=[why])


class Backup:
    """When to skip Studio AI, and calling Gemini within the founder's limits."""

    def __init__(
        self,
        control: AiControl,
        backend: gemini.GeminiBackend | None,
        *,
        check: Callable[[], Awaitable[bool]] = studio_check,
        clock: Clock | None = None,
        sleep: Callable[[float], Awaitable[Any]] = asyncio.sleep,
        started: float | None = None,
    ) -> None:
        self.control = control
        self.backend = backend
        self.check = check
        self.clock = clock or (lambda: datetime.now(UTC))
        self.sleep = sleep
        self.started = time.monotonic() if started is None else started

    # ---------- Studio AI ----------
    async def studio_usable(self) -> bool:
        global _studio_ok_at, _studio_skip_until
        mono = time.monotonic()
        if _studio_skip_until > mono:
            return False
        try:
            skip = ai_control.parse_iso((await ai_control.read(self.control, ai_control.SKIP_KEY) or {}).get("until"))
        except ControlUnavailable:
            skip = None  # the safe side for Studio AI: try it
        now = self.clock()
        if skip and skip > now:
            _studio_skip_until = mono + (skip - now).total_seconds()
            return False
        if mono - _studio_ok_at < STUDIO_OK_SECONDS and _studio_ok_at:
            return True
        try:
            ok = await self.check()
        except Exception:
            log.exception("Studio AI check failed")
            ok = False
        if ok:
            _studio_ok_at = time.monotonic()
            return True
        await self.studio_failed("no answer to the 5-second check")
        return False

    async def studio_failed(self, why: str) -> None:
        global _studio_ok_at, _studio_skip_until
        _studio_ok_at = 0.0
        _studio_skip_until = time.monotonic() + STUDIO_SKIP_SECONDS
        until = self.clock() + timedelta(seconds=STUDIO_SKIP_SECONDS)
        log.warning("Studio AI didn't answer (%s): Gemini stands in until %s", why, ai_control.iso(until))
        with contextlib.suppress(ControlUnavailable):
            await ai_control.write(self.control, ai_control.SKIP_KEY, {"until": ai_control.iso(until), "why": why})

    # ---------- Gemini ----------
    def possible(self) -> bool:
        return self.backend is not None

    async def gemini_ready(self, purpose: str = "feed") -> tuple[bool, str]:
        """Whether Gemini may answer now, and if not, why (for the status check, the admin screen and, with purpose
        "portfolio", the portfolio page: AC-18.17)."""
        if self.backend is None:
            return False, "no_key"
        try:
            s = await ai_control.settings(self.control)
            if not (s.portfolio_on if purpose == "portfolio" else s.backup_on):
                return False, "switched_off"
            pause = await ai_control.read(self.control, ai_control.PAUSE_KEY)
            until = ai_control.parse_iso((pause or {}).get("until"))
            if until and until > self.clock():
                return False, "paused"
            if s.daily_limit <= 0:
                return False, "daily_limit"
            used = await self.control.usage(ai_control.today_ist(self.clock()))
            if used.requests >= s.daily_limit:
                return False, "daily_limit"
        except ControlUnavailable:
            return False, "settings_unreadable"
        return True, ""

    def seconds_left(self) -> float:
        return FUNCTION_SECONDS - (time.monotonic() - self.started)

    async def ask(
        self, *, system: str, user: str, schema: dict, max_tokens: int, purpose: str = "feed", seconds: float | None = None
    ) -> gemini.GeminiAnswer:
        """One Gemini answer within the limits, or `AIUnavailable` (readers get headline-only cards).
        `purpose` "portfolio" (AC-18.16, added CR-0016) uses the portfolio switch and model instead of the feed's backup
        switch and model; the daily limit, pause, retry, 3-at-once limit and token counts are the same."""
        if self.backend is None:
            raise _offline("gemini: no key")
        try:
            s = await ai_control.settings(self.control)
            if purpose == "portfolio":
                if not s.portfolio_on:
                    raise _offline("gemini: switched off")
                s = s.model_copy(update={"model": s.portfolio_model})
            elif not s.backup_on:
                raise _offline("gemini: switched off")
            pause = await ai_control.read(self.control, ai_control.PAUSE_KEY)
            until = ai_control.parse_iso((pause or {}).get("until"))
            if until and until > self.clock():
                raise _offline("gemini: paused")
        except ControlUnavailable as exc:
            log.info("AI settings unreadable: Gemini not used (%s)", exc)
            raise _offline("gemini: settings unreadable") from exc
        day = ai_control.today_ist(self.clock())
        retried = False
        while True:
            left = self.seconds_left()
            if left < MIN_SECONDS_FOR_GEMINI:
                raise _offline("gemini: no time left")
            try:
                if not await self.control.reserve(day, s.daily_limit):
                    log.info("Gemini daily limit of %d requests reached", s.daily_limit)
                    raise _offline("gemini: daily limit")
            except ControlUnavailable as exc:
                raise _offline("gemini: settings unreadable") from exc
            try:
                async with _semaphore():
                    answer = await self.backend.generate(
                        model=s.model, system=system, user=user, schema=schema, max_tokens=max_tokens,
                        seconds=min(seconds or GEMINI_SECONDS, left - 4),
                    )  # fmt: skip
            except gemini.GeminiError as exc:
                if exc.kind == "spend_limit":
                    await self._pause(exc)
                    raise _offline("gemini: spend limit") from exc
                if exc.kind == "server" and not retried:
                    retried = True
                    log.warning("Gemini answered %s: one retry in %.0f s", exc.status, RETRY_AFTER_SECONDS)
                    await self.sleep(RETRY_AFTER_SECONDS)
                    continue
                await self._error(exc.message if exc.status is None else f"{exc.status}: {exc.message}")
                raise _offline(f"gemini: {exc.kind}") from exc
            log.info(
                "Gemini %s: %d input, %d output, %d thinking tokens in %.1f s (%s)",
                answer.model or s.model,
                answer.input_tokens,
                answer.output_tokens,
                answer.thinking_tokens,
                answer.seconds,
                answer.finish or "no finish reason",
            )
            await self._used(day, answer)
            return answer

    async def _pause(self, exc: gemini.GeminiError) -> None:
        now = self.clock()
        until = now + timedelta(seconds=PAUSE_SECONDS)
        what = (
            "429 RESOURCE_EXHAUSTED: the Gemini project's quota or spend cap is used up"
            if exc.status != 402
            else "402: Gemini needs payment"
        )
        reason = f"{what} ({exc.message[:160]})" if exc.message else what
        log.warning("Gemini paused until %s: %s", ai_control.iso(until), reason)
        with contextlib.suppress(ControlUnavailable):
            await ai_control.write(
                self.control, ai_control.PAUSE_KEY, {"until": ai_control.iso(until), "reason": reason, "at": ai_control.iso(now)}
            )
        await self._error(reason)

    async def _error(self, text: str) -> None:
        log.warning("Gemini failed: %s", text[:200])
        try:
            current = await self.control.load(ai_control.STATUS_KEY) or {}
            await ai_control.write(
                self.control, ai_control.STATUS_KEY, {**current, "last_error": text[:300], "last_error_at": ai_control.iso(self.clock())}
            )
        except ControlUnavailable:
            pass

    async def _used(self, day, answer: gemini.GeminiAnswer) -> None:
        try:
            await self.control.add_usage(
                day, input_tokens=answer.input_tokens, output_tokens=answer.output_tokens, thinking_tokens=answer.thinking_tokens
            )
            current = await self.control.load(ai_control.STATUS_KEY) or {}
            await ai_control.write(self.control, ai_control.STATUS_KEY, {**current, "last_ok_at": ai_control.iso(self.clock())})
        except ControlUnavailable:
            pass

    async def count_stories(self, n: int) -> None:
        if n <= 0:
            return
        with contextlib.suppress(ControlUnavailable):
            await self.control.add_usage(ai_control.today_ist(self.clock()), stories=n)

    # ---------- cache ----------
    async def cache_get(self, key: str) -> dict | None:
        try:
            return await self.control.cache_get(key, self.clock())
        except ControlUnavailable:
            return None

    async def cache_put(self, key: str, kind: str, value: dict, seconds: float) -> None:
        with contextlib.suppress(ControlUnavailable):
            await self.control.cache_put(key, kind, value, self.clock() + timedelta(seconds=seconds))


def _hash(*parts: str) -> str:
    return hashlib.sha256("\n".join(parts).encode()).hexdigest()[:40]


def detail_key(url: str) -> str:
    return "detail:" + _hash(url.strip())


def curate_key(url: str, sections: Sequence[str], keywords: Sequence[str]) -> str:
    """AC-15.7: a curation is shared only between readers with exactly the same sections and keywords."""
    return "curate:" + _hash(url.strip(), "|".join(sorted(sections)), "|".join(sorted(k.lower() for k in keywords)))


def stories_from(answer: gemini.GeminiAnswer) -> list[dict]:
    """The stories in a batch answer, including the complete ones before a cut-off (token limit) (AC-15.6)."""
    data = answer.data
    if isinstance(data, dict) and isinstance(data.get("stories"), list):
        return [s for s in data["stories"] if isinstance(s, dict)]
    text = answer.text or ""
    start = text.find("[", max(text.find('"stories"'), 0))
    if start < 0:
        return []
    decoder = json.JSONDecoder()
    out: list[dict] = []
    i = start + 1
    while i < len(text):
        while i < len(text) and text[i] in " \t\r\n,":
            i += 1
        if i >= len(text) or text[i] != "{":
            break
        try:
            item, i = decoder.raw_decode(text, i)
        except ValueError:
            break  # the cut-off story is dropped; the others stay
        if isinstance(item, dict):
            out.append(item)
    return out


class RoutedCurator:
    """The feed's curator: Studio AI first, then Gemini (AC-15.1, AC-15.2)."""

    def __init__(self, studio: Curator | None, backup: Backup) -> None:
        self.studio = studio
        self.backup = backup

    async def judge(self, article: Article, sections: Sequence[str], keywords: Sequence[str]) -> dict[str, Any]:
        if self.studio is not None and await self.backup.studio_usable():
            try:
                raw = await self.studio.judge(article, sections, keywords)
            except studio_ai.AIUnavailable:
                await self.backup.studio_failed("no answer")
            else:
                return {**raw, "_by": "studio"} if isinstance(raw, dict) else raw  # AIError goes up as before
        return await self._gemini_one(article, sections, keywords)

    async def _gemini_one(self, article: Article, sections: Sequence[str], keywords: Sequence[str]) -> dict[str, Any]:
        key = curate_key(article.url, sections, keywords)
        if hit := await self.backup.cache_get(key):
            return {**hit, "_by": "gemini"}
        answer = await self.backup.ask(
            system=prompts.GEMINI_SYSTEM,
            user=prompts.user_message(article, sections, keywords),
            schema=prompts.GEMINI_SCHEMA,
            max_tokens=MAX_TOKENS_ONE,
        )
        if not isinstance(answer.data, dict):
            raise studio_ai.AIError("The backup AI's answer wasn't JSON.", code="ai_bad_answer")
        raw = prompts.unflatten(answer.data)
        await self.backup.cache_put(key, "curate", raw, CURATE_CACHE_SECONDS)
        await self.backup.count_stories(1)
        return {**raw, "_by": "gemini"}

    async def judge_batch(
        self, articles: Sequence[Article], sections: Sequence[str], keywords: Sequence[str]
    ) -> tuple[str, dict[str, dict]]:
        """AC-15.6: ("studio", {}) while Studio AI answers (the app curates story by story, as before); otherwise
        ("gemini", answers by article id) from one Gemini call, or ("offline" | "error", {})."""
        if self.studio is not None and await self.backup.studio_usable():
            return "studio", {}
        answers: dict[str, dict] = {}
        todo: list[Article] = []
        for a in articles:
            if hit := await self.backup.cache_get(curate_key(a.url, sections, keywords)):
                answers[a.id] = hit
            else:
                todo.append(a)
        if todo:
            try:
                answer = await self.backup.ask(
                    system=prompts.GEMINI_BATCH_SYSTEM,
                    user=prompts.batch_message(todo, sections, keywords),
                    schema=prompts.GEMINI_BATCH_SCHEMA,
                    max_tokens=MAX_TOKENS_BATCH,
                )
            except studio_ai.AIUnavailable:
                return ("gemini", answers) if answers else ("offline", {})
            stories = stories_from(answer)
            if not stories and not answers:
                log.info("Gemini batch answer had no usable stories (%s)", answer.finish)
                return "error", {}
            by_number = {str(i): a for i, a in enumerate(todo, 1)}
            fresh = 0
            for s in stories:
                a = by_number.pop(str(s.get("id", "")).strip(), None)  # each id once; unknown ids are ignored
                if a is None:
                    continue
                raw = prompts.unflatten(s)
                answers[a.id] = raw
                fresh += 1
                if "summary" in s:  # a full answer (not just "below 0.5") is worth keeping for the next reader
                    await self.backup.cache_put(curate_key(a.url, sections, keywords), "curate", raw, CURATE_CACHE_SECONDS)
            if by_number:
                log.info("Gemini batch left out %d of %d stories: headline-only cards", len(by_number), len(todo))
            await self.backup.count_stories(fresh)
        return "gemini", answers


class RoutedDetailer:
    """Detailed summaries: Studio AI first (12,000 characters, as before), then Gemini (8,000), with the cache (AC-15.7)."""

    def __init__(self, studio: Detailer | None, backup: Backup) -> None:
        self.studio = studio
        self.backup = backup

    async def write(self, title: str, source_name: str, text: str) -> dict[str, Any]:
        return await self.write_for("", title, source_name, text)

    async def cached_when_backup(self, url: str) -> dict | None:
        """A detailed summary already made for this address, used only while Studio AI isn't answering."""
        if self.studio is not None and await self.backup.studio_usable():
            return None
        return await self.backup.cache_get(detail_key(url)) if url else None

    async def write_for(self, url: str, title: str, source_name: str, text: str) -> dict[str, Any]:
        if self.studio is not None and await self.backup.studio_usable():
            try:
                raw = await self.studio.write(title, source_name, text)
            except studio_ai.AIUnavailable:
                await self.backup.studio_failed("no answer")
            else:
                return {**raw, "_by": "studio"} if isinstance(raw, dict) else raw
        if url and (hit := await self.backup.cache_get(detail_key(url))):
            return {**hit, "_by": "cache"}
        answer = await self.backup.ask(
            system=prompts.DETAIL_SYSTEM,
            user=prompts.detail_message(title, source_name, text[:DETAIL_TEXT_LIMIT]),
            schema=prompts.DETAIL_SCHEMA,
            max_tokens=MAX_TOKENS_DETAIL,
        )
        if not isinstance(answer.data, dict):
            raise studio_ai.AIError("The backup AI's answer wasn't JSON.", code="ai_bad_answer")
        return {**answer.data, "_by": "gemini"}

    async def remember(self, url: str, summary: str, points: list[str]) -> None:
        """Keep a finished detailed summary (from either AI) for 36 hours, for the next reader of the same story."""
        if url:
            await self.backup.cache_put(detail_key(url), "detail", {"summary": summary, "points": points}, DETAIL_CACHE_SECONDS)


def live_backup() -> Backup:
    key = gemini.api_key()
    return Backup(ai_control.live_control(), gemini.GoogleGemini(key) if key else None)


def live_curator() -> Curator | None:
    """Without GEMINI_API_KEY: the plain Studio AI curator, exactly as v0.9.0 (or None when no AI is set up)."""
    studio = StudioAICurator() if studio_ai.configured() else None
    b = live_backup()
    if not b.possible():
        return studio
    return RoutedCurator(studio, b)


def live_detailer() -> Detailer | None:
    studio = StudioAIDetailer() if studio_ai.configured() else None
    b = live_backup()
    if not b.possible():
        return studio
    return RoutedDetailer(studio, b)
