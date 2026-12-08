# ruff: noqa: F811 (the `bk` fixture is imported from the US-15 tests)
"""US-18 (added CR-0016): My Portfolio, for the Distill admin only, with a Gemini check-up.

Every statement here is made up (no real person, PAN or account). Nothing real is called: the statement reader is a fake
built on casparser's own models (or casparser itself on tiny PDFs made in the test), fund prices are `FakeNavs`, share
prices `FakeMarket`, Gemini is `MockGemini` and everything is kept in memory (or a throwaway Postgres).
"""

from __future__ import annotations

import io
import json
import logging
from datetime import timedelta
from decimal import Decimal

import pytest
from conftest import NOW
from distill import ai_control, cas, gemini, market, navs, portfolio, portfolio_ai
from distill import app as app_mod
from distill.portfolio import Goals, MemoryPortfolio, Price
from test_us15_backup_ai import bk  # noqa: F401 (bk is a fixture)

PAN = "ABCDE1234F"
PERSON = "Test Person Example"
EMAIL = "someone@example.com"
MOBILE = "9999999999"
ADDRESS = "1 Sample Street, Testville"
DP_ID, CLIENT_ID = "IN300999", "10293847"
PRAN = "110099887766"
FOLIO = "9988776655/42"
PASSWORD = "ABCDE1234F"

TCS, RIL, NIFTYBEES = "INE467B01029", "INE002A01018", "INF204KB14I2"
FUND_DIRECT, FUND_REGULAR, FUND_LIQUID = "INF00TEST001", "INF00TEST002", "INF00TEST003"  # made up: not in any ISIN list


# ---------- made-up statements, in casparser's own models ----------
def nsdl_statement(day="30-Nov-2026", tcs_units="20", extra=True):
    from casparser.types import NSDLCASData

    owners = [{"name": PERSON, "PAN": PAN}]
    accounts = [
        {
            "name": "ZERODHA BROKING LIMITED", "type": "CDSL Demat Account", "dp_id": DP_ID, "client_id": CLIENT_ID, "folios": 3,
            "balance": "300000", "owners": owners,
            "equities": [
                {"name": "TATA CONSULTANCY SERVICES LTD", "isin": TCS, "num_shares": tcs_units, "price": "4000", "value": str(4000 * int(tcs_units)),
                 "symbol": "TCS", "exchange": "NSE"},
                {"name": "RELIANCE INDUSTRIES LTD", "isin": RIL, "num_shares": "10", "price": "1300", "value": "13000", "symbol": "RELIANCE",
                 "exchange": "NSE"},
                {"name": "NIPPON INDIA ETF NIFTY BEES", "isin": NIFTYBEES, "num_shares": "100", "price": "280", "value": "28000",
                 "symbol": "NIFTYBEES", "exchange": "NSE"},
            ],
            "mutual_funds": [],
        },
        {
            "name": "NEXTBILLION TECHNOLOGY PRIVATE LIMITED", "type": "CDSL Demat Account", "dp_id": "IN301111", "client_id": "55556666",
            "folios": 1, "balance": "50000", "owners": owners, "equities": [],
            "mutual_funds": [
                {"name": "HDFC Flexi Cap Fund - Direct Plan - Growth", "isin": FUND_DIRECT, "balance": "25", "nav": "2000", "value": "50000",
                 "total_cost": "40000", "folio": FOLIO, "ucc": "MFUCC123"},
            ],
        },
        {
            "name": "Mutual Fund Folios", "type": "Mutual Fund Folios", "folios": 2, "balance": "80000", "owners": owners, "equities": [],
            "mutual_funds": [
                {"name": "Parag Parikh Flexi Cap Fund - Regular Plan - Growth", "isin": FUND_REGULAR, "balance": "500", "nav": "100",
                 "value": "50000", "total_cost": "45000", "folio": FOLIO},
                {"name": "Aditya Birla Sun Life Liquid Fund - Direct Growth", "isin": FUND_LIQUID, "balance": "100", "nav": "300",
                 "value": "30000", "folio": FOLIO},
            ],
        },
    ]  # fmt: skip
    if not extra:
        accounts[0]["equities"] = accounts[0]["equities"][:1]
    return NSDLCASData.model_validate(
        {
            "accounts": accounts,
            "statement_period": {"from": "01-Nov-2026", "to": day},
            "investor_info": {"name": PERSON, "email": EMAIL, "address": ADDRESS, "mobile": MOBILE},
            "file_type": "CDSL",
            "nps": {
                "pran": PRAN,
                "nps_sp": "PROT",
                "value": "60000",
                "schemes": [
                    {
                        "scheme": "SBI PENSION FUND SCHEME E - TIER I",
                        "tier": "I",
                        "asset_class": "E",
                        "units": "1000",
                        "nav": "60",
                        "value": "60000",
                    },
                ],
            },
        }
    )


