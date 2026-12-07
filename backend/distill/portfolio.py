"""My Portfolio (US-18, added CR-0016): the founder's holdings, the facts worked out from them, and where they are kept.

Only the Distill admin reaches any of this (AC-18.1). What is kept (AC-18.3): for each holding its name, ISIN, units,
cost (when the statement gives it), value, asset type, source and the statement date; manual entries; goal settings;
the latest check-up. Never the statement PDF, its password, PAN, the investor's name, address, email or mobile, folio,
demat or PRAN numbers.

Where (AC-18.18): the account database (Neon, `DATABASE_URL`), table `distill_portfolio`, one row for the admin. Never
in the device copy (`distill.v1`, `UserState`), never in a log line, never in the repo. Previews, tests and local runs
without `DATABASE_URL` keep it in this server's memory only.

Every number on the page is worked out here in Python (AC-18.8 to AC-18.11); the AI only reads them (portfolio_ai.py).
"""

from __future__ import annotations

import logging
import math
import os
import re
import uuid
from collections import defaultdict
from collections.abc import Sequence
from datetime import UTC, date, datetime
from typing import Literal, Protocol
from zoneinfo import ZoneInfo

from pydantic import BaseModel, Field, field_validator

log = logging.getLogger("distill.portfolio")

IST = ZoneInfo("Asia/Kolkata")
DATA_VERSION = 1
OLD_PRICE_DAYS = 5  # AC-18.10: a market price or fund NAV older than this says so
OLD_STATEMENT_DAYS = 35  # a statement or manual value older than this (about a month) says so
BIG_STOCK_PCT = 10.0  # AC-18.11
TOP_N = 10  # AC-18.11
MAX_MANUAL = 40

Asset = Literal["equity", "debt", "gold", "cash", "retirement"]
Kind = Literal["share", "etf", "fund", "bond", "nps", "epf", "fd", "ppf", "gold", "cash"]
ManualKind = Literal["epf", "nps", "fd", "ppf", "gold", "cash"]
Risk = Literal["low", "medium", "high"]

ASSET_NAMES: dict[str, str] = {"equity": "Equity", "debt": "Debt", "gold": "Gold", "cash": "Cash", "retirement": "Retirement"}
ASSET_ORDER = ["equity", "debt", "gold", "cash", "retirement"]
KIND_GROUPS: list[tuple[str, str, tuple[str, ...]]] = [
    ("shares", "Shares", ("share",)),
    ("etfs", "ETFs", ("etf",)),
    ("funds", "Mutual funds", ("fund",)),
    ("bonds", "Bonds", ("bond",)),
    ("retirement", "Retirement (NPS and EPF)", ("nps", "epf")),
    ("savings", "FD, PPF, gold and cash", ("fd", "ppf", "gold", "cash")),
]
MANUAL_ASSET: dict[str, str] = {"epf": "retirement", "nps": "retirement", "fd": "debt", "ppf": "debt", "gold": "gold", "cash": "cash"}
MANUAL_NAMES: dict[str, str] = {"epf": "EPF", "nps": "NPS", "fd": "Fixed deposit", "ppf": "PPF", "gold": "Gold", "cash": "Cash"}
MANUAL_SOURCE: dict[str, str] = {"epf": "EPF", "nps": "NPS", "fd": "Bank and other", "ppf": "Bank and other", "gold": "Bank and other",
                                 "cash": "Bank and other"}  # fmt: skip
SOURCE_ORDER = ["Zerodha", "Groww", "Fund houses", "NPS", "EPF", "Bank and other"]
LIQUID_WORDS = ("liquid", "overnight", "money market")


def iso(dt: datetime) -> str:
    return dt.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


def today_ist(now: datetime) -> date:
    return now.astimezone(IST).date()


def parse_day(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value[:10])
    except ValueError:
        return None


