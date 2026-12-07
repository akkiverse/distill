"""The backup AI's settings and shared state (US-15, added CR-0013), behind the `AiControl` adapter.

Live: the account database (Neon, `DATABASE_URL`), so every server instance sees the same settings, pause, Studio AI skip
window, daily count and cache:
- `distill_settings` (the key-value table CR-0010 made): `ai_settings` (the admin's switch, model and daily limit),
  `gemini_pause` (paused after a 429 or 402), `studio_ai_skip` (Studio AI didn't answer: skip it until then),
  `gemini_status` (the last error and the last good answer, for the admin screen).
- `distill_ai_usage`: one row per day (Indian time): Gemini requests, tokens and stories. Requests are counted atomically.
- `distill_ai_cache`: detailed summaries by article address, and Gemini curation by address plus the reader's topics.
Previews, tests and local runs have no `DATABASE_URL`: the same state lives in this server's memory.

Safe side: if the database can't be read, Gemini isn't used (the daily limit couldn't be kept), and Studio AI is tried.
"""

from __future__ import annotations

import logging
import os
import re
import time
from datetime import UTC, date, datetime
from typing import Any, Protocol
from zoneinfo import ZoneInfo

from pydantic import BaseModel, Field, field_validator

from .catalog import CREATE_TABLE as CREATE_SETTINGS

log = logging.getLogger("distill.ai_control")

IST = ZoneInfo("Asia/Kolkata")
DEFAULT_MODEL = "gemini-3.5-flash-lite"  # AC-15.10: checked in Google's docs on 6 Dec 2026 (stable)
DEFAULT_DAILY_LIMIT = 200  # AC-15.8
MAX_DAILY_LIMIT = 5000
CACHE_SECONDS = 30.0  # settings, pause and skip are read from the database at most this often per server
MODEL_NAME = re.compile(r"^[a-z0-9][a-z0-9.\-]{2,63}$")

SETTINGS_KEY = "ai_settings"
PAUSE_KEY = "gemini_pause"
SKIP_KEY = "studio_ai_skip"
STATUS_KEY = "gemini_status"


def iso(dt: datetime) -> str:
    return dt.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


def parse_iso(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)


def today_ist(at: datetime | None = None) -> date:
    return (at or datetime.now(UTC)).astimezone(IST).date()


class AiSettings(BaseModel):
    backup_on: bool = True  # AC-15.9
    model: str = DEFAULT_MODEL  # AC-15.10
    daily_limit: int = Field(default=DEFAULT_DAILY_LIMIT, ge=0, le=MAX_DAILY_LIMIT)  # AC-15.8
    updated_at: str | None = None
    # AC-18.16 (added CR-0016): the portfolio check-up's own switch and model; settings saved before v0.12.0 get these.
    portfolio_on: bool = True
    portfolio_model: str = DEFAULT_MODEL

    @field_validator("model", "portfolio_model")
    @classmethod
    def _model(cls, v: str) -> str:
        v = v.strip()
        if not MODEL_NAME.match(v):
            raise ValueError("Use the model's code from Google's docs, like gemini-3.5-flash-lite (letters, digits, dots and dashes).")
        return v


class Pause(BaseModel):
    until: str
    reason: str
    at: str


class GeminiStatus(BaseModel):
    last_error: str = ""
    last_error_at: str | None = None
    last_ok_at: str | None = None


class Usage(BaseModel):
    day: str
    requests: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    thinking_tokens: int = 0
    stories: int = 0


class ControlUnavailable(Exception):
    """The account database didn't answer."""


class AiControl(Protocol):
    async def load(self, key: str) -> dict | None: ...

    async def save(self, key: str, value: dict) -> None: ...

    async def reserve(self, day: date, limit: int) -> bool:
        """Count one Gemini request for the day if the day's count is under `limit`; False when it isn't (AC-15.8)."""
        ...

    async def add_usage(
        self, day: date, *, input_tokens: int = 0, output_tokens: int = 0, thinking_tokens: int = 0, stories: int = 0
    ) -> None: ...

    async def usage(self, day: date) -> Usage: ...

    async def cache_get(self, key: str, now: datetime) -> dict | None: ...

    async def cache_put(self, key: str, kind: str, value: dict, expires_at: datetime) -> None: ...