def rta_statement():
    from casparser.types import CASData

    return CASData.model_validate(
        {
            "statement_period": {"from": "01-Jan-2026", "to": "30-Nov-2026"},
            "investor_info": {"name": PERSON, "email": EMAIL, "address": ADDRESS, "mobile": MOBILE},
            "cas_type": "DETAILED",
            "file_type": "CAMS",
            "folios": [
                {
                    "folio": FOLIO,
                    "amc": "Sample AMC",
                    "PAN": PAN,
                    "KYC": "OK",
                    "PANKYC": "OK",
                    "schemes": [
                        {
                            "scheme": "Sample Large Cap Fund - Regular Plan - Growth",
                            "rta_code": "X1",
                            "rta": "CAMS",
                            "isin": FUND_REGULAR,
                            "open": "0",
                            "close": "500",
                            "close_calculated": "500",
                            "transactions": [],
                            "valuation": {"date": "2026-11-30", "nav": "100", "cost": "45000", "value": "50000"},
                        },
                    ],
                },
            ],
        }
    )


class FakeReader:
    """Returns a made-up statement read with the same code the live reader uses (`cas.from_depository`)."""

    def __init__(self) -> None:
        self.parsed = nsdl_statement()
        self.calls: list[tuple[bytes, str]] = []
        self.fail: cas.StatementUnreadable | None = None

    def read(self, data: bytes, password: str) -> cas.Statement:
        self.calls.append((data, password))
        if self.fail:
            raise self.fail
        return cas.from_depository(self.parsed)


def price_row(key, price, as_of=NOW, currency="INR"):
    return market.PriceRow(key, price, currency, None, None, None, as_of, as_of, "open", "live", "kite", None)


@pytest.fixture
def pf(bk):
    """The admin signed in, a Gemini key (mock), a statement reader (fake), NAVs and share prices (fakes)."""

    class P:
        store = MemoryPortfolio()
        reader = FakeReader()
        navs = navs.FakeNavs(
            {
                FUND_DIRECT: Price(value=2100, day="2026-11-24"),
                FUND_REGULAR: Price(value=110, day="2026-11-24"),
                FUND_LIQUID: Price(value=301, day="2026-11-24"),
            }
        )
        market = market.FakeMarket(prices_={"NSE:TCS": price_row("NSE:TCS", 4200.0), "NSE:RELIANCE": price_row("NSE:RELIANCE", 1400.0)})

    p = P()
    o = app_mod.app.dependency_overrides
    o[app_mod.get_portfolio_store] = lambda: p.store
    o[app_mod.get_statement_reader] = lambda: p.reader
    o[app_mod.get_navs] = lambda: p.navs
    o[app_mod.get_market] = lambda: p.market
    navs.forget_cache()
    return p


def upload(client, pdf=b"%PDF-1.7 made-up statement", password=PASSWORD):
    from urllib.parse import quote

    return client.post(
        "/api/admin/portfolio/statement",
        content=quote(password).encode() + b"\n" + pdf,
        headers={"content-type": "application/octet-stream"},
    )


def view(client):
    r = client.get("/api/admin/portfolio")
    assert r.status_code == 200, r.text
    return r.json()


def line(v, name_part):
    for g in v["groups"]:
        for x in g["lines"]:
            if name_part.lower() in x["name"].lower():
                return x
    raise AssertionError(name_part)


CHECK_ANSWER = {
    "right": [{"text": "Your equity share is 60.1%, which suits a medium risk comfort.", "number": "60.1", "about": "mix_by_asset_pct"}],
    "attention": [
        {"text": "1 stock is above 10% of everything.", "number": "1", "about": "stocks_above_10_pct"},
        {"text": "A made-up figure of 77.7% that isn't in the input.", "number": "77.7", "about": "nothing"},
    ],
    "suggestions": [
        {
            "text": "Regular plans are 45.8% of your fund value; direct plans usually cost less.",
            "number": "45.8",
            "about": "mutual_fund_plans",
        },
        {"text": "Sell your largest stock now: it is 33.6% of the portfolio.", "number": "33.6", "about": "largest_single_stock_pct"},
    ],
}


# ---------- AC-18.1: the admin only ----------
@pytest.mark.parametrize(
    "method,path",
    [("get", "/api/admin/portfolio"), ("post", "/api/admin/portfolio/statement"), ("post", "/api/admin/portfolio/checkup"),
     ("put", "/api/admin/portfolio/goals"), ("post", "/api/admin/portfolio/manual"), ("delete", "/api/admin/portfolio?confirm=yes")],
)  # fmt: skip
def test_ac_18_1_non_admin_refused(client, bk, pf, method, path):
    """AC-18.1: signed out gets 401, a signed-in reader who isn't the admin 403, on every portfolio route."""
    bk.role = None
    r = getattr(client, method)(path)
    assert r.status_code == 401 and r.json()["error"]["code"] == "signin_required"
    bk.role = "user"
    r = getattr(client, method)(path)
    assert r.status_code == 403 and r.json()["error"]["code"] == "admin_only"
    assert pf.store.rows == {} and pf.reader.calls == []


def test_ac_18_1_row_is_the_admins_own(client, bk, pf, env):
    """AC-18.1: the data is kept under the signed-in admin's own id."""
    assert upload(client).status_code == 200
    assert list(pf.store.rows) == [env.user_id]


# ---------- AC-18.2: upload in memory, 4 MB at most ----------
def test_ac_18_2_upload_ok_read_in_memory(client, pf):
    """AC-18.2: the PDF and password reach the reader as sent, the page comes back, and neither is kept."""
    r = upload(client, password="My Pass/word&1")
    assert r.status_code == 200, r.text
    v = r.json()
    assert v["has_data"] and v["statement_kind"] == "CDSL" and v["statement_date"] == "2026-11-30"
    assert pf.reader.calls == [(b"%PDF-1.7 made-up statement", "My Pass/word&1")]
    row = pf.store.rows["u_test"]
    assert "My Pass/word&1" not in row and "made-up statement" not in row and "%PDF" not in row


