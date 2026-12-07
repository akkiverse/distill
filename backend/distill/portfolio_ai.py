"""The portfolio's AI check-up (US-18, added CR-0016): Gemini only, never Studio AI (AC-18.13).

Gemini gets only numbers worked out in `portfolio.py` and the founder's goal settings: no holding names, ISINs, PAN,
account or folio numbers (AC-18.13). Funds and stocks are counted and their shares given, never named; fund categories
("Large Cap Fund") are SEBI's public category names.

The answer has three parts, and every point names the number it rests on; a point whose number isn't in the input, or
that says to buy or sell something, is dropped (AC-18.14). It runs through `Backup.ask(purpose="portfolio")`, so the key,
the daily limit, the pause on 429 or 402, the 3-at-once limit and the token counts are the feed's own (AC-18.16).
"""

from __future__ import annotations

import json
import logging
import math
import re
from typing import Any

from . import studio_ai
from .backup import Backup
from .portfolio import CheckPoint, CheckUp, Facts, Goals, Share, Totals, iso

log = logging.getLogger("distill.portfolio_ai")

LABEL = "AI check-up for education, not investment advice."
MAX_TOKENS = 1600
SECONDS = 45.0
MAX_POINTS = 5
SYSTEM = (
    "You review a person's investment portfolio for education only. You get numbers worked out by their app and their goal "
    "settings; you never get names of holdings. Write in plain, friendly English a non-expert understands, short sentences, "
    "Indian rupees. Answer in three parts: `right` (what looks right), `attention` (what needs attention) and `suggestions` "
    "(suggestions to consider). Each part has 1 to 5 points. Every point must rest on one number from the input: put that "
    "number exactly as it appears in the input in `number` (digits only, no units or commas) and the input field it comes "
    "from in `about`, and mention it in the text. Suggestions cover the asset mix, costs (regular vs direct plans), "
    "concentration, the emergency fund and tax, in general terms only. Never tell the person to buy or sell any particular "
    "fund, share or product, never name a fund house, company or product, and never promise returns."
)
POINT = {
    "type": "object",
    "properties": {"text": {"type": "string"}, "number": {"type": "string"}, "about": {"type": "string"}},
    "required": ["text", "number", "about"],
}
SCHEMA = {
    "type": "object",
    "properties": {
        "right": {"type": "array", "items": POINT},
        "attention": {"type": "array", "items": POINT},
        "suggestions": {"type": "array", "items": POINT},
    },
    "required": ["right", "attention", "suggestions"],
}
BUY_SELL = re.compile(r"\b(buy|buying|sell|selling|purchase|redeem|exit)\b", re.I)


def _pcts(shares: list[Share]) -> dict[str, float]:
    return {s.name.lower(): s.pct for s in shares}


def check_input(t: Totals, by_asset: list[Share], by_source: list[Share], f: Facts, goals: Goals) -> dict[str, Any]:
    """AC-18.13: only the page's numbers and the goal settings. No names, ISINs or account details."""
    return {
        "total_value_rupees": round(t.value),
        "invested_rupees_where_cost_known": round(t.invested),
        "gain_rupees_where_cost_known": round(t.gain) if t.gain is not None else None,
        "gain_pct_where_cost_known": t.gain_pct,
        "holdings_with_known_cost": t.with_cost,
        "holdings_total": t.lines,
        "mix_by_asset_pct": _pcts(by_asset),
        "mix_by_source_pct": _pcts(by_source),
        "top_10_holdings_pct_each": [s.pct for s in f.top],
        "top_10_holdings_pct_total": f.top_pct,
        "largest_single_stock_pct": f.largest_stock_pct,
        "stocks_above_10_pct": len(f.big_stocks),
        "counts": {
            "shares": f.counts.get("share", 0),
            "etfs": f.counts.get("etf", 0),
            "mutual_funds": f.counts.get("fund", 0),
            "bonds": f.counts.get("bond", 0),
        },
        "mutual_fund_plans": {
            "direct_count": f.plans.direct_count,
            "regular_count": f.plans.regular_count,
            "regular_pct_of_fund_value": f.plans.regular_pct_of_funds,
        },
        "funds_per_category": {c.category: c.count for c in f.categories},
        "emergency_fund_months": f.emergency.months,
        "emergency_money_rupees": round(f.emergency.money),
        "goals": {
            "age": goals.age,
            "years_to_goal": goals.years_to_goal,
            "risk_comfort": goals.risk,
            "monthly_expenses_rupees": round(goals.monthly_expenses) if goals.monthly_expenses is not None else None,
        },
    }


