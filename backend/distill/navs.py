"""Mutual fund prices (NAVs) from AMFI's free daily file (US-18, added CR-0016), behind the `NavSource` adapter.

AMFI publishes every scheme's latest NAV once a day at https://portal.amfiindia.com/spages/NAVAll.txt (no key, no
cost). Since December 2026 lines have 8 columns,
`Scheme Code;ISIN Div Payout/ ISIN Growth;ISIN Div Reinvestment;Scheme Name;Plan;Option;Net Asset Value;Date`; before,
there were 6 (no Plan and Option). Both are read (CR-0018): the NAV and the date are always the last two columns.
Distill reads the file only when the portfolio page asks for funds it doesn't already have, keeps just those funds'
NAVs for 6 hours in the account database's cache (no personal data: ISINs and public prices), and in this server's
memory for an hour. When the file can't be read, the page shows the statement's values with their date (AC-18.10).
Tests use `FakeNavs`; nothing here is called from tests against AMFI.
"""

from __future__ import annotations

import contextlib
import hashlib
import logging
import time
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from typing import Protocol

from . import ai_control
from .portfolio import Price

log = logging.getLogger("distill.navs")

AMFI_URL = "https://portal.amfiindia.com/spages/NAVAll.txt"
FETCH_SECONDS = 20.0
CACHE_SECONDS = 6 * 3600
MEMORY_SECONDS = 3600.0


class NavsUnavailable(Exception):
    """AMFI's file couldn't be read."""


class NavSource(Protocol):
    async def navs(self, isins: Sequence[str]) -> dict[str, Price]: ...


def parse_nav_file(text: str, wanted: set[str] | None = None) -> dict[str, Price]:
    """ISIN -> (NAV, day) from AMFI's NAVAll.txt; lines that aren't scheme rows (headings, blank lines) are skipped."""
    from dateutil import parser as dparser

    out: dict[str, Price] = {}
    for line in text.splitlines():
        parts = line.split(";")
        if len(parts) < 6 or not parts[0].strip().isdigit():
            continue
        isins = [p.strip() for p in parts[1:3] if p.strip() and p.strip() not in ("-", "")]
        if wanted is not None and not any(i in wanted for i in isins):
            continue
        try:
            # CR-0018: the last two columns in the old 6-column and the new 8-column layout alike
            nav = float(parts[-2].strip().replace(",", ""))
            day = dparser.parse(parts[-1].strip(), dayfirst=True).date().isoformat()
        except (ValueError, OverflowError):
            continue
        if nav <= 0:
            continue
        for i in isins:
            if len(i) == 12 and (wanted is None or i in wanted):
                out[i] = Price(value=nav, day=day)
    return out


class AmfiNavs:
    """The live source: one download, then the founder's funds only, cached."""

    def __init__(self, control: ai_control.AiControl | None = None, url: str = AMFI_URL, transport=None) -> None:
        self.control = control
        self.url = url
        self.transport = transport  # tests: httpx.MockTransport

    async def navs(self, isins: Sequence[str]) -> dict[str, Price]:
        wanted = sorted({i for i in isins if i})
        if not wanted:
            return {}
        key = "amfi:" + hashlib.sha256(",".join(wanted).encode()).hexdigest()[:40]
        hit = _memory.get(key)
        if hit and time.monotonic() - hit[0] < MEMORY_SECONDS:
            return dict(hit[1])
        if self.control is not None:
            try:
                cached = await self.control.cache_get(key, datetime.now(UTC))
            except ai_control.ControlUnavailable:
                cached = None
            if cached:
                got = {k: Price.model_validate(v) for k, v in cached.items()}
                _memory[key] = (time.monotonic(), got)
                return got
        import httpx

        try:
            async with httpx.AsyncClient(timeout=FETCH_SECONDS, follow_redirects=True, transport=self.transport) as client:
                r = await client.get(self.url, headers={"User-Agent": "Distill (personal portfolio page)"})
                r.raise_for_status()
                text = r.text
        except httpx.HTTPError as exc:
            log.info("AMFI NAV file not read: %s", type(exc).__name__)
            raise NavsUnavailable(type(exc).__name__) from exc
        got = parse_nav_file(text, set(wanted))
        if not got and parse_nav_file(text) == {}:
            # CR-0018: a file with no readable line at all means AMFI changed its layout: say so on the page
            log.warning("AMFI NAV file had no readable lines (%d characters)", len(text))
            raise NavsUnavailable("unreadable")
        _memory[key] = (time.monotonic(), got)
        if self.control is not None and got:
            with contextlib.suppress(ai_control.ControlUnavailable):
                await self.control.cache_put(
                    key, "nav", {k: v.model_dump() for k, v in got.items()}, datetime.now(UTC) + timedelta(seconds=CACHE_SECONDS)
                )
        return got


class FakeNavs:
    """Tests: fixed NAVs, or `fail` to act like AMFI can't be reached."""

    def __init__(self, navs: dict[str, Price] | None = None, fail: bool = False) -> None:
        self.data = dict(navs or {})
        self.fail = fail
        self.calls: list[list[str]] = []

    async def navs(self, isins: Sequence[str]) -> dict[str, Price]:
        self.calls.append(list(isins))
        if self.fail:
            raise NavsUnavailable("offline")
        return {i: self.data[i] for i in isins if i in self.data}


_memory: dict[str, tuple[float, dict[str, Price]]] = {}


def forget_cache() -> None:
    _memory.clear()


def live_navs() -> NavSource:
    return AmfiNavs(ai_control.live_control())
