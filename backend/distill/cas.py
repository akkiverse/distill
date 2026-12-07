"""Reading a Consolidated Account Statement (US-18, added CR-0016), behind the `StatementReader` adapter.

The live reader uses `casparser` (MIT) on the PDF bytes in memory (AC-18.2): the PDF and its password are never written
to disk, kept or logged. NSDL and CDSL statements hold the demat shares and funds from every broker and, once consent is
given at the CRA, NPS; CAMS and KFintech statements (mutual funds only) are read too.

Only what AC-18.3 allows comes out: each holding's name, ISIN, units, cost (when given), value, asset type, source and the
statement date. PAN, the investor's name, address, email and mobile, folio, DP, client and PRAN numbers are dropped here,
before anything reaches the store. Tests use made-up statements.
"""

from __future__ import annotations

import io
import logging
import re
from dataclasses import dataclass, field
from datetime import date
from typing import Any, Protocol

from .portfolio import Holding, fund_asset, plan_of, share_kind, short_category, source_from_dp

log = logging.getLogger("distill.cas")

MAX_BYTES = 4 * 1024 * 1024  # AC-18.2


class StatementUnreadable(Exception):
    """AC-18.4: why the statement couldn't be read, in plain words. `code`: wrong_password, not_pdf, scanned, not_cas,
    no_holdings, too_big, unreadable."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


MESSAGES = {
    "wrong_password": "The password didn't open this statement. NSDL and CDSL statements usually open with your PAN in capitals; "
    "CAMS and KFintech ones with the password you chose when you asked for it.",
    "not_pdf": "This file isn't a PDF that can be opened. Upload the statement PDF exactly as NSDL or CDSL emailed it.",
    "scanned": "This PDF has no readable text (it looks scanned or printed to an image). Upload the original PDF from the email.",
    "not_cas": "This PDF doesn't look like a Consolidated Account Statement from NSDL, CDSL, CAMS or KFintech, "
    "or its layout isn't one Distill can read yet.",
    "no_holdings": "The statement opened, but no holdings were found in it. Nothing was changed.",
    "too_big": "The file is larger than 4 MB. Upload the statement PDF as it came (they are usually well under 1 MB).",
    "unreadable": "The statement couldn't be read. Nothing was changed; try the original PDF again.",
}


def unreadable(code: str) -> StatementUnreadable:
    return StatementUnreadable(code, MESSAGES[code])


@dataclass
class Statement:
    kind: str  # NSDL, CDSL, CAMS or KFINTECH
    date: str  # YYYY-MM-DD
    holdings: list[Holding] = field(default_factory=list)


class StatementReader(Protocol):
    def read(self, data: bytes, password: str) -> Statement: ...


# ---------- small helpers ----------
def _num(v: Any) -> float | None:
    if v is None or v == "":
        return None
    try:
        return float(str(v).replace(",", ""))
    except ValueError:
        return None


def statement_day(text: str | None) -> str | None:
    """The statement's "to" date (like "30-Nov-2026" or "30/11/2026") as YYYY-MM-DD."""
    if not text:
        return None
    from dateutil import parser as dparser

    try:
        return dparser.parse(str(text), dayfirst=True).date().isoformat()
    except (ValueError, OverflowError):
        return None


def tidy_name(name: str | None, isin: str) -> str:
    n = " ".join(str(name or "").split())
    n = re.sub(r"\s*[#*]+\s*$", "", n)
    return (n or isin)[:200]


def _fund_meta(isins: list[str]) -> dict[str, tuple[str | None, str | None]]:
    """ISIN -> (SEBI category, scheme type) from casparser's ISIN database (public scheme data; nothing personal)."""
    out: dict[str, tuple[str | None, str | None]] = {}
    if not isins:
        return out
    try:
        import os
        import sqlite3

        import casparser_isin

        path = os.path.join(os.path.dirname(casparser_isin.__file__), "isin.db")
        conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        try:
            marks = ",".join("?" for _ in isins)
            for isin, cat, typ in conn.execute(f"select isin, sebi_category, type from scheme where isin in ({marks})", isins):
                out[isin] = (cat, typ)
        finally:
            conn.close()
    except Exception as exc:  # the category is a nicety; the names still classify the funds
        log.info("fund categories unavailable: %s", type(exc).__name__)
    return out