# ---------- what is kept ----------
class Holding(BaseModel):
    """One line from a statement, with nothing personal in it (AC-18.3)."""

    id: str
    name: str = Field(max_length=200)
    isin: str = Field(default="", max_length=20)
    kind: Kind
    asset: Asset
    source: str = Field(max_length=60)
    units: float
    cost: float | None = None
    value: float
    statement_date: str  # YYYY-MM-DD
    # Worked out from the ISIN (no personal data): the exchange symbol for shares, the SEBI category and plan for funds.
    symbol: str = ""
    exchange: str = ""
    category: str = ""
    plan: Literal["direct", "regular", ""] = ""


class ManualEntry(BaseModel):
    """AC-18.6: what the statement doesn't cover."""

    id: str
    kind: ManualKind
    label: str = Field(default="", max_length=60)
    value: float = Field(ge=0, le=1e11)
    as_of: str  # YYYY-MM-DD
    invested: float | None = Field(default=None, ge=0, le=1e11)
    my_monthly: float | None = Field(default=None, ge=0, le=1e8)  # EPF: my monthly contribution
    employer_monthly: float | None = Field(default=None, ge=0, le=1e8)  # EPF: my employer's

    @field_validator("as_of")
    @classmethod
    def _day(cls, v: str) -> str:
        if parse_day(v) is None:
            raise ValueError("Use a date like 2026-12-01.")
        return v[:10]


class Goals(BaseModel):
    """AC-18.12: the founder's goal settings, sent to the check-up with the numbers."""

    age: int | None = Field(default=None, ge=18, le=100)
    years_to_goal: int | None = Field(default=None, ge=0, le=60)
    risk: Risk | None = None
    monthly_expenses: float | None = Field(default=None, ge=0, le=1e8)


class Change(BaseModel):
    """AC-18.5: one line of "what changed" since the previous statement."""

    change: Literal["added", "removed", "units_changed"]
    name: str
    units_before: float | None = None
    units_after: float | None = None


class CheckPoint(BaseModel):
    text: str
    number: str
    about: str = ""


class CheckUp(BaseModel):
    """AC-18.14, AC-18.15: the latest AI check-up, with its date."""

    at: str
    model: str
    right: list[CheckPoint] = []
    attention: list[CheckPoint] = []
    suggestions: list[CheckPoint] = []
    dropped: int = 0
    statement_date: str | None = None


class Portfolio(BaseModel):
    version: int = DATA_VERSION
    holdings: list[Holding] = []
    statement_date: str | None = None
    statement_kind: str = ""  # NSDL, CDSL, CAMS or KFINTECH
    uploaded_at: str | None = None
    changes: list[Change] = []
    manual: list[ManualEntry] = []
    goals: Goals = Goals()
    checkup: CheckUp | None = None
    checkup_stale: bool = False  # AC-18.15: a newer statement came after the check-up
    updated_at: str | None = None


def new_id(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:10]}"


# ---------- AC-18.5: a newer statement replaces the older one ----------
def changes_between(before: Sequence[Holding], after: Sequence[Holding]) -> list[Change]:
    old = {h.id: h for h in before}
    new = {h.id: h for h in after}
    out: list[Change] = []
    for k, h in new.items():
        if k not in old:
            out.append(Change(change="added", name=h.name, units_after=h.units))
        elif not math.isclose(old[k].units, h.units, rel_tol=1e-9, abs_tol=1e-6):
            out.append(Change(change="units_changed", name=h.name, units_before=old[k].units, units_after=h.units))
    for k, h in old.items():
        if k not in new:
            out.append(Change(change="removed", name=h.name, units_before=h.units))
    order = {"added": 0, "units_changed": 1, "removed": 2}
    return sorted(out, key=lambda c: (order[c.change], c.name.lower()))


class OlderStatement(Exception):
    def __init__(self, kept: str, given: str) -> None:
        super().__init__(f"{given} is older than {kept}")
        self.kept = kept
        self.given = given


