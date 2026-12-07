# Distill: Build plan

For CR-0001 (first version), with CR-0002 (account database on Neon) at the end.

## Stack
Tier R: React 18 + Vite + TypeScript interface; FastAPI (Python 3.12) under `/api` in one Vercel project in Singapore (`sin1`). Studio Accounts sign-in through `middleware.js`; Studio AI through `backend/distill/studio_ai.py`. See [ADR-0002](../adr/0002-stack.md).

## File layout
```
api/index.py                 Vercel entry (FastAPI app)
backend/distill/app.py       routes
backend/distill/feeds.py     sections and default feeds (founder's list)
backend/distill/sources.py   NewsSource adapters: RSS, Google News, GDELT, Guardian, NewsData, Currents, Marketaux
backend/distill/selection.py keyword filter, duplicates, the 15-story cap
backend/distill/curator.py   Curator adapter (Studio AI) and card checks
backend/distill/prompts.py   the AI prompt and answer schema
backend/distill/rules.py     expiry, replacement and sync merge
backend/distill/store.py     Store adapter: Postgres on Neon (live, CR-0002) and memory (tests)
src/                         React app: state.tsx, screens/, components/
data-server/                 no longer used (CR-0002); kept for history
tests/api/                   pytest acceptance tests;  src/__tests__/  Vitest acceptance tests
```

## How each user story is met
| Story | Approach | Files |
|---|---|---|
| US-1 Choose topics | Section grid and keyword chips; topics kept on the device and synced to the account | `src/screens/Topics.tsx`, `src/state.tsx`, `/api/me/state` |
| US-2 Fetch matching news | All sources in parallel, 8 s each, failures named; keyword filter; URL and 0.8 word-overlap duplicates; sections take turns up to 15 | `sources.py`, `selection.py`, `/api/feed/refresh` |
| US-3 AI curation | One Studio AI call per story with a JSON schema; relevance < 0.5 dropped; summary and points trimmed; numbers checked against the text; offline gives headline cards | `curator.py`, `prompts.py`, `/api/feed/curate` |
| US-4 Card feed that ends | Newest-first cards, chart for 2+ figures in one unit, "You're up to date", auto refresh after 3 hours | `src/screens/Feed.tsx`, `src/components/` |
| US-5 Post detail | Hash route `#/post/<id>`, safe outbound link, expired state | `src/screens/Post.tsx` |
| US-6 Save, expire, replace | Device copy pruned on load; server rules for expiry, same-story replacement and sync merge (later save choice wins); pending sync retried on the next request | `rules.py`, `store.py`, `src/state.tsx`, `data-server/` |

## Risks and how they are handled
- **Function time limit (120 s):** the app curates one story per request (`/api/feed/curate`), so no request waits for all 15; each AI call has a 75-second limit.
- **AI offline:** headline-only cards, a banner, and nothing else blocked.
- **Data server off:** the browser copy is the working copy; changes are marked pending and sent with the next request that reaches the server.
- **Feeds change or die:** failures are listed per refresh; `/api/feeds/check` reports every feed so dead ones can be dropped in `feeds.py`.
- **Wrong numbers from a small model:** only numbers that appear in the headline or snippet are kept.
- **First release, so no existing data to migrate.** The device copy carries `version: 1` and is read defensively, so later changes can upgrade it.

## CR-0002: Keep topics and saved cards in each person's account (Neon)
- **What:** replace the home-server `PostgrestStore` with `PostgresStore` (`psycopg` 3, async) reading `DATABASE_URL`; create `distill_user_state` when missing; do the sync's read, merge and save in one transaction with the row locked; remove `DATA_ENDPOINT` and `DATA_GATEWAY_KEY`; mark `data-server/` as no longer used. Nothing in the interface changes except one tooltip that named the data server.
- **Existing users' data:** the stored shape is unchanged (one `UserState` JSON document per person, `version: 1`), and every device keeps its own copy first, so each device sends its topics and saved cards up on its first sync. The home data server never ran in production, so nothing has to be copied. AC-7.6 proves a v0.1.0 row reads unchanged.
- **Previews and tests:** `DATABASE_URL` is set for Production only, so previews stay device-only; tests use the memory store, plus a throwaway local Postgres for the database tests.
- **Risks:** Neon waking from idle (8-second connect limit; the device copy covers it); two cold starts creating the table at once (advisory lock); simultaneous syncs (row lock, AC-7.5).