def _fund(isin: str, name: str | None, units: Any, value: Any, cost: Any, source: str, day: str, scheme_type: str | None,
          meta: dict) -> Holding | None:  # fmt: skip
    u, v = _num(units), _num(value)
    if not isin or u is None or v is None or u <= 0:
        return None
    nm = tidy_name(name, isin)
    sebi, typ = meta.get(isin, (None, None))
    cat = short_category(sebi, nm, typ or scheme_type)
    c = _num(cost)
    return Holding(
        id=f"fund:{isin}:{source}", name=nm, isin=isin, kind="fund", asset=fund_asset(cat, nm, typ or scheme_type), source=source,
        units=u, cost=c if c and c > 0 else None, value=v, statement_date=day, category=cat, plan=plan_of(nm),
    )  # fmt: skip


# ---------- AC-18.3: from casparser's models to holdings, dropping everything personal ----------
def from_depository(parsed: Any) -> Statement:
    """An NSDL or CDSL statement (`casparser.types.NSDLCASData`)."""
    kind = str(getattr(parsed.file_type, "name", parsed.file_type) or "").upper() or "NSDL"
    day = statement_day(parsed.statement_period.to) or date.today().isoformat()
    holdings: list[Holding] = []
    mf_isins = [mf.isin for ac in parsed.accounts for mf in ac.mutual_funds]
    meta = _fund_meta(mf_isins)
    for ac in parsed.accounts:
        source = source_from_dp(ac.name)
        for eq in ac.equities:
            units, value = _num(eq.num_shares), _num(eq.value)
            if not eq.isin or units is None or value is None or units <= 0:
                continue
            name = tidy_name(eq.name, eq.isin)
            k, asset = share_kind(name, eq.symbol)
            holdings.append(
                Holding(
                    id=f"{k}:{eq.isin}:{source}", name=name, isin=eq.isin, kind=k, asset=asset, source=source, units=units,
                    value=value, statement_date=day, symbol=(eq.symbol or "").upper(), exchange=(eq.exchange or "").upper(),
                )
            )  # fmt: skip
        for mf in ac.mutual_funds:
            h = _fund(mf.isin, mf.name, mf.balance, mf.value, mf.total_cost, source, day, mf.type, meta)
            if h:
                holdings.append(h)
        for b in getattr(ac, "bonds", []) or []:
            units, value = _num(b.num_bonds), _num(b.value)
            if not b.isin or units is None or value is None or units <= 0:
                continue
            holdings.append(
                Holding(
                    id=f"bond:{b.isin}:{source}", name=tidy_name(b.name, b.isin), isin=b.isin, kind="bond", asset="debt", source=source,
                    units=units, value=value, statement_date=day,
                )
            )  # fmt: skip
    nps = getattr(parsed, "nps", None)
    if nps is not None:
        for i, s in enumerate(nps.schemes or []):
            units, value = _num(s.units), _num(s.value)
            if units is None or value is None or value <= 0:
                continue
            tier = f"Tier {s.tier}" if s.tier else ""
            cls = {"E": "equity", "C": "corporate bonds", "G": "government bonds", "A": "alternative"}.get(
                (s.asset_class or "").upper(), ""
            )
            name = " · ".join(x for x in (f"NPS {tier}".strip(), cls, tidy_name(s.scheme, "NPS scheme")) if x)
            holdings.append(
                Holding(
                    id=f"nps:{(s.tier or '')}:{(s.asset_class or '')}:{i}", name=name[:200], kind="nps", asset="retirement", source="NPS",
                    units=units, value=value, statement_date=day,
                )
            )  # fmt: skip
        if not nps.schemes and _num(nps.value):
            holdings.append(
                Holding(
                    id="nps:total",
                    name="NPS",
                    kind="nps",
                    asset="retirement",
                    source="NPS",
                    units=0,
                    value=_num(nps.value) or 0,
                    statement_date=day,
                )
            )
    return Statement(kind=kind, date=day, holdings=_merge_same(holdings))


