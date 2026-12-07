"""Distill API (FastAPI). Every route is under /api; the React interface calls it."""

from __future__ import annotations

import asyncio
import logging
import os
from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from . import (
    ai_control,
    ai_test,
    backup,
    cas,
    catalog,
    feeds,
    gemini,
    market,
    navs,
    portfolio,
    portfolio_ai,
    sharing,
    sources,
    store,
    studio_ai,
    studio_auth,
)
from . import detail as detail_mod
from . import reader as reader_mod
from .curator import Curator, card_from_raw, curate, headline_card
from .models import (
    CurateBatchItem,
    CurateBatchRequest,
    CurateBatchResponse,
    CurateRequest,
    CurateResponse,
    MergeRequest,
    MergeResponse,
    RefreshRequest,
    RefreshResponse,
    Section,
    StateResponse,
    UserState,
)
from .rules import iso, merge_cards, merge_states, upgrade_watchlist
from .selection import select_for_ai

VERSION = "0.1.0"
logging.basicConfig(level=logging.INFO)
log = logging.getLogger("distill.app")

app = FastAPI(title="Distill API", version=VERSION, docs_url="/api/docs", openapi_url="/api/openapi.json")
# Studio AI's own status moves to /api/ai/studio-status; Distill's /api/ai/status (below) also counts the backup (AC-15.4).
studio_ai.install(app, status_path="/api/ai/studio-status")

SourceFactory = Callable[..., list[sources.NewsSource]]  # (sections, keywords, *, entries, off)


# ---------- dependencies (replaced in tests) ----------
def get_source_factory() -> SourceFactory:
    return sources.default_sources


def get_curator() -> Curator | None:
    """Studio AI, with Gemini standing in when it doesn't answer (US-15); plain Studio AI without GEMINI_API_KEY."""
    return backup.live_curator()


def get_detailer() -> detail_mod.Detailer | None:
    return backup.live_detailer()


def get_backup() -> backup.Backup:
    """The backup AI's state and limits (US-15, added CR-0013)."""
    return backup.live_backup()


def get_studio_status():
    """Studio AI's quick status (the shared kit), for /api/ai/status and the admin screen."""
    return studio_ai.status


def get_studio_ping():
    """The Studio AI test button's one tiny request (US-16, added CR-0014)."""
    return ai_test.studio_ping


def get_reader() -> reader_mod.ArticleReader:
    return reader_mod.live_reader()


def get_store() -> store.Store | None:
    return store.live_store()


def get_user_id(request: Request) -> str | None:
    """Whose data this is: the Studio Accounts person signed in to Distill, or None."""
    claims = studio_auth.optional_user(request)
    return str(claims["sub"]) if claims and claims.get("sub") else None


def get_market() -> market.MarketData | None:
    return market.live_market()


def get_user_role(request: Request) -> str | None:
    """The person's Studio Accounts role for Distill ("admin" is the founder), or None when signed out."""
    claims = studio_auth.optional_user(request)
    return str(claims.get("role") or "") or None if claims else None


def get_sharing() -> sharing.SharingStore:
    """The founder's switch for sharing Zerodha prices (AC-14.9, added CR-0012)."""
    return sharing.live_sharing()


def get_catalog() -> catalog.CatalogStore:
    """The founder's news source list (CR-0010)."""
    return catalog.live_catalog()


def get_feed_checker() -> catalog.Checker:
    """Checks a feed address from the server before it is saved (AC-12.3)."""
    return catalog.check_feed


def get_service_probe():
    """Asks GDELT or a keyed service once, for the admin screen's "Check all now"."""
    return probe_service


async def probe_service(entry: catalog.SourceEntry) -> catalog.FeedCheck:
    env = dict(os.environ)
    keyed = {"guardian": sources.Guardian, "newsdata": sources.NewsData, "currents": sources.Currents, "marketaux": sources.Marketaux}
    if entry.kind == "gdelt":
        src: sources.NewsSource = sources.Gdelt(["India"])
    elif entry.kind in keyed and env.get(entry.key_env() or ""):
        src = keyed[entry.kind](env[entry.key_env() or ""], "India", "india")
    else:
        return catalog.FeedCheck(False, code="needs_key", message="Needs a key")
    import httpx

    async with httpx.AsyncClient(timeout=httpx.Timeout(catalog.CHECK_SECONDS), headers={"User-Agent": sources.USER_AGENT}) as client:
        try:
            got = await asyncio.wait_for(src.fetch(client), catalog.CHECK_SECONDS)
        except TimeoutError:
            return catalog.FeedCheck(False, code="timeout", message=catalog.REASONS["timeout"])
        except httpx.HTTPStatusError as exc:
            return catalog.FeedCheck(False, code="blocked", message=catalog.blocked_status(exc.response.status_code))
        except (httpx.HTTPError, ValueError, KeyError, TypeError):
            return catalog.FeedCheck(False, code="unreachable", message=catalog.REASONS["unreachable"])
    return catalog.FeedCheck(
        bool(got), stories=len(got), code="" if got else "no_stories", message="" if got else catalog.REASONS["no_stories"]
    )


def now() -> datetime:
    return datetime.now(UTC)