def test_ac_18_2_larger_than_4_mb_refused(client, pf):
    """AC-18.2: a file over 4 MB is refused with a plain reason and changes nothing."""
    r = upload(client, pdf=b"%PDF" + b"0" * (4 * 1024 * 1024 + 10))
    assert r.status_code == 413 and r.json()["error"]["code"] == "too_big" and "4 MB" in r.json()["error"]["message"]
    assert pf.store.rows == {} and pf.reader.calls == []


def test_ac_18_2_live_reader_refuses_big_files_itself():
    """AC-18.2: the reader also refuses more than 4 MB."""
    with pytest.raises(cas.StatementUnreadable) as e:
        cas.CasparserReader().read(b"%PDF" + b"0" * (4 * 1024 * 1024 + 1), "x")
    assert e.value.code == "too_big"


# ---------- AC-18.3: personal fields dropped ----------
def _no_personal(text: str) -> None:
    for secret in (PAN, PERSON, EMAIL, MOBILE, ADDRESS, DP_ID, CLIENT_ID, PRAN, FOLIO, "MFUCC123", "55556666", "IN301111"):
        assert secret not in text, secret


def test_ac_18_3_personal_fields_dropped_depository():
    """AC-18.3: from a depository statement only name, ISIN, units, cost, value, asset type, source and date are kept."""
    st = cas.from_depository(nsdl_statement())
    dumped = json.dumps([h.model_dump() for h in st.holdings])
    _no_personal(dumped)
    allowed = {
        "id",
        "name",
        "isin",
        "kind",
        "asset",
        "source",
        "units",
        "cost",
        "value",
        "statement_date",
        "symbol",
        "exchange",
        "category",
        "plan",
    }
    assert all(set(h.model_dump()) == allowed for h in st.holdings)
    sources = {h.source for h in st.holdings}
    assert sources == {"Zerodha", "Groww", "Fund houses", "NPS"}
    nps = next(h for h in st.holdings if h.kind == "nps")
    assert nps.asset == "retirement" and nps.value == 60000 and "Tier I" in nps.name


def test_ac_18_3_personal_fields_dropped_rta_and_stored(client, pf):
    """AC-18.3: a CAMS statement keeps no folio or PAN either; nor does the stored row."""
    st = cas.from_rta(rta_statement())
    assert st.kind == "CAMS" and len(st.holdings) == 1 and st.holdings[0].source == "Fund houses"
    _no_personal(json.dumps([h.model_dump() for h in st.holdings]))
    assert upload(client).status_code == 200
    _no_personal(pf.store.rows["u_test"])


# ---------- AC-18.4: unreadable statements, with real tiny PDFs made here ----------
def _pdf(text: str | None) -> bytes:
    """A one-page PDF, with a line of text or with none (like a scan)."""
    stream = f"BT /F1 18 Tf 72 720 Td ({text}) Tj ET".encode() if text else b"0 0 1 1 re f"
    objs = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, o in enumerate(objs, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % i + o + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
    for off in offsets:
        out += b"%010d 00000 n \n" % off
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref)
    return bytes(out)


def _encrypted(data: bytes, password: str) -> bytes:
    from pypdf import PdfReader, PdfWriter

    w = PdfWriter()
    for page in PdfReader(io.BytesIO(data)).pages:
        w.add_page(page)
    w.encrypt(password, algorithm="AES-128")
    buf = io.BytesIO()
    w.write(buf)
    return buf.getvalue()


@pytest.mark.parametrize(
    "data,password,code",
    [
        (b"this is not a pdf", "x", "not_pdf"),
        (None, "WRONGPASS1", "wrong_password"),
        ("scan", "", "scanned"),
        ("text", "", "not_cas"),
    ],
)
def test_ac_18_4_unreadable_reasons_real_reader(data, password, code):
    """AC-18.4: casparser's reader on tiny made-up PDFs: wrong password, not a PDF, scanned (no text), not a statement."""
    if data is None:
        data = _encrypted(_pdf("Consolidated Account Statement"), "ABCDE1234F")
    elif data == "scan":
        data = _pdf(None)
    elif data == "text":
        data = _pdf("A shopping list, not a statement")
    with pytest.raises(cas.StatementUnreadable) as e:
        cas.CasparserReader().read(data, password)
    assert e.value.code == code and e.value.message == cas.MESSAGES[code]


def test_ac_18_4_wrong_password_changes_nothing(client, pf):
    """AC-18.4: with the live reader, a wrong password gets the plain reason (422) and what was kept stays as it was."""
    assert upload(client).status_code == 200
    before = pf.store.rows["u_test"]
    app_mod.app.dependency_overrides[app_mod.get_statement_reader] = cas.CasparserReader
    r = upload(client, pdf=_encrypted(_pdf("Statement"), "RIGHT1234X"), password="WRONG")
    assert r.status_code == 422 and r.json()["error"]["code"] == "wrong_password" and "PAN" in r.json()["error"]["message"]
    assert pf.store.rows["u_test"] == before