def replace_statement(p: Portfolio, holdings: list[Holding], statement_date: str, kind: str, now: datetime) -> Portfolio:
    """AC-18.5: the newer statement's holdings replace the older one's; an older statement changes nothing."""
    kept = parse_day(p.statement_date)
    given = parse_day(statement_date)
    if kept and given and given < kept:
        raise OlderStatement(p.statement_date or "", statement_date)
    first = not p.holdings and p.statement_date is None
    return p.model_copy(
        update={
            "holdings": holdings,
            "statement_date": statement_date,
            "statement_kind": kind,
            "uploaded_at": iso(now),
            "changes": [] if first else changes_between(p.holdings, holdings),
            "checkup_stale": p.checkup is not None,
            "updated_at": iso(now),
        }
    )


# ---------- where it is kept (AC-18.18) ----------
class PortfolioUnavailable(Exception):
    """The account database didn't answer."""


class PortfolioStore(Protocol):
    async def load(self, user_id: str) -> Portfolio | None: ...
    async def save(self, user_id: str, value: Portfolio) -> None: ...
    async def delete(self, user_id: str) -> None: ...


class MemoryPortfolio:
    """This server's memory (previews, tests and local runs)."""

    def __init__(self) -> None:
        self.rows: dict[str, str] = {}
        self.offline = False

    def _check(self) -> None:
        if self.offline:
            raise PortfolioUnavailable("offline")

    async def load(self, user_id: str) -> Portfolio | None:
        self._check()
        raw = self.rows.get(user_id)
        return Portfolio.model_validate_json(raw) if raw else None

    async def save(self, user_id: str, value: Portfolio) -> None:
        self._check()
        self.rows[user_id] = value.model_dump_json()

    async def delete(self, user_id: str) -> None:
        self._check()
        self.rows.pop(user_id, None)


CREATE_TABLE = """
create table if not exists distill_portfolio (
  user_id    text primary key check (length(user_id) between 1 and 100),
  data       jsonb not null,
  updated_at timestamptz not null default now()
)
"""
SELECT = "select data from distill_portfolio where user_id = %s"
UPSERT = """
insert into distill_portfolio (user_id, data, updated_at) values (%s, %s, now())
on conflict (user_id) do update set data = excluded.data, updated_at = excluded.updated_at
"""
DELETE = "delete from distill_portfolio where user_id = %s"


class PostgresPortfolio:
    """The founder's row in the account database. A short connection per call (Vercel keeps nothing between calls)."""

    def __init__(self, url: str, connect_timeout: int = 8) -> None:
        self.url = url
        self.connect_timeout = connect_timeout
        self.table_ready = False

    async def _run(self, work):
        try:
            import psycopg
        except ImportError as exc:
            raise PortfolioUnavailable("driver") from exc
        try:
            conn = await psycopg.AsyncConnection.connect(self.url, connect_timeout=self.connect_timeout, prepare_threshold=None)
            async with conn:
                if not self.table_ready:
                    await conn.execute("select pg_advisory_xact_lock(hashtext('distill_portfolio'))")
                    await conn.execute(CREATE_TABLE)
                    await conn.commit()
                    self.table_ready = True
                out = await work(conn)
                await conn.commit()
                return out
        except psycopg.Error as exc:
            log.info("portfolio database failed: %s", type(exc).__name__)  # never the data itself
            raise PortfolioUnavailable(type(exc).__name__) from exc

    async def load(self, user_id: str) -> Portfolio | None:
        async def work(conn):
            row = await (await conn.execute(SELECT, (user_id,))).fetchone()
            if not row:
                return None
            v = row[0]
            return Portfolio.model_validate_json(v) if isinstance(v, str | bytes) else Portfolio.model_validate(v)

        return await self._run(work)

    async def save(self, user_id: str, value: Portfolio) -> None:
        from psycopg.types.json import Jsonb

        async def work(conn):
            await conn.execute(UPSERT, (user_id, Jsonb(value.model_dump(mode="json"))))

        await self._run(work)

    async def delete(self, user_id: str) -> None:
        async def work(conn):
            await conn.execute(DELETE, (user_id,))

        await self._run(work)