# ---------- errors ----------
def _error(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse({"error": {"code": code, "message": message}}, status_code=status, headers={"Cache-Control": "no-store"})


@app.exception_handler(HTTPException)
async def _http_error(_request, exc: HTTPException):
    if isinstance(exc.detail, dict) and "code" in exc.detail:
        return _error(exc.status_code, exc.detail["code"], exc.detail.get("message", ""))
    return _error(exc.status_code, "http_error", str(exc.detail))


@app.exception_handler(RequestValidationError)
async def _invalid(_request, exc: RequestValidationError):
    first = exc.errors()[0] if exc.errors() else {}
    where = ".".join(str(p) for p in first.get("loc", [])[1:])
    return _error(422, "invalid_request", f"{where}: {first.get('msg', 'invalid')}" if where else "The request was not valid.")


# ---------- routes ----------
@app.get("/api/health")
async def health():
    return {
        "status": "ok",
        "version": VERSION,
        "ai_configured": studio_ai.configured(),
        "sync_configured": store.configured(),
        "market_configured": market.configured(),
    }


@app.get("/api/sections", response_model=list[Section])
async def list_sections():
    return feeds.SECTIONS


def _clean_topics(sections: Sequence[str], keywords: Sequence[str]) -> tuple[list[str], list[str]]:
    secs = [s for s in dict.fromkeys(sections) if s in feeds.SECTION_IDS]
    if not secs:
        raise HTTPException(422, detail={"code": "no_sections", "message": "Pick at least one section."})
    kws = [k.strip()[:60] for k in dict.fromkeys(keywords) if k and k.strip()]
    return secs, kws


@app.post("/api/feed/refresh", response_model=RefreshResponse)
async def refresh(
    body: RefreshRequest,
    make_sources: Annotated[SourceFactory, Depends(get_source_factory)],
    curator: Annotated[Curator | None, Depends(get_curator)],
    sources_list: Annotated[catalog.CatalogStore, Depends(get_catalog)],
    user_id: Annotated[str | None, Depends(get_user_id)],
):
    """Gather news for the reader's topics and pick at most 15 new stories for AI (US-2).

    The app then curates them one by one with /api/feed/curate to show progress; `curate: true`
    does both in one call.
    """
    sections, keywords = _clean_topics(body.sections, body.keywords)
    entries = await catalog.entries_for_refresh(sources_list)  # AC-12.10: the built-in list if it can't be read
    off = body.sources_off if user_id else []  # AC-12.8: signed-out visitors and the demo use every active source
    result = await sources.fetch_all(make_sources(sections, keywords, entries=entries, off=off))
    articles = select_for_ai(result.articles, keywords=keywords, known_urls=body.known_urls, now=now())
    fetched_at = iso(now())
    out = RefreshResponse(articles=articles, failed_sources=result.failed, fetched_at=fetched_at)
    if body.curate and articles and isinstance(curator, backup.RoutedCurator):
        batch = await _curate_batch(articles, sections, keywords, curator, fetched_at)  # AC-15.6: one Gemini call
        if batch.mode != "studio":
            out.cards = [r.card for r in batch.results if r.card is not None]
            statuses = {r.ai_status for r in batch.results}
            out.ai_status = next((s for s in ("offline", "not_configured", "error") if s in statuses), "ok")
            return out
    if body.curate:
        done = await asyncio.gather(*(curate(a, sections, keywords, curator, fetched_at=fetched_at) for a in articles))
        out.cards = [c for c, _ in done if c is not None]
        statuses = {s for _, s in done}
        out.ai_status = next((s for s in ("offline", "not_configured", "error") if s in statuses), "ok")
    return out


@app.post("/api/feed/curate", response_model=CurateResponse)
async def curate_one(body: CurateRequest, curator: Annotated[Curator | None, Depends(get_curator)]):
    """Curate one article into a card (US-3). Never fails because AI is offline: it answers a headline-only card."""
    card, status = await curate(body.article, body.sections, body.keywords, curator, fetched_at=iso(now()))
    return CurateResponse(card=card, ai_status=status)


async def _curate_batch(
    articles: Sequence, sections: Sequence[str], keywords: Sequence[str], curator: Curator | None, fetched_at: str
) -> CurateBatchResponse:
    if not isinstance(curator, backup.RoutedCurator):
        return CurateBatchResponse(mode="studio")  # no backup set up: story by story, exactly as before
    mode, answers = await curator.judge_batch(articles, sections, keywords)
    if mode == "studio":
        return CurateBatchResponse(mode="studio")
    results: list[CurateBatchItem] = []
    for a in articles:
        if mode in ("offline", "error"):
            card, status = headline_card(a, mode, fetched_at), mode
        elif a.id in answers:
            card, status = card_from_raw(a, answers[a.id], "gemini", fetched_at=fetched_at)
        else:  # AC-15.6: missing from the reply: a headline-only card, with no extra call
            card, status = headline_card(a, "error", fetched_at), "error"
        results.append(CurateBatchItem(article_id=a.id, card=card, ai_status=status))
    return CurateBatchResponse(mode=mode, results=results)  # type: ignore[arg-type]


@app.post("/api/feed/curate-batch", response_model=CurateBatchResponse)
async def curate_batch(body: CurateBatchRequest, curator: Annotated[Curator | None, Depends(get_curator)]):
    """AC-15.6 (added CR-0013): while Studio AI answers, "studio" and nothing else (the app then curates story by story,
    as before); while Gemini stands in, every story from one refresh in one call. Never fails because an AI is away."""
    sections = [s for s in dict.fromkeys(body.sections) if s in feeds.SECTION_IDS]
    keywords = [k.strip()[:60] for k in dict.fromkeys(body.keywords) if k and k.strip()]
    return await _curate_batch(body.articles, sections, keywords, curator, iso(now()))


@app.get("/api/ai/status")
async def ai_status(b: Annotated[backup.Backup, Depends(get_backup)], studio_status: Annotated[Callable, Depends(get_studio_status)]):
    """The app's offline note (AC-3.5): online while Studio AI or the backup can answer (AC-15.4). Same shape as before."""
    if b.possible():
        ready, _ = await b.gemini_ready()
        if ready:
            return JSONResponse({"configured": True, "online": True}, headers={"Cache-Control": "no-store"})
    s = await studio_status(quick=True)
    return JSONResponse(
        {"configured": bool(s["configured"]) or b.possible(), "online": bool(s["online"])}, headers={"Cache-Control": "no-store"}
    )


@app.post("/api/feed/detail", response_model=detail_mod.DetailResponse)
async def detail_one(
    body: detail_mod.DetailRequest,
    reader: Annotated[reader_mod.ArticleReader, Depends(get_reader)],
    detailer: Annotated[detail_mod.Detailer | None, Depends(get_detailer)],
):
    """The detailed summary of one story in the feed (US-13): read its article page, summarise it, keep only the summary.

    Never fails because a page can't be read or the AI is away: it answers a status the app shows calmly instead.
    """
    return await detail_mod.detail(body, reader, detailer)


@app.post("/api/feed/merge", response_model=MergeResponse)
async def merge(body: MergeRequest):
    """Apply expiry and replacement to a set of cards (US-6). Works without the account database."""
    return MergeResponse(cards=merge_cards(body.cards, body.new_cards, now()))


def _sync_target(user_id: str | None, data: store.Store | None) -> tuple[str, store.Store]:
    if data is None:
        raise HTTPException(409, detail={"code": "sync_not_set_up", "message": "Sync isn't set up yet; everything is kept on this device."})
    if not user_id:
        raise HTTPException(
            409,
            detail={"code": "sync_needs_signin", "message": "Sign in to sync across devices; for now everything is kept on this device."},
        )
    return user_id, data


@app.get("/api/me/state", response_model=StateResponse)
async def read_state(user_id: Annotated[str | None, Depends(get_user_id)], data: Annotated[store.Store | None, Depends(get_store)]):
    uid, st = _sync_target(user_id, data)
    try:
        saved = await st.load(uid) or UserState()
    except store.StoreUnavailable as exc:
        raise HTTPException(503, detail={"code": "data_offline", "message": "Saved on this device, will sync later."}) from exc
    t = now()
    # AC-10.12: a watchlist saved by v0.4.0 is upgraded as it is read
    saved = saved.model_copy(update={"cards": merge_cards(saved.cards, [], t), "watchlist": upgrade_watchlist(saved.watchlist)})
    return StateResponse(state=saved, synced_at=iso(t))


@app.put("/api/me/state", response_model=StateResponse)
async def write_state(
    body: UserState,
    user_id: Annotated[str | None, Depends(get_user_id)],
    data: Annotated[store.Store | None, Depends(get_store)],
):
    """Sync this device's copy with the account: both are combined and saved in one step (AC-6.5, AC-6.6, AC-7.1, AC-7.5)."""
    uid, st = _sync_target(user_id, data)
    t = now()
    try:
        merged = await st.sync(uid, lambda stored: merge_states(stored, body, t))
    except store.StoreUnavailable as exc:
        raise HTTPException(503, detail={"code": "data_offline", "message": "Saved on this device, will sync later."}) from exc
    return StateResponse(state=merged, synced_at=iso(t))


# ---------- prices (US-9, added CR-0005) ----------
def _market(data: market.MarketData | None) -> market.MarketData:
    if data is None:  # AC-9.10
        raise HTTPException(409, detail={"code": "market_not_set_up", "message": "Price source not set up yet."})
    return data


def _market_offline(exc: Exception) -> HTTPException:
    return HTTPException(503, detail={"code": "market_offline", "message": "Prices can't be reached right now."})


MarketDep = Annotated[market.MarketData | None, Depends(get_market)]
RoleDep = Annotated[str | None, Depends(get_user_role)]
SharingDep = Annotated[sharing.SharingStore, Depends(get_sharing)]


async def _share(role: str | None, store_: sharing.SharingStore) -> bool:
    """AC-9.8 (changed CR-0012): only a signed-in person who isn't the founder needs the switch read."""
    return bool(role) and not market.is_founder(role) and await sharing.share_kite(store_)


@app.get("/api/market/search", response_model=list[market.InstrumentOut])
async def market_search(data: MarketDep, role: RoleDep, shares: SharingDep, q: str = "", group: str = ""):
    """AC-9.1, AC-9.8, AC-10.5, AC-14.6: instruments matching a symbol or name (optionally one group: gold, india, us,
    currency), each with its kind and tidy name; Zerodha items for the people AC-9.8 allows."""
    try:
        return await market.search(_market(data), q, role, group or None, share=await _share(role, shares))
    except market.MarketUnavailable as exc:
        raise _market_offline(exc) from exc


@app.post("/api/market/watch", response_model=market.WatchResponse)
async def market_watch(body: market.WatchRequest, data: MarketDep, role: RoleDep, shares: SharingDep):
    """AC-9.3: tell the Market Gateway which keys are wanted (the only market write, AC-9.13)."""
    if len(body.keys) > market.MAX_WATCH:
        raise HTTPException(422, detail={"code": "too_many", "message": f"You can watch up to {market.MAX_WATCH} items."})
    try:
        return await market.watch(_market(data), body.keys, role, now(), share=await _share(role, shares))
    except market.MarketUnavailable as exc:
        raise _market_offline(exc) from exc


@app.get("/api/market/prices", response_model=market.PricesResponse)
async def market_prices(data: MarketDep, role: RoleDep, shares: SharingDep, keys: str = ""):
    """AC-9.4 to AC-9.8, AC-14.1, AC-14.2: the latest prices for the watchlist (with rupee prices), one request for all items."""
    wanted = [k for k in keys.split(",") if k.strip()]
    if len(wanted) > market.MAX_WATCH:
        raise HTTPException(422, detail={"code": "too_many", "message": f"You can watch up to {market.MAX_WATCH} items."})
    try:
        result = await market.prices(_market(data), wanted, role, now(), share=await _share(role, shares))
    except market.MarketUnavailable as exc:
        raise _market_offline(exc) from exc
    return JSONResponse(result.model_dump(mode="json"), headers={"Cache-Control": "no-store"})


@app.get("/api/market/history", response_model=market.HistoryResponse)
async def market_history(data: MarketDep, role: RoleDep, shares: SharingDep, keys: str = "", range: str = "1d"):
    """AC-14.7, AC-14.8 (added CR-0012): price history for the trend graphs (1d, 1w or 1m), for the items this person may see."""
    wanted = [k for k in keys.split(",") if k.strip()]
    if len(wanted) > market.MAX_WATCH:
        raise HTTPException(422, detail={"code": "too_many", "message": f"You can watch up to {market.MAX_WATCH} items."})
    try:
        result = await market.history(_market(data), wanted, range, role, now(), share=await _share(role, shares))
    except market.MarketUnavailable as exc:
        raise _market_offline(exc) from exc
    return JSONResponse(result.model_dump(mode="json"), headers={"Cache-Control": "no-store"})


@app.get("/api/feeds/check")
async def check_feeds():
    """Ask every default feed once and report which answer with stories (the build's feed check).

    Run on a preview or by the founder; it is behind the same sign-in as the rest of the app.
    """
    seen: dict[str, sources.RssFeed] = {}
    for section, lst in feeds.RSS_FEEDS.items():
        for name, url in lst:
            seen.setdefault(url, sources.RssFeed(name, url, section))
    for s in feeds.SECTIONS:
        url = feeds.google_news_section_url(s.id)
        seen.setdefault(url, sources.RssFeed(f"Google News {s.name}", url, s.id, via="google-news"))

    async def one(src: sources.RssFeed, client) -> dict:
        try:
            got = await asyncio.wait_for(src.fetch(client), sources.TIMEOUT_SECONDS)
            return {"name": src.name, "url": src.url, "ok": len(got) > 0, "stories": len(got), "error": "" if got else "empty"}
        except Exception as exc:  # report every failure, whatever it is
            return {"name": src.name, "url": src.url, "ok": False, "stories": 0, "error": type(exc).__name__}

    import httpx

    async with httpx.AsyncClient(
        timeout=httpx.Timeout(sources.TIMEOUT_SECONDS), follow_redirects=True, headers={"User-Agent": sources.USER_AGENT}
    ) as client:
        results = await asyncio.gather(*(one(s, client) for s in seen.values()))
    return {"checked": len(results), "ok": sum(r["ok"] for r in results), "feeds": sorted(results, key=lambda r: (r["ok"], r["name"]))}


# ---------- news sources (US-12, added CR-0010) ----------
CatalogDep = Annotated[catalog.CatalogStore, Depends(get_catalog)]
CheckerDep = Annotated[catalog.Checker, Depends(get_feed_checker)]


class PersonSource(BaseModel):
    id: str
    name: str
    sections: list[str]
    kind: str


class PersonSources(BaseModel):
    sources: list[PersonSource]


@app.get("/api/sources", response_model=PersonSources)
async def person_sources(sources_list: CatalogDep):
    """AC-12.6, AC-12.9: the active sources a reader can switch on or off (paused, removed and key-less ones aren't listed)."""
    entries = await catalog.entries_for_refresh(sources_list)
    env = dict(os.environ)
    listed = [e for e in entries if not e.paused and not e.needs_key(env)]
    return PersonSources(sources=[PersonSource(id=e.id, name=e.name, sections=e.sections, kind=e.kind) for e in listed])


class AdminSource(catalog.SourceEntry):
    can_remove: bool = True
    missing_key: bool = False
    key_name: str | None = None  # the Vercel variable that switches a keyed service on


class AdminSources(BaseModel):
    sources: list[AdminSource]
    checked_at: str | None = None
    saved_in_database: bool


class NewSource(BaseModel):
    name: str = Field(max_length=200)
    url: str = Field(max_length=500)
    sections: list[str] = Field(max_length=12)


class SourceChange(BaseModel):
    name: str | None = Field(default=None, max_length=200)
    url: str | None = Field(default=None, max_length=500)
    sections: list[str] | None = Field(default=None, max_length=12)
    paused: bool | None = None


def require_admin(role: RoleDep) -> str:
    """AC-12.1: the News sources screen and its API are for Distill's admin role only."""
    if role is None:
        raise HTTPException(401, detail={"code": "signin_required", "message": "Sign in as the Distill admin to manage news sources."})
    if role != "admin":
        raise HTTPException(403, detail={"code": "admin_only", "message": "Only the Distill admin can manage news sources."})
    return role


AdminDep = Annotated[str, Depends(require_admin)]


def _admin_view(cat: catalog.Catalog) -> AdminSources:
    env = dict(os.environ)
    out = [AdminSource(**e.model_dump(), can_remove=e.removable, missing_key=e.needs_key(env), key_name=e.key_env()) for e in cat.sources]
    return AdminSources(sources=out, checked_at=cat.checked_at, saved_in_database=store.configured())


def _list_offline(exc: Exception) -> HTTPException:
    return HTTPException(
        503,
        detail={
            "code": "sources_offline",
            "message": "The source list can't be reached right now. Nothing was changed; try again in a moment.",
        },
    )


def _rejected(exc: catalog.SourceRejected) -> HTTPException:
    return HTTPException(exc.status, detail={"code": exc.code, "message": exc.message})


def _duplicate(cat: catalog.Catalog, url: str, except_id: str | None = None) -> None:
    for e in cat.sources:
        if e.id != except_id and e.url and catalog.same_address(e.url, url):
            raise catalog.SourceRejected("duplicate", f"{catalog.REASONS['duplicate']} ({e.name}).", 409)


async def _checked(checker: catalog.Checker, url: str) -> catalog.FeedCheck:
    problem = catalog.address_problem(url)
    if problem:
        raise catalog.SourceRejected(problem, catalog.REASONS[problem])
    result = await checker(url)
    if not result.ok:
        raise catalog.SourceRejected(result.code or "check_failed", result.message or "The feed didn't pass the check.")
    return result


@app.get("/api/admin/sources", response_model=AdminSources)
async def admin_sources(_: AdminDep, sources_list: CatalogDep):
    try:
        return _admin_view(await sources_list.load())
    except catalog.CatalogUnavailable as exc:
        raise _list_offline(exc) from exc


@app.post("/api/admin/sources", response_model=AdminSources, status_code=201)
async def add_source(body: NewSource, _: AdminDep, sources_list: CatalogDep, checker: CheckerDep):
    """AC-12.3: a new feed is checked from the server first; only one that answers with stories is saved."""
    try:
        name = catalog.clean_name(body.name)
        sections = catalog.clean_sections(body.sections)
        url = body.url.strip()
        current = await sources_list.load()
        _duplicate(current, url)
        if len(current.sources) >= catalog.MAX_SOURCES:
            raise catalog.SourceRejected("too_many", f"The list holds at most {catalog.MAX_SOURCES} sources. Remove one first.")
        result = await _checked(checker, url)
        t = now()

        def change(cat: catalog.Catalog) -> catalog.Catalog:
            _duplicate(cat, url)
            entry = catalog.SourceEntry(id=catalog.rss_id(url), name=name, url=url, sections=sections, added_at=iso(t), updated_at=iso(t))
            entry.check = catalog.recorded(entry, result, t)
            while cat.get(entry.id):  # the same address in another spelling never collides
                entry.id += "x"
            return cat.model_copy(update={"sources": [*cat.sources, entry], "updated_at": iso(t)})

        saved = await sources_list.update(change)
    except catalog.SourceRejected as exc:
        raise _rejected(exc) from exc
    except catalog.CatalogUnavailable as exc:
        raise _list_offline(exc) from exc
    catalog.forget_cache()
    return _admin_view(saved)


@app.patch("/api/admin/sources/{source_id}", response_model=AdminSources)
async def change_source(source_id: str, body: SourceChange, _: AdminDep, sources_list: CatalogDep, checker: CheckerDep):
    """AC-12.4, AC-12.5: edit a source (a new address is checked first), or pause and resume it."""
    try:
        current = await sources_list.load()
        entry = current.get(source_id)
        if entry is None:
            raise catalog.SourceRejected("not_found", "That source isn't in the list any more. Reload the page.", 404)
        update: dict = {}
        if body.name is not None:
            update["name"] = catalog.clean_name(body.name)
        result: catalog.FeedCheck | None = None
        if entry.kind == "rss":
            if body.sections is not None:
                update["sections"] = catalog.clean_sections(body.sections)
            if body.url is not None and not catalog.same_address(body.url, entry.url):
                url = body.url.strip()
                _duplicate(current, url, except_id=entry.id)
                result = await _checked(checker, url)
                update["url"] = url
            elif body.url is not None:
                update["url"] = body.url.strip()
        elif body.sections is not None or (body.url is not None and body.url.strip() != entry.url):
            raise catalog.SourceRejected("fixed_source", f"{entry.name} is built in: only its name can be changed, and it can be paused.")
        if body.paused is not None:
            update["paused"] = body.paused
        t = now()

        def change(cat: catalog.Catalog) -> catalog.Catalog:
            target = cat.get(source_id)
            if target is None:
                raise catalog.SourceRejected("not_found", "That source isn't in the list any more. Reload the page.", 404)
            if "url" in update and not catalog.same_address(update["url"], target.url):
                _duplicate(cat, update["url"], except_id=source_id)
            new = target.model_copy(update={**update, "updated_at": iso(t)})
            if result is not None:
                new.check = catalog.recorded(new, result, t)
            if "paused" in update and not update["paused"]:
                new.note = ""
            return cat.model_copy(update={"sources": [new if s.id == source_id else s for s in cat.sources], "updated_at": iso(t)})

        saved = await sources_list.update(change)
    except catalog.SourceRejected as exc:
        raise _rejected(exc) from exc
    except catalog.CatalogUnavailable as exc:
        raise _list_offline(exc) from exc
    catalog.forget_cache()
    return _admin_view(saved)


@app.delete("/api/admin/sources/{source_id}", response_model=AdminSources)
async def remove_source(source_id: str, _: AdminDep, sources_list: CatalogDep):
    """AC-12.5: remove a source (the screen asks to confirm first). Google News and GDELT can only be paused."""
    t = now()

    def change(cat: catalog.Catalog) -> catalog.Catalog:
        target = cat.get(source_id)
        if target is None:
            raise catalog.SourceRejected("not_found", "That source isn't in the list any more. Reload the page.", 404)
        if not target.removable:
            raise catalog.SourceRejected("not_removable", f"{target.name} can be paused but not removed.", 409)
        return cat.model_copy(update={"sources": [s for s in cat.sources if s.id != source_id], "updated_at": iso(t)})

    try:
        saved = await sources_list.update(change)
    except catalog.SourceRejected as exc:
        raise _rejected(exc) from exc
    except catalog.CatalogUnavailable as exc:
        raise _list_offline(exc) from exc
    catalog.forget_cache()
    return _admin_view(saved)


@app.post("/api/admin/sources/check", response_model=AdminSources)
async def check_sources(_: AdminDep, sources_list: CatalogDep, checker: CheckerDep, probe: Annotated[Callable, Depends(get_service_probe)]):
    """AC-12.2: ask every source that is on once (8-second limit each, all at once) and keep each one's result."""
    try:
        current = await sources_list.load()
    except catalog.CatalogUnavailable as exc:
        raise _list_offline(exc) from exc
    env = dict(os.environ)
    todo = [e for e in current.sources if not e.paused and not e.needs_key(env)]

    async def one(e: catalog.SourceEntry) -> catalog.FeedCheck:
        try:
            if e.kind == "rss":
                return await checker(e.url)
            if e.kind == "google-news":
                return await checker(feeds.google_news_section_url("world"))
            return await probe(e)
        except Exception:
            return catalog.FeedCheck(False, code="unreachable", message=catalog.REASONS["unreachable"])

    results = dict(zip([e.id for e in todo], await asyncio.gather(*(one(e) for e in todo)), strict=True))
    t = now()

    def change(cat: catalog.Catalog) -> catalog.Catalog:
        updated = [s.model_copy(update={"check": catalog.recorded(s, results[s.id], t)}) if s.id in results else s for s in cat.sources]
        return cat.model_copy(update={"sources": updated, "checked_at": iso(t)})

    try:
        saved = await sources_list.update(change)
    except catalog.CatalogUnavailable as exc:
        raise _list_offline(exc) from exc
    return _admin_view(saved)


# ---------- sharing Zerodha prices (AC-14.9, added CR-0012) ----------
class MarketSharing(BaseModel):
    share_kite: bool
    updated_at: str | None = None
    saved_in_database: bool


class SharingChange(BaseModel):
    share_kite: bool


def _sharing_offline(exc: Exception) -> HTTPException:
    return HTTPException(
        503, detail={"code": "sharing_offline", "message": "The setting can't be reached right now. Nothing was changed; try again."}
    )


@app.get("/api/admin/market-sharing", response_model=MarketSharing)
async def read_market_sharing(_: AdminDep, shares: SharingDep):
    """AC-14.9: the founder's switch "Share Zerodha prices with other users" (On unless switched Off)."""
    try:
        v = await shares.load()
    except sharing.SharingUnavailable as exc:
        raise _sharing_offline(exc) from exc
    return MarketSharing(share_kite=v.share_kite, updated_at=v.updated_at, saved_in_database=store.configured())


@app.put("/api/admin/market-sharing", response_model=MarketSharing)
async def change_market_sharing(body: SharingChange, _: AdminDep, shares: SharingDep):
    """AC-14.9: flip the switch; it applies within 30 seconds on every server, with no release."""
    try:
        v = await sharing.change(shares, body.share_kite, now())
    except sharing.SharingUnavailable as exc:
        raise _sharing_offline(exc) from exc
    return MarketSharing(share_kite=v.share_kite, updated_at=v.updated_at, saved_in_database=store.configured())


# ---------- AI settings: the backup AI (US-15, added CR-0013) ----------
class AdminAiToday(BaseModel):
    day: str
    requests: int
    daily_limit: int
    input_tokens: int
    output_tokens: int
    thinking_tokens: int
    stories: int


class AdminAiStudio(BaseModel):
    configured: bool
    online: bool
    skipped_until: str | None = None


class AdminAi(BaseModel):
    backup_on: bool
    model: str
    daily_limit: int
    updated_at: str | None = None
    key_set: bool
    key_hint: str
    ready: bool
    not_ready_reason: str
    paused_until: str | None = None
    pause_reason: str = ""
    last_error: str = ""
    last_error_at: str | None = None
    last_ok_at: str | None = None
    today: AdminAiToday
    studio: AdminAiStudio
    saved_in_database: bool
    # AC-18.16 (added CR-0016): the portfolio check-up's switch and model
    portfolio_on: bool = True
    portfolio_model: str = ai_control.DEFAULT_MODEL
    portfolio_ready: bool = False
    portfolio_not_ready_reason: str = ""


class AdminAiChange(BaseModel):
    backup_on: bool
    model: str = Field(min_length=3, max_length=64)
    daily_limit: int = Field(ge=0, le=ai_control.MAX_DAILY_LIMIT)
    # Optional, so a screen from v0.11 (without the Portfolio model box) keeps what is saved (AC-18.19)
    portfolio_on: bool | None = None
    portfolio_model: str | None = Field(default=None, min_length=3, max_length=64)


def _ai_settings_offline(exc: Exception) -> HTTPException:
    return HTTPException(
        503,
        detail={"code": "ai_settings_offline", "message": "The AI settings can't be reached right now. Nothing was changed; try again."},
    )


BackupDep = Annotated[backup.Backup, Depends(get_backup)]


async def _admin_ai(b: backup.Backup, studio_status) -> AdminAi:
    control = b.control
    try:
        s = await ai_control.settings(control)
        pause = await control.load(ai_control.PAUSE_KEY) or {}
        status = await control.load(ai_control.STATUS_KEY) or {}
        skip = await control.load(ai_control.SKIP_KEY) or {}
        day = ai_control.today_ist(now())
        used = await control.usage(day)
    except ai_control.ControlUnavailable as exc:
        raise _ai_settings_offline(exc) from exc
    ready, why = await b.gemini_ready()
    p_ready, p_why = await b.gemini_ready("portfolio")
    until = ai_control.parse_iso(pause.get("until"))
    active_pause = until is not None and until > now()
    skip_until = ai_control.parse_iso(skip.get("until"))
    try:
        st = await studio_status(quick=True, timeout=backup.STUDIO_CHECK_SECONDS)
    except Exception:
        st = {"configured": studio_ai.configured(), "online": False}
    return AdminAi(
        backup_on=s.backup_on,
        model=s.model,
        daily_limit=s.daily_limit,
        updated_at=s.updated_at,
        key_set=bool(gemini.api_key()),
        key_hint=gemini.key_hint(),
        ready=ready,
        not_ready_reason=why,
        paused_until=pause.get("until") if active_pause else None,
        pause_reason=str(pause.get("reason") or "") if active_pause else "",
        last_error=str(status.get("last_error") or ""),
        last_error_at=status.get("last_error_at"),
        last_ok_at=status.get("last_ok_at"),
        today=AdminAiToday(
            day=used.day,
            requests=used.requests,
            daily_limit=s.daily_limit,
            input_tokens=used.input_tokens,
            output_tokens=used.output_tokens,
            thinking_tokens=used.thinking_tokens,
            stories=used.stories,
        ),
        studio=AdminAiStudio(
            configured=bool(st.get("configured")),
            online=bool(st.get("online")),
            skipped_until=skip.get("until") if skip_until and skip_until > now() else None,
        ),
        saved_in_database=store.configured(),
        portfolio_on=s.portfolio_on,
        portfolio_model=s.portfolio_model,
        portfolio_ready=p_ready,
        portfolio_not_ready_reason=p_why,
    )


@app.get("/api/admin/ai", response_model=AdminAi)
async def read_admin_ai(_: AdminDep, b: BackupDep, studio_status: Annotated[Callable, Depends(get_studio_status)]):
    """AC-15.9 to AC-15.12: the AI settings screen (admin only, the same sign-in rule as News sources)."""
    return await _admin_ai(b, studio_status)


@app.put("/api/admin/ai", response_model=AdminAi)
async def change_admin_ai(body: AdminAiChange, _: AdminDep, b: BackupDep, studio_status: Annotated[Callable, Depends(get_studio_status)]):
    """AC-15.9, AC-15.10, AC-15.8: the backup switch, the model name and the daily limit; they apply at once on this server
    and within 30 seconds on the others, with no release."""
    try:
        current = await ai_control.settings(b.control)
    except ai_control.ControlUnavailable as exc:
        raise _ai_settings_offline(exc) from exc
    try:
        value = ai_control.AiSettings(
            backup_on=body.backup_on,
            model=body.model,
            daily_limit=body.daily_limit,
            updated_at=iso(now()),
            portfolio_on=current.portfolio_on if body.portfolio_on is None else body.portfolio_on,
            portfolio_model=current.portfolio_model if body.portfolio_model is None else body.portfolio_model,
        )
    except ValueError as exc:
        msg = "Use the model's code from Google's docs, like gemini-3.5-flash-lite (letters, digits, dots and dashes)."
        raise HTTPException(422, detail={"code": "bad_model", "message": msg}) from exc
    try:
        await ai_control.write(b.control, ai_control.SETTINGS_KEY, value.model_dump(mode="json"))
    except ai_control.ControlUnavailable as exc:
        raise _ai_settings_offline(exc) from exc
    return await _admin_ai(b, studio_status)


# ---------- AI settings: the "Test connection" buttons (US-16, added CR-0014) ----------
@app.post("/api/admin/ai/test/{target}", response_model=ai_test.AiTestResult)
async def test_ai_connection(target: ai_test.Target, _: AdminDep, b: BackupDep, ping: Annotated[Callable, Depends(get_studio_ping)]):
    """AC-16.1 to AC-16.6: one tiny request to Studio AI or Gemini; OK and how long, or why not in plain words.
    Admin only; at most one test every 10 seconds per button; the Gemini test ignores the switch, the pause and the daily
    limit and never starts a pause; the key is never in the answer."""
    at = b.clock()
    try:
        await ai_test.claim(b.control, target, at)
    except ai_test.TooSoon as exc:
        wait = max(1, int(exc.wait + 0.999))
        return JSONResponse(
            {"error": {"code": "too_soon", "message": f"One test every 10 seconds. Try again in {wait} s.", "retry_after": wait}},
            status_code=429,
            headers={"Cache-Control": "no-store", "Retry-After": str(wait)},
        )
    result = await (ai_test.check_studio(at, ping) if target == "studio" else ai_test.check_gemini(b, at))
    return JSONResponse(result.model_dump(mode="json"), headers={"Cache-Control": "no-store"})


# ---------- My Portfolio (US-18, added CR-0016): the founder only ----------
def get_portfolio_store() -> portfolio.PortfolioStore:
    return portfolio.live_store()


def get_statement_reader() -> cas.StatementReader:
    return cas.live_reader()


def get_navs() -> navs.NavSource:
    return navs.live_navs()


def require_portfolio_admin(role: RoleDep, user_id: Annotated[str | None, Depends(get_user_id)]) -> str:
    """AC-18.1: the page, its links and its data are for the Distill admin only; the row is the admin's own."""
    if role is None or not user_id:
        raise HTTPException(401, detail={"code": "signin_required", "message": "Sign in as the Distill admin to see My Portfolio."})
    if role != "admin":
        raise HTTPException(403, detail={"code": "admin_only", "message": "My Portfolio is only for the Distill admin."})
    return user_id


OwnerDep = Annotated[str, Depends(require_portfolio_admin)]
PortfolioDep = Annotated[portfolio.PortfolioStore, Depends(get_portfolio_store)]


class PortfolioGroup(BaseModel):
    id: str
    name: str
    value: float
    lines: list[portfolio.Line]


class CheckupState(BaseModel):
    ready: bool
    reason: str = ""
    message: str = ""
    label: str = portfolio_ai.LABEL


class PortfolioView(BaseModel):
    has_data: bool
    statement_date: str | None
    statement_kind: str
    uploaded_at: str | None
    changes: list[portfolio.Change]
    totals: portfolio.Totals
    by_asset: list[portfolio.Share]
    by_source: list[portfolio.Share]
    groups: list[PortfolioGroup]
    manual: list[portfolio.ManualEntry]
    facts: portfolio.Facts
    goals: portfolio.Goals
    checkup: portfolio.CheckUp | None
    checkup_stale: bool
    checkup_state: CheckupState
    notes: list[str]
    saved_in_database: bool


def _portfolio_offline(exc: Exception) -> HTTPException:
    return HTTPException(
        503, detail={"code": "portfolio_offline", "message": "Your portfolio can't be reached right now. Nothing was changed; try again."}
    )


async def _load_portfolio(data: portfolio.PortfolioStore, owner: str) -> portfolio.Portfolio:
    try:
        return await data.load(owner) or portfolio.Portfolio()
    except portfolio.PortfolioUnavailable as exc:
        raise _portfolio_offline(exc) from exc


async def _save_portfolio(data: portfolio.PortfolioStore, owner: str, p: portfolio.Portfolio) -> None:
    try:
        await data.save(owner, p)
    except portfolio.PortfolioUnavailable as exc:
        raise _portfolio_offline(exc) from exc


async def _today_prices(p: portfolio.Portfolio, mk: market.MarketData | None, nav_src: navs.NavSource, at: datetime):
    """AC-18.10: market prices for shares and ETFs, AMFI NAVs for funds; when either can't be read, the statement values."""
    notes: list[str] = []
    prices: dict[str, portfolio.Price] = {}
    keys = sorted({k for h in p.holdings if h.kind in ("share", "etf") and (k := portfolio.market_key(h))})
    if keys:
        if mk is None:
            notes.append("Share prices aren't set up here, so shares show their statement value and date.")
        else:
            try:
                rows, _beat = await mk.prices(keys)
                for k, row in rows.items():
                    if row.price and row.price > 0 and (row.currency or "INR").upper() == "INR" and row.as_of:
                        prices[k] = portfolio.Price(value=float(row.price), day=portfolio.today_ist(row.as_of).isoformat())
            except market.MarketUnavailable:
                notes.append("Share prices can't be reached right now, so shares show their statement value and date.")
    nav_map: dict[str, portfolio.Price] = {}
    isins = sorted({h.isin for h in p.holdings if h.kind == "fund" and h.isin})
    if isins:
        try:
            nav_map = await nav_src.navs(isins)
        except navs.NavsUnavailable:
            notes.append("Today's fund prices (AMFI) can't be read right now, so funds show their statement value and date.")
    return prices, nav_map, notes


def _groups(lines: list[portfolio.Line]) -> list[PortfolioGroup]:
    out = []
    for gid, name, kinds in portfolio.KIND_GROUPS:
        items = sorted((x for x in lines if x.kind in kinds), key=lambda x: -x.value)
        if items:
            out.append(PortfolioGroup(id=gid, name=name, value=round(sum(x.value for x in items), 2), lines=items))
    return out


async def _view(p: portfolio.Portfolio, b: backup.Backup, mk, nav_src, extra_notes: Sequence[str] = ()):
    at = now()
    prices, nav_map, notes = await _today_prices(p, mk, nav_src, at)
    lines = portfolio.value_lines(p, prices, nav_map, at)
    t = portfolio.totals(lines)
    by_asset = portfolio.mix(lines, "asset")
    by_source = portfolio.mix(lines, "source")
    f = portfolio.facts(lines, p.goals)
    ready, why = await b.gemini_ready("portfolio")
    has = bool(lines)
    if not has:
        ready, why = False, "no_data"
    state = CheckupState(ready=ready, reason=why, message="" if ready else portfolio_ai.REASONS.get(why, "The AI check-up can't run now."))
    return PortfolioView(
        has_data=has, statement_date=p.statement_date, statement_kind=p.statement_kind, uploaded_at=p.uploaded_at, changes=p.changes,
        totals=t, by_asset=by_asset, by_source=by_source, groups=_groups(lines), manual=p.manual, facts=f, goals=p.goals,
        checkup=p.checkup, checkup_stale=p.checkup_stale, checkup_state=state, notes=[*extra_notes, *notes],
        saved_in_database=bool(portfolio.database_url()),
    )  # fmt: skip


def _no_store(view: PortfolioView, status: int = 200) -> JSONResponse:
    return JSONResponse(view.model_dump(mode="json"), status_code=status, headers={"Cache-Control": "no-store"})


MarketOptDep = Annotated[market.MarketData | None, Depends(get_market)]
NavsDep = Annotated[navs.NavSource, Depends(get_navs)]


@app.get("/api/admin/portfolio", response_model=PortfolioView)
async def read_portfolio(owner: OwnerDep, data: PortfolioDep, b: BackupDep, mk: MarketOptDep, nav_src: NavsDep):
    """AC-18.8 to AC-18.11: the page, valued today."""
    return _no_store(await _view(await _load_portfolio(data, owner), b, mk, nav_src))


@app.post("/api/admin/portfolio/statement", response_model=PortfolioView)
async def upload_statement(
    request: Request, owner: OwnerDep, data: PortfolioDep, b: BackupDep, mk: MarketOptDep, nav_src: NavsDep,
    reader: Annotated[cas.StatementReader, Depends(get_statement_reader)],
):  # fmt: skip
    """AC-18.2 to AC-18.5: the body is the password (URL-encoded) on the first line, then the PDF's bytes. Both are read in
    memory only and never kept or logged; at most 4 MB."""
    from urllib.parse import unquote

    body = bytearray()
    async for chunk in request.stream():
        body.extend(chunk)
        if len(body) > cas.MAX_BYTES + 4096:
            raise HTTPException(413, detail={"code": "too_big", "message": cas.MESSAGES["too_big"]})
    head, sep, pdf = bytes(body).partition(b"\n")
    del body
    if not sep or len(head) > 4096:
        raise HTTPException(422, detail={"code": "not_pdf", "message": cas.MESSAGES["not_pdf"]})
    password = unquote(head.decode("utf-8", "replace")).strip()
    if len(pdf) > cas.MAX_BYTES:
        raise HTTPException(413, detail={"code": "too_big", "message": cas.MESSAGES["too_big"]})
    try:
        st = await asyncio.to_thread(reader.read, pdf, password)
    except cas.StatementUnreadable as exc:
        raise HTTPException(422, detail={"code": exc.code, "message": exc.message}) from None
    finally:
        password = ""
        del pdf
    p = await _load_portfolio(data, owner)
    try:
        p = portfolio.replace_statement(p, st.holdings, st.date, st.kind, now())
    except portfolio.OlderStatement as exc:
        msg = f"This statement is dated {exc.given}, older than the one already kept ({exc.kept}). Nothing was changed."
        raise HTTPException(409, detail={"code": "older_statement", "message": msg}) from None
    await _save_portfolio(data, owner, p)
    log.info("portfolio statement read: %s, %d holdings", st.kind, len(st.holdings))
    return _no_store(await _view(p, b, mk, nav_src))


class ManualIn(BaseModel):
    kind: portfolio.ManualKind
    label: str = Field(default="", max_length=60)
    value: float = Field(ge=0, le=1e11)
    as_of: str = Field(min_length=10, max_length=10)
    invested: float | None = Field(default=None, ge=0, le=1e11)
    my_monthly: float | None = Field(default=None, ge=0, le=1e8)
    employer_monthly: float | None = Field(default=None, ge=0, le=1e8)


def _manual(entry_id: str, body: ManualIn) -> portfolio.ManualEntry:
    try:
        return portfolio.ManualEntry(id=entry_id, **body.model_dump())
    except ValueError as exc:
        raise HTTPException(422, detail={"code": "bad_date", "message": "Use a date like 2026-12-01."}) from exc


@app.post("/api/admin/portfolio/manual", response_model=PortfolioView, status_code=201)
async def add_manual(body: ManualIn, owner: OwnerDep, data: PortfolioDep, b: BackupDep, mk: MarketOptDep, nav_src: NavsDep):
    """AC-18.6: add EPF, NPS, an FD, PPF, gold or cash."""
    p = await _load_portfolio(data, owner)
    if len(p.manual) >= portfolio.MAX_MANUAL:
        raise HTTPException(422, detail={"code": "too_many", "message": f"Up to {portfolio.MAX_MANUAL} entries."})
    p = p.model_copy(update={"manual": [*p.manual, _manual(portfolio.new_id(body.kind), body)], "updated_at": iso(now())})
    await _save_portfolio(data, owner, p)
    return _no_store(await _view(p, b, mk, nav_src), 201)


@app.put("/api/admin/portfolio/manual/{entry_id}", response_model=PortfolioView)
async def edit_manual(entry_id: str, body: ManualIn, owner: OwnerDep, data: PortfolioDep, b: BackupDep, mk: MarketOptDep, nav_src: NavsDep):
    """AC-18.6: edit an entry."""
    p = await _load_portfolio(data, owner)
    if not any(m.id == entry_id for m in p.manual):
        raise HTTPException(404, detail={"code": "not_found", "message": "That entry isn't there any more."})
    manual = [_manual(entry_id, body) if m.id == entry_id else m for m in p.manual]
    p = p.model_copy(update={"manual": manual, "updated_at": iso(now())})
    await _save_portfolio(data, owner, p)
    return _no_store(await _view(p, b, mk, nav_src))


@app.delete("/api/admin/portfolio/manual/{entry_id}", response_model=PortfolioView)
async def delete_manual(entry_id: str, owner: OwnerDep, data: PortfolioDep, b: BackupDep, mk: MarketOptDep, nav_src: NavsDep):
    """AC-18.6: delete an entry."""
    p = await _load_portfolio(data, owner)
    p = p.model_copy(update={"manual": [m for m in p.manual if m.id != entry_id], "updated_at": iso(now())})
    await _save_portfolio(data, owner, p)
    return _no_store(await _view(p, b, mk, nav_src))


@app.put("/api/admin/portfolio/goals", response_model=PortfolioView)
async def set_goals(body: portfolio.Goals, owner: OwnerDep, data: PortfolioDep, b: BackupDep, mk: MarketOptDep, nav_src: NavsDep):
    """AC-18.12: age, years to goal, risk comfort and monthly expenses."""
    p = await _load_portfolio(data, owner)
    p = p.model_copy(update={"goals": body, "updated_at": iso(now())})
    await _save_portfolio(data, owner, p)
    return _no_store(await _view(p, b, mk, nav_src))


@app.post("/api/admin/portfolio/checkup", response_model=PortfolioView)
async def portfolio_checkup(owner: OwnerDep, data: PortfolioDep, b: BackupDep, mk: MarketOptDep, nav_src: NavsDep):
    """AC-18.13 to AC-18.17: one Gemini check-up of the numbers (never Studio AI). When it can't run, the page still
    answers, with the reason in `checkup_state`."""
    p = await _load_portfolio(data, owner)
    view = await _view(p, b, mk, nav_src)
    if not view.has_data:
        return _no_store(view)
    ready, why = await b.gemini_ready("portfolio")
    if not ready:
        view.checkup_state = CheckupState(ready=False, reason=why, message=portfolio_ai.REASONS.get(why, "The AI check-up can't run now."))
        return _no_store(view)
    facts_in = portfolio_ai.check_input(view.totals, view.by_asset, view.by_source, view.facts, p.goals)
    try:
        result = await portfolio_ai.run_checkup(b, facts_in, p.statement_date)
    except portfolio_ai.CheckFailed as exc:
        ready, why = await b.gemini_ready("portfolio")
        reason = exc.reason if exc.reason != "no_answer" or ready else why
        view.checkup_state = CheckupState(ready=ready, reason=reason, message=portfolio_ai.REASONS.get(reason, "The AI check-up failed."))
        return _no_store(view)
    p = await _load_portfolio(data, owner)  # anything saved meanwhile stays
    p = p.model_copy(update={"checkup": result, "checkup_stale": False, "updated_at": iso(now())})
    await _save_portfolio(data, owner, p)
    view.checkup, view.checkup_stale = result, False
    ready, why = await b.gemini_ready("portfolio")
    view.checkup_state = CheckupState(ready=ready, reason=why, message="" if ready else portfolio_ai.REASONS.get(why, ""))
    return _no_store(view)


@app.delete("/api/admin/portfolio")
async def delete_portfolio(owner: OwnerDep, data: PortfolioDep, confirm: str = ""):
    """AC-18.7: everything goes (holdings, entries, goals, check-up), only with confirm=yes."""
    if confirm != "yes":
        raise HTTPException(422, detail={"code": "confirm_needed", "message": "Confirm to delete all your portfolio data."})
    try:
        await data.delete(owner)
    except portfolio.PortfolioUnavailable as exc:
        raise _portfolio_offline(exc) from exc
    log.info("portfolio data deleted")
    return JSONResponse({"deleted": True}, headers={"Cache-Control": "no-store"})