def test_ac_18_4_unreadable_from_reader(client, pf):
    """AC-18.4: an unknown layout says why in plain words and changes nothing."""
    pf.reader.fail = cas.unreadable("not_cas")
    r = upload(client)
    assert r.status_code == 422 and r.json()["error"]["code"] == "not_cas" and pf.store.rows == {}


# ---------- AC-18.5: a newer statement replaces the older one ----------
def test_ac_18_5_newer_statement_replaces_with_change_list(client, pf):
    """AC-18.5: the newer statement's holdings replace the old ones; added, removed and changed units are listed."""
    upload(client)
    pf.reader.parsed = nsdl_statement(day="31-Dec-2026", tcs_units="25", extra=False)
    v = upload(client).json()
    assert v["statement_date"] == "2026-12-31"
    changes = {(c["change"], c["name"]) for c in v["changes"]}
    assert ("units_changed", "TATA CONSULTANCY SERVICES LTD") in changes
    assert ("removed", "RELIANCE INDUSTRIES LTD") in changes and ("removed", "NIPPON INDIA ETF NIFTY BEES") in changes
    tcs = next(c for c in v["changes"] if c["change"] == "units_changed")
    assert tcs["units_before"] == 20 and tcs["units_after"] == 25
    assert all("RELIANCE" not in x["name"] for g in v["groups"] for x in g["lines"])


def test_ac_18_5_older_statement_refused(client, pf):
    """AC-18.5: a statement older than the one kept changes nothing."""
    upload(client)
    before = pf.store.rows["u_test"]
    pf.reader.parsed = nsdl_statement(day="31-Oct-2026")
    r = upload(client)
    assert r.status_code == 409 and r.json()["error"]["code"] == "older_statement" and pf.store.rows["u_test"] == before


# ---------- AC-18.6: manual entries ----------
def test_ac_18_6_epf_entry_add_edit_delete(client, pf):
    """AC-18.6: EPF with its balance, date and both monthly contributions; then FD, PPF, gold and cash; edit; delete."""
    r = client.post(
        "/api/admin/portfolio/manual",
        json={"kind": "epf", "value": 500000, "as_of": "2026-10-31", "my_monthly": 1800, "employer_monthly": 1800},
    )
    assert r.status_code == 201, r.text
    v = r.json()
    epf = v["manual"][0]
    assert epf["kind"] == "epf" and epf["my_monthly"] == 1800 and epf["employer_monthly"] == 1800
    assert line(v, "EPF")["value"] == 500000 and line(v, "EPF")["value_date"] == "2026-10-31" and line(v, "EPF")["asset"] == "retirement"
    for kind in ("nps", "fd", "ppf", "gold", "cash"):
        assert client.post("/api/admin/portfolio/manual", json={"kind": kind, "value": 1000, "as_of": "2026-11-20"}).status_code == 201
    r = client.put(f"/api/admin/portfolio/manual/{epf['id']}", json={"kind": "epf", "value": 520000, "as_of": "2026-11-30"})
    assert r.status_code == 200 and line(r.json(), "EPF")["value"] == 520000
    r = client.delete(f"/api/admin/portfolio/manual/{epf['id']}")
    assert r.status_code == 200 and all(m["kind"] != "epf" for m in r.json()["manual"]) and len(r.json()["manual"]) == 5


def test_ac_18_6_bad_entries_refused(client, pf):
    """AC-18.6: a bad date, a negative value or an unknown kind are refused."""
    assert client.post("/api/admin/portfolio/manual", json={"kind": "epf", "value": 1, "as_of": "31/10/2026"}).status_code == 422
    assert client.post("/api/admin/portfolio/manual", json={"kind": "epf", "value": -1, "as_of": "2026-10-31"}).status_code == 422
    assert client.post("/api/admin/portfolio/manual", json={"kind": "crypto", "value": 1, "as_of": "2026-10-31"}).status_code == 422
    assert client.put("/api/admin/portfolio/manual/nope", json={"kind": "fd", "value": 1, "as_of": "2026-10-31"}).status_code == 404


# ---------- AC-18.7: delete all ----------
def test_ac_18_7_delete_all_needs_confirm(client, pf):
    """AC-18.7: without the confirmation nothing goes; with it, everything (holdings, entries, goals, check-up)."""
    upload(client)
    client.put("/api/admin/portfolio/goals", json={"age": 40})
    assert client.delete("/api/admin/portfolio").status_code == 422 and "u_test" in pf.store.rows
    r = client.delete("/api/admin/portfolio?confirm=yes")
    assert r.status_code == 200 and r.json() == {"deleted": True} and pf.store.rows == {}
    v = view(client)
    assert not v["has_data"] and v["goals"]["age"] is None


# ---------- AC-18.8 to AC-18.10: the page ----------
def test_ac_18_8_totals_invested_and_gain(client, pf):
    """AC-18.8: total value, invested vs today (lines with a known cost only) and the gain in rupees and %."""
    v = upload(client).json()
    t = v["totals"]
    # shares at market: TCS 20*4200 + RIL 10*1400; ETF at the statement (no market price); funds at today's NAVs; NPS at the statement
    expected = 84000 + 14000 + 28000 + 25 * 2100 + 500 * 110 + 100 * 301 + 60000
    assert t["value"] == expected
    assert t["invested"] == 40000 + 45000 and t["invested_value"] == 52500 + 55000 and t["with_cost"] == 2 and t["lines"] == 7
    assert t["gain"] == 22500 and t["gain_pct"] == 26.5


