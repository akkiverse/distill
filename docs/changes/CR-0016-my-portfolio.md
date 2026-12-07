# CR-0016: My Portfolio page with an AI check-up (founder only)

- **Status:** In review
- **Requested by:** Founder (board, E15: "My Portfolio Page")
- **Date:** 2026-12-07
- **Release:** v0.12.0 (planned; a new feature, so a minor version)
- **Pull request:** [#34](https://github.com/akkiverse/distill/pull/34)
- **User story:** US-18, issue #33, milestone v0.12.0

## Why
The founder's money sits with several brokers and services (shares and mutual funds, NPS and EPF). He wants one private page that shows all of it, with the facts worked out by the app and a Gemini check-up that says in plain words what looks right, what needs attention and what to consider.

## References
None. The founder attached no files or links. Every statement used in the tests is made up.

## What changes
What the founder notices (the Distill admin only; nobody else sees the page, its links or the data):
- A **Portfolio** link in the top bar (wide screens) and **My Portfolio (admin)** in Settings.
- **Upload CAS:** the Consolidated Account Statement PDF from NSDL or CDSL, and its password. Shares from every broker, mutual funds and (once consent is given at the CRA) NPS come in at once. CAMS and KFintech statements are read too. The PDF is read in memory and neither it nor the password is kept. Up to 4 MB.
- A wrong password, a scanned PDF or a layout Distill can't read gets a plain reason and changes nothing. An older statement than the one kept is refused.
- A newer statement replaces the older one's holdings and lists what changed (added, removed, units changed).
- **Added by hand:** EPF (balance, date, my and my employer's monthly contribution), NPS when it isn't in the statement, FDs, PPF, gold and cash. Add, edit and delete.
- **The page:** total value; invested vs today with the gain in rupees and % (only for holdings whose cost is known, and it says how many); the mix by asset (equity, debt, gold, cash, retirement) and by source (Zerodha, Groww, fund houses, NPS, EPF, bank and other); holdings grouped by type with today's value. Shares and ETFs use the prices Distill already reads from the shared market database, mutual funds use AMFI's free daily NAV file, and the rest are as of their date. Every value shows where it comes from and its date, and old ones say so.
- **Facts worked out in Python, not by AI:** the top 10 holdings and their share, any single stock above 10%, regular vs direct plans, number of funds per category, and the emergency fund in months (cash, FDs and liquid funds over monthly expenses).
- **Goal settings:** age, years to goal, risk comfort, monthly expenses.
- **AI check-up:** "Check my portfolio" asks Gemini only (never Studio AI) with the numbers above and the goal settings: never holding names, ISINs, PAN or account numbers. The answer comes in three parts (What looks right, What needs attention, Suggestions to consider). Each point names the number it rests on; a point whose number isn't in the input, or that tells to buy or sell something, is dropped. Labelled "AI check-up for education, not investment advice." The latest check-up is kept with its date and runs again only on request or after a new upload (the page runs it after an upload when Gemini can answer).
- When Gemini isn't set up, is switched off, paused or over the daily limit, the page still shows everything else and says why there's no check-up.
- **AI settings:** a "Portfolio check-up (Google Gemini)" box with its own switch and **Portfolio model** (default `gemini-3.5-flash-lite`, the model code checked in Google's docs on 6 Dec 2026). The check-up shares the key, the daily request limit, the 15-minute pause on 429 or 402, the 3-at-once limit and today's token counts with the feed's backup AI. The feed's backup switch doesn't stop the check-up, and the portfolio switch doesn't change the feed.
- **Delete all my portfolio data**, with a confirmation.

Underneath:
- `backend/distill/portfolio.py` (new): what is kept, the store (`distill_portfolio` table, one row for the admin; memory without `DATABASE_URL`), today's values, totals, mix and facts.
- `backend/distill/cas.py` (new): the `StatementReader` adapter. The live reader opens the PDF bytes with pypdfium2 (to tell a wrong password or a scan apart) and reads it with `casparser`; only the allowed fields leave it.
- `backend/distill/navs.py` (new): the `NavSource` adapter for AMFI's `NAVAll.txt`; only the founder's funds are kept, cached 6 hours in `distill_ai_cache` and an hour in memory.
- `backend/distill/portfolio_ai.py` (new): what Gemini gets, the prompt and schema, the number rule and the buy/sell filter.
- `backend/distill/backup.py`: `Backup.ask(purpose="portfolio")` and `gemini_ready("portfolio")` use the portfolio switch and model; everything else is shared.
- `backend/distill/ai_control.py`: `AiSettings` gains `portfolio_on` and `portfolio_model` (settings saved before have the defaults).
- `backend/distill/app.py`: `/api/admin/portfolio` routes (admin only) and the portfolio fields on `/api/admin/ai`.
- `src/screens/Portfolio.tsx` (new), `src/App.tsx`, `src/screens/Settings.tsx`, `src/screens/AdminAI.tsx`, `src/api.ts`, `src/types.ts`, `src/styles.css`.
- Dependencies: `casparser` (MIT; brings `pypdfium2` and its ISIN list) for the server; `pypdf` for tests only (to make encrypted test PDFs).

The upload body is the password (URL-encoded) on the first line, then the PDF bytes, so neither ever touches a disk, a URL or a header, and a 4 MB PDF stays under Vercel's 4.5 MB request limit (a JSON body would not).

Not changed: Feed, Saved, Watchlist, prices, news sources, sign-in, the device copy (`distill.v1`) and the synced account copy. Nothing of the portfolio is ever written to them.

## Spec impact
| Criterion | Change |
|---|---|
| AC-18.1 to AC-18.19 | Added (US-18) |
| Out of scope | Reading AMFI's public daily NAV file is now in scope (US-18); still no other price providers |
| API outline, Data model, Screens | Portfolio routes, the `distill_portfolio` table, the My Portfolio screen and the Portfolio model box added |

## Architecture impact
[ADR-0012](../adr/0012-portfolio-statement-in-memory-and-numbers-only-ai.md): reading the statement in memory with casparser, the founder's own table, values from the market database and AMFI, and a check-up that gets numbers only. ARCHITECTURE.md has a CR-0016 section.

## How existing data keeps working
- New table, created on first use; no existing table changes shape.
- `ai_settings` rows saved before this change load with `portfolio_on: true` and `portfolio_model: gemini-3.5-flash-lite` (tested). A save from the older settings form (without the portfolio fields) keeps what is saved.
- The feed's backup AI keeps its own switch and model (tested).

## Verification
- New: `tests/api/test_us18_portfolio.py` (47 tests, including casparser on tiny PDFs made in the test for a wrong password, a scan, not a PDF and not a statement, and a Postgres round trip) and `src/__tests__/us18_portfolio.test.tsx` (17 tests).
- Full suites: 356 pytest and 177 Vitest, 533 of 533 passing; Ruff lint and format clean; `npm run build` passes.
- Visual check at 375 px and 1280 px, light and dark, with sample data: no sideways scroll.

## Notes for the founder
- Previews have no account database, so on a preview what you add lasts only until that server restarts (the page says so). Live, it is kept in Distill's Neon database.
- A real CAS has not been tried here (the tests use made-up ones). The first real upload after release is the true check; if a layout isn't read, the page says so and nothing changes.
- NPS appears in the NSDL or CDSL statement only after consent at your CRA; until then, add it by hand.