def from_rta(parsed: Any) -> Statement:
    """A CAMS or KFintech statement (`casparser.types.CASData`): mutual funds held with the fund houses."""
    kind = str(getattr(parsed.file_type, "name", parsed.file_type) or "").upper() or "CAMS"
    day = statement_day(parsed.statement_period.to) or date.today().isoformat()
    isins = [s.isin for f in parsed.folios for s in f.schemes if s.isin]
    meta = _fund_meta(isins)
    holdings: list[Holding] = []
    for folio in parsed.folios:
        for s in folio.schemes:
            v = s.valuation
            h = _fund(s.isin or "", s.scheme, s.close, v.value, v.cost, "Fund houses", day, s.type, meta)
            if h:
                holdings.append(h)
    return Statement(kind=kind, date=day, holdings=_merge_same(holdings))


def _merge_same(holdings: list[Holding]) -> list[Holding]:
    """The same fund in two folios with one source becomes one line (folio numbers are never kept)."""
    out: dict[str, Holding] = {}
    for h in holdings:
        if h.id in out:
            o = out[h.id]
            cost = (o.cost or 0) + (h.cost or 0) if (o.cost is not None or h.cost is not None) else None
            out[h.id] = o.model_copy(update={"units": o.units + h.units, "value": o.value + h.value, "cost": cost})
        else:
            out[h.id] = h
    return list(out.values())


# ---------- the live reader ----------
class CasparserReader:
    """Opens the PDF in memory with pypdfium2, then lets casparser read it (AC-18.2, AC-18.4)."""

    def read(self, data: bytes, password: str) -> Statement:
        if len(data) > MAX_BYTES:
            raise unreadable("too_big")
        if not data.startswith(b"%PDF"):
            raise unreadable("not_pdf")
        try:
            import pypdfium2 as pdfium
            from pypdfium2 import PdfiumError
        except ImportError as exc:  # pragma: no cover - installed with casparser
            raise unreadable("unreadable") from exc
        try:
            doc = pdfium.PdfDocument(data, password=password or None)
        except PdfiumError as exc:
            msg = str(exc).lower()
            raise unreadable("wrong_password" if "password" in msg else "not_pdf") from None
        try:
            text = "".join(doc[i].get_textpage().get_text_bounded() for i in range(min(2, len(doc))))
        except Exception:
            text = ""
        finally:
            doc.close()
        if not text.strip():
            raise unreadable("scanned")

        from casparser import read_cas_pdf
        from casparser.exceptions import CASParseError, IncorrectPasswordError, ParserException
        from casparser.types import NSDLCASData

        try:
            parsed = read_cas_pdf(io.BytesIO(data), password or "")
        except IncorrectPasswordError:
            raise unreadable("wrong_password") from None
        except CASParseError as exc:
            log.info("statement not read: %s", type(exc).__name__)  # the message may quote the PDF; never logged
            raise unreadable("not_cas") from None
        except ParserException as exc:
            log.info("statement not read: %s", type(exc).__name__)
            raise unreadable("not_cas") from None
        except Exception as exc:
            log.warning("statement reader failed: %s", type(exc).__name__)
            raise unreadable("unreadable") from None
        st = from_depository(parsed) if isinstance(parsed, NSDLCASData) else from_rta(parsed)
        del parsed  # the parsed model holds the investor's details; only `st` goes on
        if not st.holdings:
            raise unreadable("no_holdings")
        return st


def live_reader() -> StatementReader:
    return CasparserReader()