def test_ac_18_9_mix_by_asset_and_source(client, pf):
    """AC-18.9: the mix by asset type and by source adds up to the total."""
    v = upload(client).json()
    asset = {s["name"]: s["value"] for s in v["by_asset"]}
    assert asset == {"Equity": 84000 + 14000 + 28000 + 52500 + 55000, "Debt": 30100, "Retirement": 60000}
    assert [s["name"] for s in v["by_source"]] == ["Zerodha", "Groww", "Fund houses", "NPS"]
    assert round(sum(s["pct"] for s in v["by_asset"])) == 100


def test_ac_18_10_values_and_dates(client, pf):
    """AC-18.10: shares at the market price with its date, funds at AMFI's NAV with its date, NPS as of the statement; old
    values say so; a share with no market price keeps the statement value and date."""
    v = upload(client).json()
    tcs = line(v, "TATA")
    assert tcs["value_from"] == "market" and tcs["value"] == 84000 and tcs["value_date"] == "2026-11-25" and not tcs["old"]
    fund = line(v, "HDFC Flexi")
    assert fund["value_from"] == "nav" and fund["value"] == 52500 and fund["value_date"] == "2026-11-24" and fund["plan"] == "direct"
    etf = line(v, "NIFTY BEES")
    assert etf["kind"] == "etf" and etf["value_from"] == "statement" and etf["value_date"] == "2026-11-30"
    nps = line(v, "NPS")
    assert nps["value_from"] == "statement" and nps["value_date"] == "2026-11-30"
    assert [g["id"] for g in v["groups"]] == ["shares", "etfs", "funds", "retirement"]
    pf.market.prices_["NSE:TCS"] = price_row("NSE:TCS", 4200.0, as_of=NOW - timedelta(days=9))
    assert line(view(client), "TATA")["old"] is True


def test_ac_18_10_prices_unreachable_use_statement(client, pf):
    """AC-18.10: when AMFI and the market database can't be read, values come from the statement, with a note."""
    upload(client)
    pf.navs.fail = True
    pf.market.offline = True
    navs.forget_cache()
    v = view(client)
    assert line(v, "HDFC Flexi")["value_from"] == "statement" and line(v, "HDFC Flexi")["value"] == 50000
    assert line(v, "TATA")["value_from"] == "statement" and line(v, "TATA")["value"] == 80000
    assert any("AMFI" in n for n in v["notes"]) and any("Share prices" in n for n in v["notes"])


def test_ac_18_10_amfi_file_parsed():
    """AC-18.10: AMFI's NAVAll.txt lines give each ISIN's NAV and date; headings and blank lines are skipped."""
    text = (
        "Scheme Code;ISIN Div Payout/ ISIN Growth;ISIN Div Reinvestment;Scheme Name;Net Asset Value;Date\n\n"
        "Open Ended Schemes(Equity Scheme - Flexi Cap Fund)\n\n"
        f"118955;{FUND_DIRECT};-;Sample Flexi Cap Fund - Direct Plan - Growth;2,100.5000;05-Dec-2026\n"
        f"120000;INF000000001;{FUND_REGULAR};Sample Fund - IDCW;110.25;05-Dec-2026\n"
        "130000;INF999999999;-;Not wanted;10;05-Dec-2026\n"
        "140000;INF888888888;-;Bad NAV;N.A.;05-Dec-2026\n"
    )
    got = navs.parse_nav_file(text, {FUND_DIRECT, FUND_REGULAR})
    assert got == {FUND_DIRECT: Price(value=2100.5, day="2026-12-05"), FUND_REGULAR: Price(value=110.25, day="2026-12-05")}


NAV_FILE_8 = (
    "Scheme Code;ISIN Div Payout/ ISIN Growth;ISIN Div Reinvestment;Scheme Name;Plan;Option;Net Asset Value;Date\n \n"
    "Open Ended Schemes(Equity Scheme - Flexi Cap Fund)\n \nSample Mutual Fund\n \n"
    f"118955;{FUND_DIRECT};-;Sample Flexi Cap Fund;Direct Plan;Growth Option;2100.5000;07-Dec-2026\n"
    f"120000;INF000000001;{FUND_REGULAR};Sample Fund;Regular Plan;IDCW Option;110.25;07-Dec-2026\n"
    "140000;INF888888888;-;Bad NAV;;;N.A.;07-Dec-2026\n"
)


def test_ac_18_10_amfi_eight_column_file_parsed():
    """AC-18.10 (changed CR-0018): AMFI's 8-column file (Plan and Option in their own columns) gives the same NAVs."""
    got = navs.parse_nav_file(NAV_FILE_8, {FUND_DIRECT, FUND_REGULAR})
    assert got == {FUND_DIRECT: Price(value=2100.5, day="2026-12-07"), FUND_REGULAR: Price(value=110.25, day="2026-12-07")}