_memory = MemoryPortfolio()
_live: PostgresPortfolio | None = None


def database_url() -> str:
    return os.environ.get("DATABASE_URL", "").strip()


def live_store() -> PortfolioStore:
    global _live
    url = database_url()
    if url:
        if _live is None or _live.url != url:
            _live = PostgresPortfolio(url)
        return _live
    return _memory


# ---------- today's values (AC-18.10) ----------
class Price(BaseModel):
    value: float
    day: str  # YYYY-MM-DD


class Line(BaseModel):
    """One row on the page: a holding or a manual entry, valued today where a price can be read."""

    id: str
    name: str
    kind: str
    asset: str
    source: str
    units: float | None = None
    cost: float | None = None
    value: float
    value_date: str | None
    value_from: Literal["market", "nav", "statement", "manual"]
    old: bool
    gain: float | None = None
    category: str = ""
    plan: str = ""
    manual: bool = False


def _old(day: str | None, today: date, days: int) -> bool:
    d = parse_day(day)
    return d is None or (today - d).days > days


def value_lines(p: Portfolio, prices: dict[str, Price], navs: dict[str, Price], now: datetime) -> list[Line]:
    """AC-18.10: shares and ETFs at the market price, funds at the day's NAV, the rest as of their date."""
    today = today_ist(now)
    out: list[Line] = []
    for h in p.holdings:
        value, day, src, limit = h.value, h.statement_date, "statement", OLD_STATEMENT_DAYS
        key = market_key(h)
        if h.kind in ("share", "etf") and key in prices:
            pr = prices[key]
            value, day, src, limit = h.units * pr.value, pr.day, "market", OLD_PRICE_DAYS
        elif h.kind == "fund" and h.isin in navs:
            pr = navs[h.isin]
            value, day, src, limit = h.units * pr.value, pr.day, "nav", OLD_PRICE_DAYS
        value = round(value, 2)
        out.append(
            Line(
                id=h.id, name=h.name, kind=h.kind, asset=h.asset, source=h.source, units=h.units, cost=h.cost, value=value,
                value_date=day, value_from=src, old=_old(day, today, limit),
                gain=round(value - h.cost, 2) if h.cost is not None and h.cost > 0 else None, category=h.category, plan=h.plan,
            )
        )  # fmt: skip
    for m in p.manual:
        name = m.label.strip() or MANUAL_NAMES[m.kind]
        out.append(
            Line(
                id=m.id, name=name, kind=m.kind, asset=MANUAL_ASSET[m.kind], source=MANUAL_SOURCE[m.kind], value=round(m.value, 2),
                cost=m.invested, value_date=m.as_of, value_from="manual", old=_old(m.as_of, today, OLD_STATEMENT_DAYS),
                gain=round(m.value - m.invested, 2) if m.invested else None, manual=True,
            )
        )  # fmt: skip
    return out


def market_key(h: Holding) -> str:
    """The shared market database's key for a share or ETF, from the exchange symbol the ISIN maps to (e.g. NSE:TCS)."""
    if not h.symbol:
        return ""
    ex = (h.exchange or "NSE").upper()
    return f"{ex}:{h.symbol.upper()}"


# ---------- the facts (AC-18.8, AC-18.9, AC-18.11), worked out in Python ----------
class Share(BaseModel):
    name: str
    value: float
    pct: float


class Totals(BaseModel):
    value: float
    invested: float  # what the lines with a known cost cost
    invested_value: float  # what those lines are worth today
    gain: float | None
    gain_pct: float | None
    with_cost: int
    lines: int


class PlanCount(BaseModel):
    direct_count: int = 0
    direct_value: float = 0
    regular_count: int = 0
    regular_value: float = 0
    regular_pct_of_funds: float | None = None


class CategoryCount(BaseModel):
    category: str
    count: int
    value: float


class Emergency(BaseModel):
    months: float | None
    money: float  # cash, FDs, liquid, overnight and money-market funds, liquid ETFs
    monthly_expenses: float | None
    note: str