## CR-0003: "AI is offline" note stays after the AI is back (bug fix)
- **Cause:** the note was derived from the cards on screen, and headline-only stories were sent as "known URLs", so they were never curated again.
- **Fix:** the device keeps an `aiOnline` signal set by the live `/api/ai/status` check (on open and every minute) and by each refresh's result; the Feed shows the note only when it is `false`. Headline-only cards are left out of `known_urls`; the curated card keeps the old card's id and `fetched_at`; both merges prefer an AI summary over a headline-only copy of the same id.
- **Existing data:** no stored shape changes; data saved by v0.2.0 loads as before (the new tests seed it).

## CR-0004: Published times and a feed that stays fresh (feature)
- **What:** Indian-time publish labels on cards and the post (`time.ts`, `WhenPublished`); feed ordered by publish time; automatic refresh while the Feed is open and visible (30-second check, 15-minute threshold, visibility and focus events, at most one automatic try per 15 minutes); a device-only list of links the AI has judged, sent as known links; `replaced_at` set by `merge_cards` when a newer card replaces one the reader had; the Feed holds new cards while the reader is scrolled down and shows a "N new" pill.
- **Existing data:** `replaced_at` is optional, so cards saved by v0.2.1 on devices and in the account database read unchanged (tested). The synced device copy keeps its shape; the seen list is a separate key, and losing it only means a story may be judged again.
- **AI load:** each automatic refresh sends only stories not judged before (at most 15, as before); while the AI is offline, headline-only cards are made without it and upgraded later.
- **Risks:** a story replaced while the reader is scrolled down stays on screen until the pill is tapped (saving it then has no effect; it is already replaced); a source's wrong publish time shows as given.

## CR-0005: Price watchlist from the shared market database (feature)
- **What:** `backend/distill/market.py` (the `MarketData` adapter: `PostgresMarket` on `MARKET_DATABASE_URL`, `FakeMarket` for tests; search, watch, prices; the label, paused and founder-only rules); three routes (`/api/market/search`, `/api/market/watch`, `/api/market/prices`); `UserState.watchlist` merged newest-wins; the React `Prices` component (folded list at the top of the Feed and a Prices tab): search and add, remove, move up and down, refresh timer by market hours (`src/markets.ts`), news cards that mention an item, the information-only note and the MetalCharts credit.
- **Existing data:** `watchlist` is optional with an empty default, so account copies and device copies saved by v0.3.0 read unchanged (tested); a device still running v0.3.0 sends no watchlist, which never wins over a stored one (its `updated_at` is empty).
- **Safety:** the market adapter only knows four table names and writes only `watch_symbols`; Zerodha (`kite`) items are filtered out on the server for anyone but the founder (Studio Accounts role admin); no new keys besides `MARKET_DATABASE_URL`.
- **Risks:** until the Market Gateway runs, the live app shows "Price source not set up yet"; the gateway fetches only in market hours, so at night and at weekends a quiet gateway shows "Markets closed, prices from the last close" (AC-9.15); exchange holidays aren't in the clock, so on a holiday a quiet gateway still says "Prices paused".