class MemoryControl:
    """The same state in this server's memory (previews, tests and local runs)."""

    def __init__(self) -> None:
        self.rows: dict[str, dict] = {}
        self.days: dict[str, Usage] = {}
        self.cache: dict[str, tuple[datetime, dict]] = {}
        self.offline = False

    def _check(self) -> None:
        if self.offline:
            raise ControlUnavailable("offline")

    async def load(self, key: str) -> dict | None:
        self._check()
        v = self.rows.get(key)
        return dict(v) if v is not None else None

    async def save(self, key: str, value: dict) -> None:
        self._check()
        self.rows[key] = dict(value)

    def _day(self, day: date) -> Usage:
        return self.days.setdefault(day.isoformat(), Usage(day=day.isoformat()))

    async def reserve(self, day: date, limit: int) -> bool:
        self._check()
        u = self._day(day)
        if u.requests >= limit:
            return False
        u.requests += 1
        return True

    async def add_usage(
        self, day: date, *, input_tokens: int = 0, output_tokens: int = 0, thinking_tokens: int = 0, stories: int = 0
    ) -> None:
        self._check()
        u = self._day(day)
        u.input_tokens += input_tokens
        u.output_tokens += output_tokens
        u.thinking_tokens += thinking_tokens
        u.stories += stories

    async def usage(self, day: date) -> Usage:
        self._check()
        return self._day(day).model_copy()

    async def cache_get(self, key: str, now: datetime) -> dict | None:
        self._check()
        hit = self.cache.get(key)
        if not hit or hit[0] <= now:
            return None
        return dict(hit[1])

    async def cache_put(self, key: str, kind: str, value: dict, expires_at: datetime) -> None:
        self._check()
        self.cache[key] = (expires_at, dict(value))


CREATE_USAGE = """
create table if not exists distill_ai_usage (
  day             date primary key,
  requests        integer not null default 0,
  input_tokens    bigint  not null default 0,
  output_tokens   bigint  not null default 0,
  thinking_tokens bigint  not null default 0,
  stories         integer not null default 0,
  updated_at      timestamptz not null default now()
)
"""
CREATE_CACHE = """
create table if not exists distill_ai_cache (
  key        text primary key check (length(key) between 1 and 200),
  kind       text not null,
  value      jsonb not null,
  expires_at timestamptz not null
)
"""
SELECT_SETTING = "select value from distill_settings where key = %s"
UPSERT_SETTING = """
insert into distill_settings (key, value, updated_at) values (%s, %s, now())
on conflict (key) do update set value = excluded.value, updated_at = excluded.updated_at
"""
# One statement: a new day starts at 1; an existing day goes up by one only while it is under the limit.
RESERVE = """
insert into distill_ai_usage (day, requests) values (%s, 1)
on conflict (day) do update set requests = distill_ai_usage.requests + 1, updated_at = now()
where distill_ai_usage.requests < %s
returning requests
"""
ADD_USAGE = """
insert into distill_ai_usage (day, input_tokens, output_tokens, thinking_tokens, stories) values (%s, %s, %s, %s, %s)
on conflict (day) do update set
  input_tokens = distill_ai_usage.input_tokens + excluded.input_tokens,
  output_tokens = distill_ai_usage.output_tokens + excluded.output_tokens,
  thinking_tokens = distill_ai_usage.thinking_tokens + excluded.thinking_tokens,
  stories = distill_ai_usage.stories + excluded.stories,
  updated_at = now()
"""
SELECT_USAGE = "select requests, input_tokens, output_tokens, thinking_tokens, stories from distill_ai_usage where day = %s"
SELECT_CACHE = "select value from distill_ai_cache where key = %s and expires_at > %s"
UPSERT_CACHE = """
insert into distill_ai_cache (key, kind, value, expires_at) values (%s, %s, %s, %s)
on conflict (key) do update set kind = excluded.kind, value = excluded.value, expires_at = excluded.expires_at
"""
DROP_EXPIRED = "delete from distill_ai_cache where expires_at < now()"


def _json(v: Any) -> dict | None:
    import json

    if v is None:
        return None
    if isinstance(v, str | bytes):
        v = json.loads(v)
    return v if isinstance(v, dict) else None