def test_ac_18_10_unreadable_amfi_file_is_said_on_the_page():
    """AC-18.10 (changed CR-0018): a NAV file with no readable line (a new layout) is "can't be read", so the page says so
    and shows statement values, instead of quietly finding nothing; an 8-column file through the live adapter works."""
    import asyncio

    import httpx

    def serve(text):
        return httpx.MockTransport(lambda req: httpx.Response(200, text=text))

    navs.forget_cache()
    with pytest.raises(navs.NavsUnavailable):
        asyncio.run(navs.AmfiNavs(None, transport=serve("A;B;C;D;E;F;G;H\n<html>new layout</html>\n")).navs([FUND_DIRECT]))
    navs.forget_cache()
    got = asyncio.run(navs.AmfiNavs(None, transport=serve(NAV_FILE_8)).navs([FUND_DIRECT]))
    assert got == {FUND_DIRECT: Price(value=2100.5, day="2026-12-07")}
    navs.forget_cache()
    assert asyncio.run(navs.AmfiNavs(None, transport=serve(NAV_FILE_8)).navs(["INF00NOTHERE"])) == {}


# ---------- AC-18.11: the facts' maths ----------
def test_ac_18_11_facts_maths(client, pf):
    """AC-18.11: top 10 and their share, stocks above 10%, regular vs direct, funds per category, emergency months."""
    client.put("/api/admin/portfolio/goals", json={"monthly_expenses": 20000})
    client.post("/api/admin/portfolio/manual", json={"kind": "cash", "value": 30000, "as_of": "2026-11-20"})
    v = upload(client).json()
    f = v["facts"]
    total = v["totals"]["value"]
    assert len(f["top"]) == 8 and f["top"][0]["name"] == "TATA CONSULTANCY SERVICES LTD"
    assert f["top"][0]["pct"] == round(100 * 84000 / total, 1) and f["top_pct"] == pytest.approx(100, abs=0.5)
    assert [s["name"] for s in f["big_stocks"]] == ["TATA CONSULTANCY SERVICES LTD"]
    assert f["largest_stock_pct"] == round(100 * 84000 / total, 1)
    plans = f["plans"]
    assert plans["direct_count"] == 2 and plans["regular_count"] == 1 and plans["regular_value"] == 55000
    assert plans["regular_pct_of_funds"] == round(100 * 55000 / (52500 + 55000 + 30100), 1)
    cats = {c["category"]: c["count"] for c in f["categories"]}
    assert cats == {"Flexi Cap Fund": 2, "Liquid Fund": 1}
    em = f["emergency"]
    assert em["money"] == 30000 + 30100 and em["months"] == round(60100 / 20000, 1)


def test_ac_18_11_facts_unit_top_10_and_no_expenses():
    """AC-18.11: only 10 in the top list; no monthly expenses means no emergency months, with a hint."""
    lines = [
        portfolio.Line(
            id=str(i),
            name=f"Stock {i}",
            kind="share",
            asset="equity",
            source="Zerodha",
            value=100.0 + i,
            value_date="2026-11-25",
            value_from="market",
            old=False,
        )
        for i in range(14)
    ]
    f = portfolio.facts(lines, Goals())
    assert len(f.top) == 10 and f.top[0].name == "Stock 13" and f.big_stocks == []
    assert f.emergency.months is None and "monthly expenses" in f.emergency.note


# ---------- AC-18.12: goal settings ----------
def test_ac_18_12_goals_saved_and_checked(client, pf):
    """AC-18.12: age, years to goal, risk comfort and monthly expenses are kept; impossible values are refused."""
    r = client.put("/api/admin/portfolio/goals", json={"age": 38, "years_to_goal": 15, "risk": "medium", "monthly_expenses": 60000})
    assert r.status_code == 200 and r.json()["goals"] == {"age": 38, "years_to_goal": 15, "risk": "medium", "monthly_expenses": 60000}
    assert client.put("/api/admin/portfolio/goals", json={"age": 7}).status_code == 422
    assert client.put("/api/admin/portfolio/goals", json={"risk": "yolo"}).status_code == 422


# ---------- AC-18.13 to AC-18.17: the Gemini check-up ----------
def checkup(client):
    r = client.post("/api/admin/portfolio/checkup")
    assert r.status_code == 200, r.text
    return r.json()


def test_ac_18_13_gemini_request_holds_no_personal_fields(client, bk, pf):
    """AC-18.13: the request holds only numbers and goal settings: no holding names, ISINs, PAN or account numbers;
    Gemini only (Studio AI is never asked), with the portfolio model."""
    client.put("/api/admin/portfolio/goals", json={"age": 38, "years_to_goal": 15, "risk": "medium", "monthly_expenses": 60000})
    upload(client)
    bk.gem.answers = [CHECK_ANSWER]
    checkup(client)
    assert len(bk.gem.calls) == 1 and bk.studio.calls == []
    call = bk.gem.calls[0]
    assert call["model"] == ai_control.DEFAULT_MODEL
    sent = call["system"] + call["user"]
    _no_personal(sent)
    for name in (
        "TATA",
        "RELIANCE",
        "HDFC",
        "Parag",
        "NIFTY",
        "SBI PENSION",
        TCS,
        RIL,
        FUND_DIRECT,
        FUND_REGULAR,
        FUND_LIQUID,
        "INE",
        "INF",
    ):
        assert name not in call["user"], name
    data = json.loads(call["user"].split("\n", 1)[1])
    assert data["goals"] == {"age": 38, "years_to_goal": 15, "risk_comfort": "medium", "monthly_expenses_rupees": 60000}
    assert data["total_value_rupees"] > 0 and "mix_by_asset_pct" in data


