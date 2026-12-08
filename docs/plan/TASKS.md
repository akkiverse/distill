# Distill: Tasks

For CR-0001. Each task names the stories and criteria it serves.

| # | Task | Serves | Done |
|---|---|---|---|
| 1 | Bootstrap the repo from the Idea Studio template (README, brief, spec, ADRs, CR-0001) | all | Yes |
| 2 | One GitHub issue per user story (#1 to #6), milestone v0.1.0; Vercel project `distill` (no deploy before release) | all | Yes |
| 3 | API skeleton, sections, health, Studio AI and Studio Accounts kits | US-1, AC-1.1 | Yes |
| 4 | News sources: RSS, Google News, GDELT, keyed APIs, 8-second limit | US-2, AC-2.3 | Yes |
| 5 | Selection: keyword filter, duplicates, 15-story cap | AC-2.1, AC-2.2, AC-2.4 | Yes |
| 6 | Curator: Studio AI prompt and schema, checks, offline headline cards | US-3 | Yes |
| 7 | Rules and store: expiry, replacement, sync merge, PostgREST store | US-6 | Yes |
| 8 | React interface: Feed, Topics, Post, Saved, navigation, device copy and sync | US-1, US-4, US-5, US-6 | Yes |
| 9 | UI acceptance tests (Vitest + Testing Library) and CI | all | Yes |
| 10 | Data server kit for the home server, and the feed check endpoint | AC-6.5, AC-6.6, US-2 | Yes |
| 11 | Visual check at 375px and 1280px, light and dark | design | Yes |
| 12 | Records, pull request, preview check (and drop dead feeds found there) | all | Yes |

## Release v0.1.0
- [x] Released 2026-11-25: merge commit be9eb2d, Vercel deployment dpl_4i33zu3gL5MCt1QbKJqqbrmLBNar.
- [ ] Tag pending: Claude sessions cannot create Git tags or GitHub Releases; add tag v0.1.0 on be9eb2d by hand if wanted.

## CR-0002: account database on Neon

| # | Task | Serves | Done |
|---|---|---|---|
| 1 | Issue #8 (US-7) and milestone v0.2.0; branch `cr/0002-neon-sync` from `main` | all | Yes |
| 2 | `PostgresStore` with `psycopg`: table created when missing, one-transaction sync with the row locked; remove the PostgREST adapter | AC-7.1, AC-7.2, AC-7.4, AC-7.5 | Yes |
| 3 | Device-only without `DATABASE_URL`; memory store for tests and local runs | AC-7.3 | Yes |
| 4 | Tests against a throwaway local Postgres, including data saved by v0.1.0; CI requires Postgres | AC-7.1 to AC-7.6 | Yes |
| 5 | ADR-0004, spec, architecture, CR-0002, changelog, test report; mark `data-server/` as no longer used | all | Yes |
| 6 | Pull request and preview check | all | Yes |

## CR-0003: "AI is offline" note fix (bug fix, patch)

| # | Task | Serves | Done |
|---|---|---|---|
| 1 | Branch `cr/0003-ai-offline-note` from `main`; CR-0003 and spec AC-3.5, AC-3.6 (refs #3) | all | Yes |
| 2 | Offline note follows the live `/api/ai/status` check or the latest refresh | AC-3.5 | Yes |
| 3 | Re-send headline-only stories on refresh; AI summary wins over headline copy in both merges, first fetch time kept | AC-3.6 | Yes |
| 4 | Tests (fail on v0.2.0, pass now), lint, build | AC-3.5, AC-3.6 | Yes |
| 5 | Records, pull request, preview check | all | Yes |

## CR-0004: Published times and a feed that stays fresh (feature, minor)

| # | Task | Serves | Done |
|---|---|---|---|
| 1 | Issue #11 (US-8), milestone v0.3.0; branch `cr/0004-fresh-feed` from `main`; CR-0004 and spec | all | Yes |
| 2 | Publish date and time in Indian time on cards and post; "Time not given by source"; order by publish time | AC-8.1, AC-8.2, AC-8.3 | Yes |
| 3 | Automatic refresh every 15 minutes while open and visible, on coming back, never in the background; AC-4.5 to 15 minutes | AC-8.4, AC-4.5 | Yes |
| 4 | Remember links the AI judged on the device and send them as known | AC-8.5 | Yes |
| 5 | `replaced_at` in the merge rules and the "Updated" label | AC-8.6 | Yes |
| 6 | Hold new cards while scrolled down, "N new" pill, "Last updated" | AC-8.7, AC-8.8 | Yes |
| 7 | Tests, lint, build, visual check, records, pull request, preview check | all | Yes |

## CR-0005: Price watchlist from the shared market database (feature, minor)

| # | Task | Serves | Done |
|---|---|---|---|
| 1 | Issue #13 (US-9), milestone v0.4.0; branch `cr/0005-price-watchlist` from `main`; CR-0005, spec, ADR-0005, plan | all | Yes |
| 2 | `MarketData` adapter (Postgres and fake), search, watch and prices with labels, paused and founder-only rules | AC-9.1, AC-9.3 to AC-9.8, AC-9.10, AC-9.13 | Yes |
| 3 | API routes and `UserState.watchlist` with newest-wins merge and v0.3.0 compatibility | AC-9.2, AC-9.11 | Yes |
| 4 | Prices component: list, search and add, remove and reorder, folded at the top of the Feed and as a tab | AC-9.2, AC-9.4 to AC-9.7, AC-9.11, AC-9.14 | Yes |
| 5 | Refresh timer by market hours, only while on screen; news cards that mention an item | AC-9.9, AC-9.12 | Yes |
| 6 | Tests, lint, build, visual check, records, pull request, preview check | all | Yes |
| 7 | Founder note (26 Nov): "Markets closed, prices from the last close" instead of "Prices paused" when every watched market is shut; tests, records, visual check | AC-9.15 | Yes |

## CR-0006: Watchlist page and pinned prices strip (feature, minor)

| # | Task | Serves | Done |
|---|---|---|---|
| 1 | Issue #15 (US-10), milestone v0.5.0; branch `cr/0006-watchlist-strip` from `main`; CR-0006, spec, plan, ADR-0006 | all | Yes |
| 2 | Market adapter: categories, tidy names, calendar with clock fallback, one-connection snapshot, feature detection, search by group, limit 20 | AC-9.2, AC-10.5, AC-10.6, AC-10.9, AC-10.10 | Yes |
| 3 | Watchlist version 2 (`more`, `pinned`, `strip`), migration, merge rules, v0.4.0 compatibility | AC-10.3, AC-10.11, AC-10.12 | Yes |
| 4 | Shared price reader, Watchlist tab and routes, pinned strip with its setting | AC-10.1, AC-10.2, AC-10.11, AC-9.9 | Yes |
| 5 | Watchlist page: groups, pin toggle, Edit mode (drag, up and down, remove), strip order, desktop table | AC-10.2, AC-10.3, AC-10.4, AC-9.11 | Yes |
| 6 | Add sheet with filter chips and gold headings; item detail | AC-10.5, AC-10.7, AC-9.12 | Yes |
| 7 | Calm states from the calendar; tests (pytest, Vitest), lint, build | AC-10.8, AC-9.6, AC-9.7, AC-9.15, all | Yes |
| 8 | Visual check at 375 px and 1280 px, light and dark; screenshots | design | Yes |
| 9 | Records, pull request, CI and preview check | all | Yes |

## Release v0.2.0
- [x] Released 2026-11-26: merge commit 52e1563, Vercel deployment dpl_CcLnpx8cRaVZxp9MoX3QXT7ofQaM.
- [ ] Tag pending: add tag v0.2.0 on 52e1563 by hand if wanted.

## Release v0.2.1
- [x] Released 2026-11-26: merge commit f5cce53, Vercel deployment dpl_F8dmKUNa6B9u1XntRQGeKj4W6Rw6.
- [ ] Tag pending: add tag v0.2.1 on f5cce53 by hand if wanted.

## Release v0.3.0
- [x] Released 2026-11-26: merge commit 026f466, Vercel deployment dpl_4GHYcugmHLMjRkCZasKHSZ4U72c6 (CR-0004, E3).
- [ ] Tag pending: add tag v0.3.0 on 026f466 by hand if wanted (milestone v0.3.0 has no open issues).

## Release v0.4.0
- [x] Released 2026-11-26: merge commit d5e3313, Vercel deployment dpl_HcBAwtaxGJeyv2FnHfZtDQgrLvEn (CR-0005, E4).
- [ ] Tag pending: add tag v0.4.0 on d5e3313, a GitHub Release and close milestone v0.4.0 from a local session.

## Release v0.5.0
- [x] Released 2026-11-26: merge commit ceb93de, Vercel deployment dpl_EijM1Q8F3F8GimmjorfkECqxyHGx (CR-0006, E5).
- [ ] Tag pending: add tag v0.5.0 on ceb93de, a GitHub Release and close milestone v0.5.0 from a local session.

## CR-0007: Gold spot and India gold rate missing from gold search (bug fix B6, patch)

| # | Task | Serves | Done |
|---|---|---|---|
| 1 | Branch `cr/0007-gold-search-fixed-rows` from `main`; find the cause (100-row read cut off gold spot behind bonds, ETFs and funds) | AC-10.13 | Yes |
| 2 | Look the fixed gold rows up by key on a gold search; bonds read last (SQL and fake) | AC-10.13, AC-9.1, AC-9.8 | Yes |
| 3 | Add sheet: the India rate heading explains why it's missing | AC-10.13 | Yes |
| 4 | Tests (fake and real SQL), lint, build | AC-10.13, all | Yes |
| 5 | Records (CR-0007, spec, changelog, test report), pull request, CI and preview check | all | Yes |

## Release v0.5.1
- [x] Released 2026-11-27: merge commit 32ba99f, Vercel deployment dpl_GAbyYnuFwh5rR78DPVs4EaYx3hEX (CR-0007, B6).
- [ ] Tag pending: add tag v0.5.1 on 32ba99f, a GitHub Release and close milestone v0.5.1 (if one exists) from a local session.

## CR-0008: A smoother look, a theme switch and AI-drawn story diagrams

| # | Task | Serves | Done |
|---|---|---|---|
| 1 | Issue for US-11 and milestone v0.6.0; branch `cr/0008-ui-refresh`; CR, spec, design, plan; the founder's two reference images in `docs/changes/attachments/CR-0008/` | all | Yes |
| 2 | Theme: `theme.ts`, header switch, inline start-up script, `theme_changed_at` and the newer-wins merge | AC-11.1, AC-11.2, AC-11.3 | Yes |
| 3 | AI cover and diagram: prompt and schema, `visuals.py` checks, `Card.cover` and `Card.visual` | AC-11.4, AC-11.5 | Yes |
| 4 | Night desk look: tokens, glass, Sora, header, chips with icons, nav, strip, watchlist, notes, motion | design, AC-11.4 | Yes |
| 5 | Cover band and `Diagram` (bars, change, trend, steps; compact and full) on cards and the post | AC-11.4, AC-11.6, AC-4.2 | Yes |
| 6 | Tests (pytest and Vitest per AC, v0.5.1 data), lint, build | AC-11.1 to AC-11.7 | Yes |
| 7 | Visual check at 375 px and 1280 px, light and dark | design | Yes |
| 8 | Records, pull request, preview check | all | Yes |

## Release v0.6.0
- [x] Released 2026-11-27: merge commit 9d96ecd, Vercel deployment dpl_9WGR4q95YAtLhpR1fqpExZVsSiCa (CR-0008, E7).
- [ ] Tag pending: add tag v0.6.0 on 9d96ecd, a GitHub Release and close milestone v0.6.0 (if one exists) from a local session.

## CR-0009: Don't show "Prices paused" because of Gold spot (bug fix B8, patch)

| # | Task | Serves | Done |
|---|---|---|---|
| 1 | Branch `cr/0009-gold-not-paused` from `main`; find the cause (gold spot counted as open in `priceNotices`) | AC-10.14 | Yes |
| 2 | Leave gold spot out of the paused check; gold's own price time in the calm note | AC-10.14, AC-9.6, AC-10.8 | Yes |
| 3 | Tests (fail on v0.6.0, pass now), full suite, lint, build | AC-10.14, all | Yes |
| 4 | Records (CR-0009, spec, changelog, test report), pull request | all | Yes |
| 5 | CI and preview check | all | Yes |

## Release v0.6.1
- [x] Released 2026-11-27: merge commit 3d54361, Vercel deployment dpl_DdTfaKv6xTD9ahC7bNec13cv3Dih (CR-0009, B8).
- [ ] Tag pending: add tag v0.6.1 on 3d54361 and a GitHub Release from a local session.

## CR-0010: News sources (E9)

Pushed to `cr/0010-news-sources` after each task.

| # | Task | Serves | Done |
|---|---|---|---|
| 1 | Issue #21 (US-12); read sources, feeds, store and the settings merge | All | Yes |
| 2 | `catalog.py`: built-in list, memory and Postgres storage, cache and fallback | AC-12.1, AC-12.10 | Yes |
| 3 | Sources built from the list; refresh leaves out paused and switched-off sources (signed in only) | AC-12.5, AC-12.7, AC-12.8 | Yes |
| 4 | Admin API with the feed check; person API; settings fields and newest-wins merge; 20 Python tests | AC-12.1 to AC-12.10 | Yes |
| 5 | Settings → Sources screen, header gear, Topics link | AC-12.6, AC-12.8, AC-12.9 | Yes |
| 6 | News sources admin screen | AC-12.1 to AC-12.5 | Yes |
| 7 | 9 UI tests; full suite, build, lint; visual check (and the sideways-scroll fix) | All | Yes |
| 8 | Records (spec, CR-0010, ADR-0007, architecture, design, test report, changelog, README, studio.json) and pull request | All | Yes |

## Release v0.7.0
- [x] Released 2026-11-27: merge commit 3a0c679, Vercel deployment dpl_A7TcfmFdTXpqjf2F4EHQE7Pcvxwg (CR-0010, E9).
- [ ] Tag pending: add tag v0.7.0 on 3a0c679 and a GitHub Release from a local session.

## CR-0011: Detailed story summaries in bullet points (E10)

| # | Task | Serves | Done |
|---|---|---|---|
| 1 | Issue #23 (US-13), milestone v0.8.0; branch `cr/0011-detailed-summaries` from `main` (no manual commits to reconcile) | All | Yes |
| 2 | `reader.py`: safe page fetch and main-text extraction | AC-13.1, AC-13.4 | Yes |
| 3 | `detail.py`, detail prompt and schema, `/api/feed/detail`, card fields and merge rule; 35 Python tests | AC-13.1 to AC-13.5, AC-13.8 to AC-13.10 | Yes |
| 4 | Background queue in `state.tsx` (one at a time, stops while the AI is away) | AC-13.8, AC-13.9 | Yes |
| 5 | `PointSlides` on feed cards, full view with every point, longer summary on Saved, notes | AC-13.4 to AC-13.7 | Yes |
| 6 | 16 UI tests; full suites, build, lint | All | Yes |
| 7 | Visual check at 375 px and 1280 px, light and dark | AC-13.7 | Yes |
| 8 | Records (spec, CR-0011, ADR-0008, architecture, plan, design, test report, changelog, README, studio.json) and pull request | All | Yes |

## Release v0.8.0
- [x] Released 2026-11-27: merge commit 1f40620, Vercel deployment dpl_4rcLgff2Frywz4m3zkeLtHJFqtug (CR-0011, E10).
- [ ] Tag pending: add tag v0.8.0 on 1f40620 and a GitHub Release from a local session.

## CR-0012: Prices in rupees first, with a trend graph (E11)

| # | Task | Serves | Done |
|---|---|---|---|
| 1 | Issue #25 (US-14), milestone v0.9.0; branch `cr/0012-rupees-trend` from `main` | all | Yes |
| 2 | Sharing switch: `sharing.py`, admin API, `sees_kite` in search, watch and prices | AC-9.8, AC-14.9 to AC-14.11 | Yes |
| 3 | Rupee prices from `FX:USDINR`, `fx` in the answer; the rate as a Currency item and its search | AC-14.1 to AC-14.6 | Yes |
| 4 | Price history route and `price_points` reader with the gateway check | AC-14.7, AC-14.8, AC-9.13 | Yes |
| 5 | Interface: rupees first, Indian grouping, the rate on hover or tap, "₹ rate not available" | AC-9.4, AC-14.1 to AC-14.4 | Yes |
| 6 | Interface: Currency group and chip, FX copy | AC-14.5, AC-14.6 | Yes |
| 7 | Interface: arrows, small graphs in rows and strip, detail graph with 1D, 1W, 1M | AC-14.7, AC-14.8 | Yes |
| 8 | Interface: admin switch in Settings | AC-14.9 | Yes |
| 9 | Tests (Python and Vitest), compatibility with v0.8.0, visual check at 375 and 1280 px, light and dark | all | Yes |
| 10 | Records (spec, CR, ADR-0009, architecture, test report, changelog), pull request, preview | all | Yes |

- [ ] Tag pending: add tag v0.9.0 on 669ccea and a GitHub Release from a local session.

## CR-0013: Gemini backup AI when Studio AI is offline (I12)

| # | Task | Serves | Done |
|---|---|---|---|
| 1 | Issue #27 (US-15), milestone v0.10.0; branch `cr/0013-gemini-backup` from `main`; CR-0013 with the plan and file list before code; `google-genai` added | all | Yes |
| 2 | `ai_control.py`: settings, pause, skip window, atomic daily count, token totals, cache (memory and Postgres) | AC-15.1, AC-15.7, AC-15.8 | Yes |
| 3 | `gemini.py`: the Gemini adapter, thinking and temperature per model, error sorting | AC-15.5, AC-15.8 | Yes |
| 4 | `backup.py`: Studio AI first with the 5-second check, Gemini for one story, a batch and detailed summaries | AC-15.1 to AC-15.7 | Yes |
| 5 | Routes: curate-batch, AI status with the backup, admin AI; refresh with `curate: true` batches | AC-15.4, AC-15.6, AC-15.9 to AC-15.11 | Yes |
| 6 | Interface: batch-first refresh, AI settings screen, links, the admin's Gemini label | AC-15.3, AC-15.6, AC-15.9 to AC-15.11 | Yes |
| 7 | Tests (54 pytest, 10 Vitest), full suites, build, lint; visual check at 375 and 1280 px, light and dark | all | Yes |
| 8 | Records (spec, CR, ADR-0010, architecture, plan, test report, changelog, README, studio.json), pull request, preview | all | Yes |
- [ ] Tag pending: add tag v0.10.0 on 0ef6af1 and a GitHub Release from a local session.

## CR-0014: Test connection buttons on the AI settings screen (I13)

| # | Task | Serves | Done |
|---|---|---|---|
| 1 | Issue #29 (US-16), milestone v0.11.0; branch `cr/0014-ai-test-buttons` from `main` | all | Yes |
| 2 | `ai_test.py` and the admin test route: tiny requests, plain-words failures, 10-second limit, key never shown | AC-16.2 to AC-16.6 | Yes |
| 3 | Interface: the two buttons, countdown, result lines, today's counts refreshed | AC-16.1 to AC-16.5 | Yes |
| 4 | Tests (20 pytest, 6 Vitest), full suites, build, lint; visual check at 375 and 1280 px, light and dark | all | Yes |
| 5 | Records (spec, CR, architecture, plan, test report, changelog, README, studio.json), pull request, preview | all | Yes |
- [ ] Tag pending: add tag v0.11.0 on 97a5c69 and a GitHub Release from a local session.

## CR-0015: A smoother, faster app, and no sign-in asked for no reason (B14)

| # | Task | Serves | Done |
|---|---|---|---|
| 1 | Analysis (code, production logs, hub sign-in code); issue #31 (US-17), milestone v0.11.1; branch `cr/0015-smooth-and-signin` from `main` | all | Yes |
| 2 | Sign-in check: built-in hub key, session first, `/assets/` public, key list only for unknown keys (middleware and API) | AC-17.1, AC-17.2 | Yes |
| 3 | Quiet re-sign-in when the session runs out, back to the same screen | AC-17.3 | Yes |
| 4 | One coalesced sync at a time; stories shown as they are summarised; unchanged objects kept; card context and memoised cards | AC-17.4 to AC-17.6 | Yes |
| 5 | Scroll place for list screens, first-draw-only animation, one AI status timer | AC-17.7, AC-17.9 | Yes |
| 6 | Styles: solid cards and notes, fixed aurora layer, touch-screen bars | AC-17.8 | Yes |
| 7 | Tests (6 pytest, 18 Vitest), full suites, build, lint; visual check at 375 and 1280 px, light and dark | all | Yes |
| 8 | Records (spec, CR, ADR-0011, architecture, test report, changelog, README, studio.json), pull request, preview | all | Yes |


- [ ] Tag pending: add tag v0.11.1 on 5089b62 and a GitHub Release (close milestone v0.11.1) from a local session.

## CR-0016: My Portfolio page with an AI check-up (E15)

| # | Task | Serves | Done |
|---|---|---|---|
| 1 | Issue #33 (US-18), milestone v0.12.0, label `area: portfolio`; branch `cr/0016-my-portfolio` from `main` | all | Yes |
| 2 | Portfolio store (`distill_portfolio`), what is kept, newer-statement replace and change list | AC-18.1, AC-18.3, AC-18.5, AC-18.7, AC-18.18 | Yes |
| 3 | Statement reader (casparser in memory, plain reasons), upload route with the 4 MB cap | AC-18.2 to AC-18.4 | Yes |
| 4 | Values (market database, AMFI NAVs), totals, mix, facts; manual entries and goal settings | AC-18.6, AC-18.8 to AC-18.12 | Yes |
| 5 | Gemini check-up: numbers-only input, number rule, buy/sell filter, shared limits, portfolio switch and model | AC-18.13 to AC-18.17 | Yes |
| 6 | Screen: My Portfolio, admin-only links, Portfolio model box on AI settings | AC-18.1, AC-18.8 to AC-18.17 | Yes |
| 7 | Tests (47 pytest, 17 Vitest), full suites, build, lint | all | Yes |
| 8 | Visual check at 375 and 1280 px, light and dark | all | Yes |
| 9 | Records (spec, CR, ADR-0012, architecture, plan, test report, changelog, README, studio.json), pull request, preview | all | Yes |

- [ ] Tag pending: add tag v0.12.0 on 2a7d0b4 and a GitHub Release (close milestone v0.12.0) from a local session.

## CR-0017: My Portfolio in the menu bar on phones too (B16)

| # | Task | Serves | Done |
|---|---|---|---|
| 1 | Issue #35 (bug, `area: portfolio`), milestone v0.12.1; branch `cr/0017-portfolio-in-menu` from `main` | all | Yes |
| 2 | One menu list for both bars; Portfolio for the admin with its own icon | AC-18.1, AC-18.20 | Yes |
| 3 | Tests (4 new Vitest, 1 changed), full suites, build, lint | all | Yes |
| 4 | Visual check at 360, 375 and 1280 px, light and dark | AC-18.20 | Yes |
| 5 | Records (spec, CR, plan, test report, changelog, README, studio.json), pull request, preview | all | Yes |

- [ ] Tag pending: add tag v0.12.1 on d8957cc and a GitHub Release (close milestone v0.12.1) from a local session.

- [ ] Tag pending: add tag v0.12.2 on 9c4f744 and a GitHub Release (close milestone v0.12.2) from a local session.