class Facts(BaseModel):
    top: list[Share]
    top_pct: float
    big_stocks: list[Share]
    largest_stock_pct: float | None
    plans: PlanCount
    categories: list[CategoryCount]
    emergency: Emergency
    counts: dict[str, int]


def pct(part: float, whole: float) -> float:
    return round(100.0 * part / whole, 1) if whole > 0 else 0.0


def totals(lines: Sequence[Line]) -> Totals:
    """AC-18.8: invested vs today counts only the lines whose cost is known; the page says how many."""
    total = round(sum(x.value for x in lines), 2)
    costed = [x for x in lines if x.cost is not None and x.cost > 0]
    invested = round(sum(x.cost or 0 for x in costed), 2)
    worth = round(sum(x.value for x in costed), 2)
    gain = round(worth - invested, 2) if costed else None
    return Totals(
        value=total, invested=invested, invested_value=worth, gain=gain,
        gain_pct=round(100.0 * gain / invested, 1) if gain is not None and invested > 0 else None, with_cost=len(costed), lines=len(lines),
    )  # fmt: skip


def mix(lines: Sequence[Line], by: Literal["asset", "source"]) -> list[Share]:
    """AC-18.9: the mix by asset type (equity, debt, gold, cash, retirement) or by source."""
    sums: dict[str, float] = defaultdict(float)
    for x in lines:
        sums[x.asset if by == "asset" else x.source] += x.value
    total = sum(sums.values())
    if by == "asset":
        keys = [k for k in ASSET_ORDER if sums.get(k)]
        return [Share(name=ASSET_NAMES[k], value=round(sums[k], 2), pct=pct(sums[k], total)) for k in keys]
    keys = sorted(sums, key=lambda k: (SOURCE_ORDER.index(k) if k in SOURCE_ORDER else 99, -sums[k]))
    return [Share(name=k, value=round(sums[k], 2), pct=pct(sums[k], total)) for k in keys if sums[k]]


def is_emergency_money(x: Line) -> bool:
    if x.kind in ("cash", "fd"):
        return True
    low = f"{x.name} {x.category}".lower()
    if x.kind == "fund" and any(w in low for w in LIQUID_WORDS):
        return True
    return x.kind == "etf" and ("liquid" in low or "liquidbees" in low.replace(" ", ""))


def facts(lines: Sequence[Line], goals: Goals) -> Facts:
    """AC-18.11: top 10 and their share, any single stock above 10%, regular vs direct plans, funds per category and the
    emergency fund in months."""
    total = sum(x.value for x in lines)
    ranked = sorted(lines, key=lambda x: -x.value)
    top = [Share(name=x.name, value=x.value, pct=pct(x.value, total)) for x in ranked[:TOP_N]]
    stocks = [x for x in ranked if x.kind == "share"]
    big = [Share(name=x.name, value=x.value, pct=pct(x.value, total)) for x in stocks if pct(x.value, total) > BIG_STOCK_PCT]
    funds = [x for x in lines if x.kind == "fund"]
    fund_total = sum(x.value for x in funds)
    plans = PlanCount()
    for f in funds:
        if f.plan == "direct":
            plans.direct_count += 1
            plans.direct_value = round(plans.direct_value + f.value, 2)
        else:
            plans.regular_count += 1
            plans.regular_value = round(plans.regular_value + f.value, 2)
    if funds:
        plans.regular_pct_of_funds = pct(plans.regular_value, fund_total)
    cats: dict[str, list[Line]] = defaultdict(list)
    for f in funds:
        cats[f.category or "Other"].append(f)
    categories = sorted(
        (CategoryCount(category=c, count=len(v), value=round(sum(x.value for x in v), 2)) for c, v in cats.items()),
        key=lambda c: (-c.count, -c.value, c.category),
    )
    money = round(sum(x.value for x in lines if is_emergency_money(x)), 2)
    exp = goals.monthly_expenses
    if exp and exp > 0:
        months = round(money / exp, 1)
        note = f"{months:g} months of expenses in cash, FDs and liquid funds."
    else:
        months = None
        note = "Add your monthly expenses under Goal settings to see this."
    counts: dict[str, int] = defaultdict(int)
    for x in lines:
        counts[x.kind] += 1
    return Facts(
        top=top, top_pct=round(sum(s.pct for s in top), 1), big_stocks=big,
        largest_stock_pct=pct(stocks[0].value, total) if stocks else None, plans=plans, categories=categories,
        emergency=Emergency(months=months, money=money, monthly_expenses=exp, note=note), counts=dict(counts),
    )  # fmt: skip