def test_ac_18_14_three_parts_and_number_rule(client, bk, pf):
    """AC-18.14: three parts; a point whose number isn't in the input, or that says to buy or sell, is dropped; the label."""
    upload(client)
    v = view(client)
    total = v["totals"]["value"]
    largest = v["facts"]["largest_stock_pct"]
    answer = json.loads(json.dumps(CHECK_ANSWER))
    answer["right"][0]["number"] = str(v["by_asset"][0]["pct"])
    answer["suggestions"][0]["number"] = str(v["facts"]["plans"]["regular_pct_of_funds"])
    answer["suggestions"][1]["number"] = str(largest)
    answer["right"].append({"text": f"Your portfolio is worth Rs {total:,.0f}.", "number": f"{total:,.0f}", "about": "total_value_rupees"})
    bk.gem.answers = [answer]
    out = checkup(client)
    c = out["checkup"]
    assert [p["number"] for p in c["right"]] == [answer["right"][0]["number"], f"{total:,.0f}"]
    assert [p["number"] for p in c["attention"]] == ["1"]
    assert [p["number"] for p in c["suggestions"]] == [answer["suggestions"][0]["number"]]  # the "Sell ..." point is dropped
    assert c["dropped"] == 2 and out["checkup_state"]["label"] == "AI check-up for education, not investment advice."
    assert portfolio_ai.number_known("60.1%", [60.1]) and not portfolio_ai.number_known("about half", [50.0])


def test_ac_18_14_nothing_usable_is_an_error(client, bk, pf):
    """AC-18.14: when every point is dropped, no check-up is kept and the page says to try again."""
    upload(client)
    bk.gem.answers = [{"right": [{"text": "Buy more.", "number": "1", "about": "x"}], "attention": [], "suggestions": []}]
    out = checkup(client)
    assert out["checkup"] is None and out["checkup_state"]["reason"] == "no_answer"


def test_ac_18_15_kept_with_date_and_stale_after_upload(client, bk, pf):
    """AC-18.15: the latest check-up is kept with its date; reading the page doesn't run it again; a newer statement
    marks it out of date (the page then asks for a new one)."""
    upload(client)
    bk.gem.answers = [CHECK_ANSWER]
    c = checkup(client)["checkup"]
    assert c["at"] == "2026-11-25T09:00:00Z" and c["statement_date"] == "2026-11-30"
    calls = len(bk.gem.calls)
    v = view(client)
    assert v["checkup"]["at"] == c["at"] and not v["checkup_stale"] and len(bk.gem.calls) == calls
    pf.reader.parsed = nsdl_statement(day="31-Dec-2026")
    assert upload(client).json()["checkup_stale"] is True and len(bk.gem.calls) == calls


def test_ac_18_16_daily_limit_tokens_and_pause(client, bk, pf):
    """AC-18.16: a check-up counts one request towards the daily limit and its tokens; a 429 starts the 15-minute pause."""
    import asyncio

    upload(client)
    bk.gem.answers = [CHECK_ANSWER, gemini.GeminiError("spend_limit", "RESOURCE_EXHAUSTED", 429)]
    checkup(client)
    used = asyncio.run(bk.control.usage(ai_control.today_ist(NOW)))
    assert used.requests == 1 and used.input_tokens == 120 and used.output_tokens == 80
    out = checkup(client)
    assert out["checkup_state"]["reason"] == "paused" and "15 minutes" in out["checkup_state"]["message"]
    assert asyncio.run(bk.control.load(ai_control.PAUSE_KEY))["until"]
    assert out["checkup"] is not None  # the earlier one stays


def test_ac_18_16_portfolio_model_box(client, bk, pf):
    """AC-18.16: the AI settings screen saves the portfolio model and switch; the check-up uses that model; a save from
    the older screen (no portfolio fields) keeps them."""
    r = client.put("/api/admin/ai", json={"backup_on": True, "model": "gemini-3.5-flash-lite", "daily_limit": 200,
                                          "portfolio_on": True, "portfolio_model": "gemini-3.5-flash"})  # fmt: skip
    assert r.status_code == 200 and r.json()["portfolio_model"] == "gemini-3.5-flash" and r.json()["portfolio_ready"] is True
    r = client.put("/api/admin/ai", json={"backup_on": False, "model": "gemini-3.5-flash-lite", "daily_limit": 200})
    assert r.json()["portfolio_model"] == "gemini-3.5-flash" and r.json()["portfolio_on"] is True
    assert (
        client.put("/api/admin/ai", json={"backup_on": True, "model": "x", "daily_limit": 1, "portfolio_model": "Bad Model!"}).status_code
        == 422
    )
    upload(client)
    ai_control.forget_cache()
    bk.gem.answers = [CHECK_ANSWER]
    checkup(client)
    assert bk.gem.calls[-1]["model"] == "gemini-3.5-flash"  # the feed's backup switch being off doesn't stop the check-up