## CR-0006: Watchlist page and pinned prices strip (feature)
- **What:** in `backend/distill/market.py`: categories (`category_of`, the gateway's column first), groups, tidy and short names (`names.py`), the market calendar with a clock fallback (`calendar.py`), one-connection snapshot (prices, heartbeat, calendar), feature detection for `instruments.category` and `market_calendar` (every 10 minutes), search by group with the gold kinds kept apart, and the limit raised to 20. In `models.py` and `rules.py`: watchlist version 2 (`more`, `pinned`, `strip`) and its migration. In the React app: a shared price reader (`src/prices.tsx`), the pinned strip (`components/Strip.tsx`), the Watchlist page (`screens/Watchlist.tsx`), the Add sheet (`components/AddSheet.tsx`), the item detail (`screens/Item.tsx`), the calm-state rules and type copy (`src/watch.ts`), and the Watchlist tab in the navigation. The folded Prices panel on the Feed is removed.
- **Existing users' data:** the v0.4.0 watchlist (`keys`, `updated_at`) is upgraded on load by a versioned migration (`upgrade_watchlist` in Python, `upgradeWatchlist` in TypeScript): the first 6 items are pinned, so the Feed still shows them on top, and the strip is on every screen. `keys` keeps the first 10 items and `more` holds items 11 to 20, so v0.4.0 (which allows 10 and ignores unknown fields) can still read a v0.5.0 copy, and a rollback stays safe. A device still on v0.4.0 sends a watchlist without `more`, `pinned` and `strip`; when its change is newer, its `keys` win and the stored `more`, `pinned` and `strip` are kept. Tests load v0.4.0-shaped account and device copies.
- **Gateway versions:** works with the gateway as released (v0.1.0: no `category`, no `market_calendar`) and with E1. A calendar row that no longer fits the clock (state open after its close time, or closed after its next opening) is replaced by the clock, so a gateway that stopped before the weekend can't make Distill say "paused".
- **Safety:** the founder-only rule is unchanged and covers `MCX:GOLDM` and Sovereign Gold Bonds (both `kite`); the market adapter still writes only `watch_symbols`; `market_calendar` is read only.
- **Risks:** without the gateway's calendar, exchange holidays are unknown (a quiet gateway on an NSE holiday in market hours still shows amber); Sovereign Gold Bond and gold fund names come from Zerodha and AMFI and are only title-cased; dragging is for mouse and pen, phones use the up and down buttons.

## CR-0007: Gold search keeps the fixed gold rows (bug fix B6)
- **Cause:** the search reads 100 matching rows ordered by symbol; over 100 bond, ETF and fund rows say "gold" and sort before `XAU`, so gold spot was never read.
- **Fix:** in `market.search`, on a gold search, look up `MCX:GOLDM` and `GOLD:XAU_USD` by key (the existing `instruments()` read) and put them first, after an exact symbol match, when every typed word is in their names; the SQL and the fake list bonds after the other gold rows. The founder-only filter runs afterwards, unchanged.
- **Existing users' data:** untouched. No stored shape, route or contract changes; a rollback to v0.5.0 stays safe.

## CR-0008: A smoother look, a theme switch and AI-drawn story diagrams (feature E7)
- **What:** the "Night desk" look in `src/styles.css` (new token values under the same names, glass cards, topic colours, Sora headlines from `@fontsource/sora`); a theme module (`src/theme.ts`: apply, remember on the device, `theme-color`) and a header switch (System, Light, Dark) saved with the account settings (`theme_changed_at`, newer wins in `rules.merge_state`); an inline script in `index.html` that sets `data-theme` before React starts; the AI's `cover` and `visual` fields in `prompts.py`, checked in `backend/distill/visuals.py` (numbers must be in the text, sizes and counts limited, failed diagrams dropped); `Card.cover` and `Card.visual` in `models.py` and `types.ts`; a `Diagram` component (bars, change, trend, steps; compact and full) and a cover band on cards and the post; chips with section icons.
- **Existing users' data:** only optional fields are added. Cards without `cover` and `visual` show the topic's cover colour and the key-figure chart as before; settings without `theme_changed_at` count as older than any choice made on v0.6.0, so a device still on v0.5.1 can't flip a newer theme back; v0.5.1 ignores the new fields (Pydantic and the device copy keep unknown fields harmlessly), so a rollback stays safe. Tests seed v0.5.1-shaped cards and settings.
- **AI load:** no extra AI calls: the cover and diagram come in the same answer as the summary. The answer is a little longer (about 60 to 150 more tokens).
- **Risks:** the 9B model may pick a weak diagram or none; the checks drop bad numbers, and a story without a diagram looks as it does today with the new cover. Older cards (made before the release) have no AI theme until they are replaced.

## CR-0009: Don't show "Prices paused" because of Gold spot (bug fix B8)
- **Cause:** `priceNotices` counted gold spot (open by the clock on weekdays) as an open market, so the gateway's planned overnight quiet showed as "Prices paused".
- **Fix:** leave gold spot out of the open markets for the paused note; add gold's own price time to the calm note, or a gold-only calm note while the gateway rests.
- **Existing users' data:** untouched. Interface-only; no stored shape, route or contract changes; a rollback to v0.6.0 stays safe.

## CR-0010: News sources: master list in admin, on/off per person in Settings (feature E9)

- **List (AC-12.1, AC-12.10):** `catalog.py` holds `SourceEntry`/`Catalog`, `builtin_catalog()` from `feeds.py`, `MemoryCatalog` and `PostgresCatalog` (table `distill_settings`, key `news_sources`, locked read-modify-write), a one-minute cache for refreshes and the built-in fallback. See ADR-0007.
- **Feeds (AC-12.5, AC-12.7, AC-12.8):** `sources.default_sources(..., entries, off)` builds from the list, leaving out paused and switched-off sources; `/api/feed/refresh` passes the person's `sources_off` only when signed in.
- **Admin API (AC-12.1 to AC-12.5):** `/api/admin/sources` list, add, edit, pause, remove, check-all; admin role only; `check_feed()` refuses private addresses, then needs an RSS/Atom answer with at least one story within 8 seconds.
- **Person (AC-12.6, AC-12.9):** `/api/sources`; `settings.sources_off` and `sources_changed_at`, newest wins (`newer_sources`); Settings screen with switches grouped by section and the empty-section warning.
- **Keeping existing data working:** two optional settings fields; the built-in list reproduces v0.6.1's sources exactly (tested); v0.6.1 ignores the new fields and table, so a rollback is safe.

## CR-0011: Detailed story summaries in bullet points (feature E10)

- **Reading the article (AC-13.1, AC-13.4):** `reader.py`: `HttpArticleReader` fetches the page on the server (8 s, 2 MB, 4 redirects checked against private addresses, Google News links refused) and keeps the article paragraphs; under 400 characters is unreadable. See ADR-0008.
- **Writing the summary (AC-13.1, AC-13.2, AC-13.5, AC-13.6):** `detail.py` with `StudioAIDetailer` and the detail prompt and schema in `prompts.py`; points and sentences with numbers the article doesn't state are dropped; at most 10 points and 5 sentences.
- **Route (AC-13.3, AC-13.9):** `POST /api/feed/detail` answers `ready`, `unavailable`, `offline`, `not_configured` or `error`, never the article text, and reads nothing when the AI isn't set up.
- **Background (AC-13.8, AC-13.9):** `state.tsx` `prepareDetails`: after open and after each refresh, one card at a time, newest first; stops while the AI is offline or the server can't be reached; keeps the answer in the card and syncs it.
- **Screens (AC-13.5 to AC-13.7):** `PointSlides` (slides of 3 to 4, arrows, swipe, arrow keys, dots) on feed cards; every point in the full view; the longer summary on Saved cards; the two notes.
- **Keeping existing data working (AC-13.10):** four optional card fields with defaults; v0.7.0 cards show their short summary; server and device merges keep a detailed summary from either copy; v0.7.0 ignores the new fields, so a rollback is safe.

## CR-0012: Prices in rupees first, with a trend graph (feature E11)
- **Rupees (AC-14.1 to AC-14.4):** `market.prices()` adds `FX:USDINR` to the same snapshot read when a dollar item is shown; `usable_rate()` keeps a positive, finite rate (a last rate with an error still counts); `in_rupees()` fills `price_inr`, `prev_close_inr`, `change_inr`; the answer carries `fx`. Interface: `rupees.ts` (`shown()`, `rupeeChange()`, `rateText()`), `money()` writes "₹" with Indian grouping.
- **The rate as an item (AC-14.5, AC-14.6):** `names.py` category `fx`, group `currency`, market `FX`; `with_currency()` adds the row on a currency search or the Currency filter; `watch.ts` copy, badge FX, and FX never counted as an open or closed market.
- **History (AC-14.7, AC-14.8):** `GET /api/market/history` (`market.history()`: per-market "today", 7 or 30 days, thinned to 160); `PostgresMarket.history()` reads `price_points` only when the gateway has it. `prices.tsx` reads 1D with the price reads (every 5 min open, 30 min closed); `Trend.tsx` draws the small graph (rows, strip) and the detail's graph (1W and 1M fetched on demand).
- **Sharing (AC-9.8, AC-14.9 to AC-14.11):** `sharing.py` (`MemorySharing`, `PostgresSharing` in `distill_settings`, 30-second cache, Off if unreadable); `market.sees_kite(role, share)` used by search, watch, prices and history; `GET, PUT /api/admin/market-sharing`; `ShareSwitch.tsx` in Settings for the admin.
- **Keeping existing data working (AC-14.12):** nothing in the saved state changes; new answer fields are optional and ignored by v0.8.0; the new settings row is ignored by v0.8.0, so a rollback is safe (Zerodha items would go back to founder-only).

## CR-0014: Test connection buttons on the AI settings screen (improvement I13)
- **Backend (AC-16.1 to AC-16.6):** `ai_test.py`: `check_studio()` (one `studio_ai.chat` call, 8 tokens, no thinking, 20 seconds; never touches the 5-minute skip) and `check_gemini()` (the Gemini adapter directly with the saved model, 32 tokens, the shared 3-at-once semaphore, bypassing `Backup.ask()` so there is no switch, pause, daily count, retry or pause; tokens added with `add_usage`); `gemini_failure()` sorts errors into spend_limit, model_not_found, key_refused, no_answer, refused; `claim()` keeps one test per 10 seconds per button in memory and in `distill_settings`. Route `POST /api/admin/ai/test/{target}` behind `require_admin`.
- **Interface:** `TestConnection` in `AdminAI.tsx`: button labelled "Test connection" (accessible name adds the box), "Testing…", then a 10-second countdown; result line with a check or alert icon; after a Gemini test only the shown data refreshes, so unsaved model or limit edits stay.
- **Keeping existing data working:** nothing stored changes shape; the new settings row is ignored by v0.10.0, so a rollback is safe; no existing response changes.

## CR-0013: Gemini backup AI when Studio AI is offline (improvement I12)
- **Router (AC-15.1, AC-15.2, AC-15.4):** `backup.py`: `RoutedCurator` / `RoutedDetailer` call the unchanged Studio AI adapters first after `Backup.studio_usable()` (5-second `studio_ai.status` check, trusted for a minute; 5-minute skip in memory and in `distill_settings`); Gemini only on `AIUnavailable`; `AIError` goes up as before. `live_curator()` / `live_detailer()` return the plain Studio AI adapters when there is no `GEMINI_API_KEY`.
- **Gemini (AC-15.5):** `gemini.py`: `GoogleGemini.generate()` with `google-genai`'s async client, `system_instruction`, `response_json_schema`, `max_output_tokens`, `thinking_and_temperature(model)`; errors sorted into spend_limit, server, unreachable, refused. `Backup.ask()` applies the switch, pause, daily count, 3-at-once semaphore, one retry on 500/503, pause on 429/402, token logging and totals.
- **Batch (AC-15.6):** `POST /api/feed/curate-batch` and `RoutedCurator.judge_batch()`; `prompts.GEMINI_BATCH_SYSTEM`, `GEMINI_BATCH_SCHEMA`, `batch_message()` with ids 1 to 15; `stories_from()` salvages a cut-off answer; `curator.card_from_raw()` makes the same card from either AI. `state.tsx` asks the batch route first and falls back to story by story.
- **Detail and cache (AC-15.7):** `detail()` uses the router's `cached_when_backup()`, `write_for()` (8,000 characters to Gemini) and `remember()` (36 hours); curation cache keyed by address, sections and keywords (24 hours).
- **Settings screen (AC-15.8 to AC-15.11):** `ai_control.py` (memory and Postgres), `GET, PUT /api/admin/ai`, `AdminAI.tsx` at `#/admin/ai`, links from Settings and News sources; `Post.tsx` shows the admin which cards Gemini made.
- **Keeping existing data working (AC-15.12):** cards only gain the optional `ai_by`, ignored by v0.9.0; new tables and rows are ignored by v0.9.0, so a rollback is safe; every existing response keeps its fields; `/api/ai/status` keeps its shape.

## CR-0016: My Portfolio page with an AI check-up (feature E15)
- **Approach:** a new admin-only screen and API. The statement is read in memory by casparser behind a `StatementReader` adapter; only allowed fields are kept in a new `distill_portfolio` table; values from the market database and AMFI; facts in Python; Gemini check-up through the shared `Backup` with its own switch and model. See [CR-0016](../changes/CR-0016-my-portfolio.md) and [ADR-0012](../adr/0012-portfolio-statement-in-memory-and-numbers-only-ai.md).
- **Files:** `backend/distill/portfolio.py`, `cas.py`, `navs.py`, `portfolio_ai.py` (new); `app.py`, `backup.py`, `ai_control.py`; `src/screens/Portfolio.tsx` (new), `App.tsx`, `Settings.tsx`, `AdminAI.tsx`, `api.ts`, `types.ts`, `styles.css`.
- **Existing data:** no existing shape changes; older `ai_settings` load with portfolio defaults; the feed's backup keeps its own switch and model.
- **Risks:** a CAS layout casparser can't read (refused with a reason, nothing changes); AMFI or the market database unreachable (statement values with a note); Vercel's 4.5 MB body limit (raw body, 4 MB cap).

## CR-0017: My Portfolio in the menu bar on phones too (bug fix B16)
- **Approach:** one menu list in `App.tsx` (the four usual items, plus Portfolio for the admin) draws both the top bar and the phone bottom bar, so they can't drift apart; a new `IconPortfolio`. See [CR-0017](../changes/CR-0017-portfolio-in-menu.md).
- **Files:** `src/App.tsx`, `src/components/Icons.tsx`; tests `src/__tests__/b16_portfolio_menu.test.tsx` (new), `us18_portfolio.test.tsx`.
- **Existing data:** nothing stored changes; a rollback to v0.12.0 is safe.
- **Risks:** five buttons on a 360 px phone (checked: 72 px each, labels fit).