# ---------- reading a statement's lines into holdings (no personal data) ----------
def source_from_dp(dp_name: str) -> str:
    """The broker, from the depository participant's name on the statement (Zerodha, Groww or the DP's own name)."""
    low = (dp_name or "").lower()
    if "zerodha" in low:
        return "Zerodha"
    if "groww" in low or "nextbillion" in low:
        return "Groww"
    if not low or "mutual fund folio" in low:
        return "Fund houses"
    words = re.sub(r"\b(limited|ltd|private|pvt|broking|securities|services|financial)\b\.?", "", dp_name, flags=re.I)
    words = " ".join(words.split())[:40].title()
    return words or "Other broker"


def plan_of(name: str) -> Literal["direct", "regular"]:
    """AC-18.11: a fund's plan from its name ("Direct Plan" or not)."""
    return "direct" if re.search(r"\bdirect\b", name or "", re.I) else "regular"


def short_category(sebi: str | None, name: str, scheme_type: str | None) -> str:
    """A SEBI category in a few words ("Equity Scheme - Large Cap Fund" -> "Large Cap Fund")."""
    s = (sebi or "").strip()
    if s:
        s = re.sub(r"^(equity|debt|hybrid|other|solution oriented)\s+scheme\s*-\s*", "", s, flags=re.I).strip()
        s = s.replace("  ", " ")
        return s[:60]
    low = (name or "").lower()
    for word, label in (
        ("liquid", "Liquid Fund"), ("overnight", "Overnight Fund"), ("money market", "Money Market Fund"), ("elss", "ELSS"),
        ("tax saver", "ELSS"), ("index", "Index Funds"), ("small cap", "Small Cap Fund"), ("mid cap", "Mid Cap Fund"),
        ("large cap", "Large Cap Fund"), ("flexi cap", "Flexi Cap Fund"), ("gold", "Gold"),
    ):  # fmt: skip
        if word in low:
            return label
    t = (scheme_type or "").upper()
    return "Other equity" if t == "EQUITY" else "Other debt" if t == "DEBT" else "Other"


def fund_asset(category: str, name: str, scheme_type: str | None) -> Asset:
    low = f"{category} {name}".lower()
    if "gold" in low or "silver" in low:
        return "gold"
    if any(w in low for w in LIQUID_WORDS):
        return "debt"
    if any(w in low for w in ("arbitrage", "conservative hybrid", "equity savings")):
        return "debt"
    t = (scheme_type or "").upper()
    if any(w in low for w in ("debt", "income", "gilt", "bond", "duration", "credit risk", "floater", "banking and psu")):
        return "debt"
    if t == "DEBT" and not any(w in low for w in ("equity", "cap", "index", "elss", "hybrid", "balanced", "multi asset", "fof")):
        return "debt"
    return "equity"


def share_kind(name: str, symbol: str | None) -> tuple[Literal["share", "etf"], Asset]:
    low = f"{name or ''} {symbol or ''}".lower()
    etf = "etf" in low or (symbol or "").upper().endswith(("BEES", "ETF", "IETF"))
    if etf and ("gold" in low or "silver" in low):
        return "etf", "gold"
    if etf and "liquid" in low:
        return "etf", "cash"
    return ("etf" if etf else "share"), "equity"
