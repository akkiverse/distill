# ADR-0012: Read the portfolio statement in memory, keep only the founder's holdings, and give the AI numbers only

- **Status:** Accepted
- **Date:** 2026-12-07
- **Change request:** [CR-0016](../changes/CR-0016-my-portfolio.md)

## Context
The founder wants one private page for all his investments (E15), filled from the Consolidated Account Statement (CAS) PDF that NSDL or CDSL emails each month, plus a Gemini check-up. The statement holds personal details (name, PAN, address, email, mobile, account and folio numbers) and is password protected. The repository is public, the device keeps a copy of each person's Distill data, and Vercel functions keep nothing between calls and accept request bodies up to 4.5 MB.

## Decision
1. **Statements are read in memory with `casparser`** (MIT, pure Python on `pypdfium2`), behind a `StatementReader` adapter. The PDF and password arrive in one request body (the URL-encoded password on the first line, then the PDF bytes) and are never written to disk, a URL, a header or a log. pypdfium2 opens the bytes first, so a wrong password and a scanned PDF get their own plain reasons. Only name, ISIN, units, cost, value, asset type, source and statement date leave the reader; everything personal is dropped there.
2. **The founder's own table**, `distill_portfolio` (one JSON row per user id, only for the admin role), in Distill's Neon database. Never in the device copy or the synced account copy. Without `DATABASE_URL` (previews, tests), server memory.
3. **Today's values:** shares and ETFs from the shared market database Distill already reads (key `<exchange>:<symbol>`, the symbol mapped from the ISIN by casparser's list); mutual funds from AMFI's free daily `NAVAll.txt` behind a `NavSource` adapter, cached 6 hours (only the founder's funds). When either can't be read, the statement's value and date are shown, with a note.
4. **Facts in Python, AI for words only.** The totals, mix and facts are computed in `portfolio.py`. Gemini (never Studio AI) gets only those numbers and the goal settings, with no names or identifiers, and must name the number each point rests on; points whose number isn't in the input, or that say to buy or sell, are dropped.
5. **One set of Gemini limits.** The check-up goes through `Backup.ask(purpose="portfolio")`: the same key, daily request limit, pause, retry and token counts as the feed's backup AI, with its own on/off switch and model in the AI settings.

## Consequences
- A layout casparser can't read is refused with a reason; no data changes. casparser updates are a dependency bump.
- The AI can't leak names it never received; the number rule keeps its points tied to the page's facts.
- One more Neon table; one more outbound call (AMFI), at most every 6 hours for a given set of funds.

## Alternatives considered
- Base64 JSON upload: a 4 MB PDF becomes about 5.3 MB, above Vercel's request limit.
- Multipart upload: Starlette spools files over 1 MB to a temporary file on disk.
- Keeping holdings in the device copy: rejected by the founder (not on the phone copy).
- Studio AI for the check-up: the founder asked for Gemini only.