@pytest.mark.parametrize("why", ["no_key", "switched_off", "paused", "daily_limit"])
def test_ac_18_17_no_checkup_but_facts_shown(client, bk, pf, monkeypatch, why):
    """AC-18.17: when Gemini isn't set up, is off, paused or over the limit, the page still shows the facts and says why."""
    import asyncio

    upload(client)
    if why == "no_key":
        bk.gem = None  # no backend: like no GEMINI_API_KEY
        app_mod.app.dependency_overrides[app_mod.get_backup] = lambda: app_mod.backup.Backup(bk.control, None, clock=bk.clock)
    elif why == "switched_off":
        asyncio.run(ai_control.write(bk.control, ai_control.SETTINGS_KEY, {"portfolio_on": False}))
    elif why == "paused":
        asyncio.run(ai_control.write(bk.control, ai_control.PAUSE_KEY, {"until": "2026-11-25T09:15:00Z", "reason": "429", "at": "x"}))
    else:
        asyncio.run(ai_control.write(bk.control, ai_control.SETTINGS_KEY, {"daily_limit": 0}))
    v = view(client)
    assert v["checkup_state"]["ready"] is False and v["checkup_state"]["reason"] == why and v["checkup_state"]["message"]
    out = checkup(client)
    assert out["checkup"] is None and out["checkup_state"]["reason"] == why
    assert out["facts"]["top"] and out["totals"]["value"] > 0
    if bk.gem is not None:
        assert bk.gem.calls == []


def test_ac_18_17_no_data_no_checkup(client, bk, pf):
    """AC-18.17: with nothing uploaded or entered, there is nothing to check and Gemini isn't asked."""
    out = checkup(client)
    assert not out["has_data"] and out["checkup_state"]["reason"] == "no_data" and bk.gem.calls == []


# ---------- AC-18.18: only in the account database ----------
def test_ac_18_18_not_in_device_copy_or_logs(client, bk, pf, caplog):
    """AC-18.18: nothing of the portfolio reaches the synced device copy or a log line (not the password either)."""
    caplog.set_level(logging.DEBUG)
    upload(client, password="Secret-PW-42")
    bk.gem.answers = [CHECK_ANSWER]
    checkup(client)
    logs = "\n".join(r.getMessage() for r in caplog.records)
    for s in ("Secret-PW-42", "TATA", "RELIANCE", "HDFC", TCS, FUND_DIRECT, "84000", "52500"):
        assert s not in logs, s
    state = client.get("/api/me/state").json()
    assert "TATA" not in json.dumps(state) and "portfolio" not in json.dumps(state).lower()


def test_ac_18_18_postgres_round_trip(pg_admin_url):
    """AC-18.18: the founder's row in the account database (table distill_portfolio): saved, read back, deleted."""
    import asyncio

    import psycopg

    with psycopg.connect(pg_admin_url, autocommit=True) as conn:
        conn.execute("drop table if exists distill_portfolio")
    store = portfolio.PostgresPortfolio(pg_admin_url)
    st = cas.from_depository(nsdl_statement())
    p = portfolio.replace_statement(portfolio.Portfolio(), st.holdings, st.date, st.kind, NOW)

    async def go():
        await store.save("u_admin", p)
        back = await store.load("u_admin")
        await store.delete("u_admin")
        return back, await store.load("u_admin")

    back, gone = asyncio.run(go())
    assert back == p and gone is None


# ---------- AC-18.19: everything else as before ----------
def test_ac_18_19_ai_settings_saved_before_still_load(client, bk):
    """AC-18.19: AI settings saved by v0.11 (no portfolio fields) still load, with the portfolio defaults."""
    import asyncio

    asyncio.run(ai_control.write(bk.control, ai_control.SETTINGS_KEY, {"backup_on": False, "model": "gemini-2.5-flash", "daily_limit": 50}))
    r = client.get("/api/admin/ai").json()
    assert r["backup_on"] is False and r["model"] == "gemini-2.5-flash" and r["daily_limit"] == 50
    assert r["portfolio_on"] is True and r["portfolio_model"] == ai_control.DEFAULT_MODEL


def test_ac_18_19_feed_backup_still_follows_its_own_switch(bk):
    """AC-18.19: the feed's Gemini backup still uses its own switch and model, not the portfolio's."""
    import asyncio

    from distill import studio_ai

    asyncio.run(ai_control.write(bk.control, ai_control.SETTINGS_KEY, {"backup_on": False, "portfolio_model": "gemini-3.5-flash"}))
    b = bk.make()
    with pytest.raises(studio_ai.AIUnavailable):
        asyncio.run(b.ask(system="s", user="u", schema={}, max_tokens=10))
    asyncio.run(ai_control.write(bk.control, ai_control.SETTINGS_KEY, {"backup_on": True, "portfolio_model": "gemini-3.5-flash"}))
    ai_control.forget_cache()
    asyncio.run(bk.make().ask(system="s", user="u", schema={}, max_tokens=10))
    assert bk.gem.calls[-1]["model"] == ai_control.DEFAULT_MODEL


def test_ac_18_3_decimal_inputs_become_numbers():
    """AC-18.3: casparser's decimals become plain numbers in what is kept."""
    st = cas.from_depository(nsdl_statement())
    assert all(isinstance(h.units, float) and isinstance(h.value, float) for h in st.holdings)
    assert Decimal("1") == 1