def numbers_in(value: Any) -> list[float]:
    out: list[float] = []
    if isinstance(value, bool) or value is None:
        return out
    if isinstance(value, int | float):
        if math.isfinite(value):
            out.append(float(value))
    elif isinstance(value, dict):
        for v in value.values():
            out.extend(numbers_in(v))
    elif isinstance(value, list):
        for v in value:
            out.extend(numbers_in(v))
    return out


def parse_number(text: str) -> float | None:
    s = str(text or "").replace(",", "").replace("₹", "").replace("%", "").strip()
    s = re.sub(r"^(rs\.?|inr)\s*", "", s, flags=re.I)
    m = re.fullmatch(r"-?\d+(?:\.\d+)?", s)
    return float(m.group(0)) if m else None


def number_known(text: str, known: list[float]) -> bool:
    """AC-18.14: the point's number is one of the input's numbers (allowing for rounding)."""
    n = parse_number(text)
    if n is None:
        return False
    return any(math.isclose(n, k, abs_tol=0.051) or (abs(k) >= 100 and abs(n - k) <= 0.005 * abs(k)) for k in known)


def keep_points(raw: Any, known: list[float]) -> tuple[list[CheckPoint], int]:
    kept: list[CheckPoint] = []
    dropped = 0
    for item in raw if isinstance(raw, list) else []:
        if not isinstance(item, dict):
            dropped += 1
            continue
        text = " ".join(str(item.get("text") or "").split())[:400]
        number = str(item.get("number") or "").strip()[:30]
        if not text or not number_known(number, known) or BUY_SELL.search(text):
            dropped += 1
            continue
        if len(kept) < MAX_POINTS:
            kept.append(CheckPoint(text=text, number=number, about=str(item.get("about") or "")[:60]))
    return kept, dropped


class CheckFailed(Exception):
    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


REASONS = {
    "no_key": "The AI check-up isn't set up: GEMINI_API_KEY isn't set in Vercel.",
    "switched_off": "The AI check-up is switched off on the AI settings screen.",
    "paused": "Gemini is paused for 15 minutes because Google said the spend cap or quota is used up.",
    "daily_limit": "Today's Gemini request limit is used up. The check-up can run again tomorrow (Indian time).",
    "settings_unreadable": "The AI settings can't be read right now, so the daily limit couldn't be kept.",
    "no_time": "There wasn't enough time left to ask Gemini. Try again.",
    "no_answer": "Gemini didn't give a usable answer. Try again in a minute.",
    "no_data": "Upload a statement or add an entry first.",
}


def reason_of(exc: studio_ai.AIUnavailable) -> str:
    tried = " ".join(exc.tried or [])
    for word, reason in (
        ("no key", "no_key"), ("switched off", "switched_off"), ("paused", "paused"), ("spend limit", "paused"),
        ("daily limit", "daily_limit"), ("settings unreadable", "settings_unreadable"), ("no time", "no_time"),
    ):  # fmt: skip
        if word in tried:
            return reason
    return "no_answer"


async def run_checkup(backup: Backup, data: dict[str, Any], statement_date: str | None) -> CheckUp:
    """One Gemini call (AC-18.13 to AC-18.16); raises CheckFailed with a reason from REASONS."""
    user = "Portfolio numbers (JSON):\n" + json.dumps(data, ensure_ascii=False, sort_keys=True)
    try:
        answer = await backup.ask(system=SYSTEM, user=user, schema=SCHEMA, max_tokens=MAX_TOKENS, purpose="portfolio", seconds=SECONDS)
    except studio_ai.AIUnavailable as exc:
        raise CheckFailed(reason_of(exc)) from exc
    body = answer.data if isinstance(answer.data, dict) else None
    if body is None:
        raise CheckFailed("no_answer")
    known = numbers_in(data)
    right, d1 = keep_points(body.get("right"), known)
    attention, d2 = keep_points(body.get("attention"), known)
    suggestions, d3 = keep_points(body.get("suggestions"), known)
    if not (right or attention or suggestions):
        raise CheckFailed("no_answer")
    log.info("portfolio check-up: %d points kept, %d dropped", len(right) + len(attention) + len(suggestions), d1 + d2 + d3)
    return CheckUp(
        at=iso(backup.clock()), model=answer.model or "", right=right, attention=attention, suggestions=suggestions, dropped=d1 + d2 + d3,
        statement_date=statement_date,
    )  # fmt: skip