class PostgresControl:
    """The state in the account database. A short connection per call: Vercel functions keep nothing between calls."""

    def __init__(self, url: str, connect_timeout: int = 6) -> None:
        self.url = url
        self.connect_timeout = connect_timeout
        self.tables_ready = False

    async def _run(self, work):
        try:
            import psycopg
        except ImportError as exc:
            raise ControlUnavailable("driver") from exc
        try:
            conn = await psycopg.AsyncConnection.connect(self.url, connect_timeout=self.connect_timeout, prepare_threshold=None)
            async with conn:
                if not self.tables_ready:
                    await conn.execute("select pg_advisory_xact_lock(hashtext('distill_ai_tables'))")
                    await conn.execute(CREATE_SETTINGS)
                    await conn.execute(CREATE_USAGE)
                    await conn.execute(CREATE_CACHE)
                    await conn.commit()
                    self.tables_ready = True
                out = await work(conn)
                await conn.commit()
                return out
        except psycopg.Error as exc:
            log.info("AI settings database failed: %s", type(exc).__name__)
            raise ControlUnavailable(type(exc).__name__) from exc

    async def load(self, key: str) -> dict | None:
        async def work(conn):
            row = await (await conn.execute(SELECT_SETTING, (key,))).fetchone()
            return _json(row[0]) if row else None

        return await self._run(work)

    async def save(self, key: str, value: dict) -> None:
        from psycopg.types.json import Jsonb

        async def work(conn):
            await conn.execute(UPSERT_SETTING, (key, Jsonb(value)))

        await self._run(work)

    async def reserve(self, day: date, limit: int) -> bool:
        if limit <= 0:
            return False

        async def work(conn):
            row = await (await conn.execute(RESERVE, (day, limit))).fetchone()
            return row is not None

        return await self._run(work)

    async def add_usage(
        self, day: date, *, input_tokens: int = 0, output_tokens: int = 0, thinking_tokens: int = 0, stories: int = 0
    ) -> None:
        async def work(conn):
            await conn.execute(ADD_USAGE, (day, input_tokens, output_tokens, thinking_tokens, stories))

        await self._run(work)

    async def usage(self, day: date) -> Usage:
        async def work(conn):
            row = await (await conn.execute(SELECT_USAGE, (day,))).fetchone()
            if not row:
                return Usage(day=day.isoformat())
            return Usage(
                day=day.isoformat(), requests=row[0], input_tokens=row[1], output_tokens=row[2], thinking_tokens=row[3], stories=row[4]
            )

        return await self._run(work)

    async def cache_get(self, key: str, now: datetime) -> dict | None:
        async def work(conn):
            row = await (await conn.execute(SELECT_CACHE, (key, now))).fetchone()
            return _json(row[0]) if row else None

        return await self._run(work)

    async def cache_put(self, key: str, kind: str, value: dict, expires_at: datetime) -> None:
        from psycopg.types.json import Jsonb

        async def work(conn):
            await conn.execute(UPSERT_CACHE, (key, kind, Jsonb(value), expires_at))
            await conn.execute(DROP_EXPIRED)  # the cache stays small: old entries go whenever a new one is kept

        await self._run(work)


_memory = MemoryControl()
_live: PostgresControl | None = None


def live_control() -> AiControl:
    """The account database when it is set up, otherwise this server's memory."""
    global _live
    url = os.environ.get("DATABASE_URL", "").strip()
    if url:
        if _live is None or _live.url != url:
            _live = PostgresControl(url)
        return _live
    return _memory


# ---------- reads that every AI call makes, kept for 30 seconds per server ----------
_cached: dict[tuple[int, str], tuple[float, dict | None]] = {}


def forget_cache() -> None:
    _cached.clear()


async def read(control: AiControl, key: str) -> dict | None:
    """A setting row, read from the database at most every 30 seconds per server (raises ControlUnavailable)."""
    k = (id(control), key)
    hit = _cached.get(k)
    now = time.monotonic()
    if hit and now - hit[0] < CACHE_SECONDS:
        return hit[1]
    value = await control.load(key)
    _cached[k] = (now, value)
    return value


async def write(control: AiControl, key: str, value: dict) -> None:
    await control.save(key, value)
    _cached[(id(control), key)] = (time.monotonic(), dict(value))


async def settings(control: AiControl) -> AiSettings:
    raw = await read(control, SETTINGS_KEY)
    try:
        return AiSettings.model_validate(raw or {})
    except ValueError:
        log.warning("stored AI settings unusable: using the defaults")
        return AiSettings()
