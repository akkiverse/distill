# CR-0013: Gemini backup AI when Studio AI is offline, with an AI settings screen for the admin

- **Status:** Released
- **Requested by:** Founder (board notes, change I12)
- **Date:** 2026-12-06
- **Release:** v0.10.0 (2026-12-06)
- **Pull request:** [#28](https://github.com/akkiverse/distill/pull/28)
- **Issue:** #27 (US-15), milestone v0.10.0
- **Kind:** Improvement (minor version)

## Why
Distill uses only the founder's own AI server (Studio AI, through `AI_ENDPOINTS`). When that computer is off or unreachable, readers get headline-only cards and "AI is offline right now". The founder wants Google Gemini to take over automatically, so the feed keeps working, at low cost and never above his monthly limit (about USD 10 on the Gemini project).

## References
None: the request came with no files or links.

**The request on the board was cut off.** The founder's notes end mid-sentence in part 4: *"Gemini model name: default "gemini-3.5-flash-lite", editable. Check in Google's docs that t…"*. Everything before that is built as written. For the rest of part 4 (and anything after it) this change makes the smallest reasonable choices, listed under "Choices made where the request was cut off"; the founder can ask for changes before release.

## Plan (written before the code)

### 1. Automatic backup, Studio AI always first
- Studio AI is called exactly as today: the same models, prompts, schemas, 12,000-character article text, temperature and timeouts (`curator.StudioAICurator`, `detail.StudioAIDetailer`, unchanged). The shared `studio_ai.py` kit is not changed.
- Before a Studio AI call, Distill makes its own short check (`studio_ai.status(quick=True, timeout=5)`), at most once a minute while Studio AI is answering. If no Studio AI server answers (connection error, timeout, 5xx), or a real call raises `AIUnavailable`, Distill skips Studio AI for **5 minutes** (kept in this server's memory and in the account database, so every server instance skips it), then tries it again on its own.
- Gemini is used only then. A bad Studio AI answer (`AIError`, unusable JSON, schema mismatch) is handled as today and never sent to Gemini.
- Gemini covers everything that uses AI: feed summaries (with the cover theme and the story diagram, AC-11.4 and AC-11.5) and detailed summaries. Every Gemini answer passes the same checks as a Studio AI answer (numbers must be in the text, lengths, counts).
- When neither answers (or Gemini is off, paused or at its daily limit), readers get today's headline-only cards and "AI is offline right now". Nothing crashes, nothing retries in a loop.
- Each card records which AI made it: `ai_by` = `"studio"` or `"gemini"` (absent on older cards). Readers see no difference; the admin sees a small "Summarised by Gemini (backup AI)" line in a card's full view.
- `/api/ai/status` keeps its shape (`{configured, online}`) but says online while Gemini can stand in, so the offline banner appears only when neither AI can answer. Studio AI's own status moves to `/api/ai/studio-status` (the kit's `install(app, status_path=...)` option; the kit file is unchanged).

### 2. Gemini connection, built for low cost
- Official `google-genai` package, async client (`client.aio.models.generate_content`).
- Every call: system prompt passed separately (`system_instruction`), JSON output with a flat response schema (`response_json_schema`), lengths and counts in the prompt and checked in Python as today, minimal thinking. Max output tokens: 600 (one story), 2,500 (a batch), 1,200 (a detailed summary).
- **Temperature 0:** sent for Gemini 2.x models. Google's docs (checked 6 Dec 2026) say Gemini 3.5 Flash-Lite and later ignore `temperature` and that future models will refuse it with an error, so for Gemini 3 and later it is left out and the system instruction keeps answers steady. See ADR-0010.
- **Minimal thinking:** `thinking_level="minimal"` for Gemini 3 Flash and Flash-Lite models (Pro models: `"low"`, their lowest); `thinking_budget=0` for Gemini 2.5 Flash and Flash-Lite (`128` for 2.5 Pro).
- **Batch curation:** the app first asks the new `POST /api/feed/curate-batch`. While Studio AI answers, it replies `mode: "studio"` with nothing in it and the app curates story by story with `/api/feed/curate` exactly as today. When Gemini stands in, all new stories from one refresh (up to 15) go in **one** Gemini call, each with an id, and the answers are mapped back to the cards. A story missing from the reply (or cut off by the token limit) gets a headline-only card, with no extra call.
- **Detailed summaries on Gemini:** the article text is cut to 8,000 characters.
- **Cache:** detailed summaries are kept by article address for 36 hours in the account database (`distill_ai_cache`), so a second reader opening the same story while Gemini stands in causes no call. Feed curation from Gemini is cached for 24 hours only for readers with exactly the same sections and keywords (the key includes both).
- At most **3** Gemini requests at once per server.
- Token use (input, output, thinking) is logged after every call and added to the day's totals. The key is never logged.

### 3. Spend protection
- **429 RESOURCE_EXHAUSTED or 402:** no retry. Gemini is paused for **15 minutes**, stored in the account database so every server respects it. Readers get headline-only cards with the usual offline message; the admin screen shows the real reason.
- **500 or 503:** one retry after 2 seconds, then give up.
- **Daily request limit** on the admin screen (default **200**; one batch call counts as one; a retry counts as one). Counted atomically in the database by day in Indian time. At the limit, headline-only cards as today.
- Other Gemini errors (bad key, unknown model, refused request): no retry, readers get headline-only cards, the admin screen shows the error.

### 4. AI settings screen (admin only, next to News sources)
- `#/admin/ai`, linked from Settings and from the News sources screen; `GET` and `PUT /api/admin/ai` with the same sign-in rule as News sources (signed out 401, not admin 403).
- Backup AI on/off switch (On by default).
- Gemini key: read only from `GEMINI_API_KEY` in Vercel. No key box. The screen shows "Set in Vercel, ends in …XXXX" or "Not set: add GEMINI_API_KEY in Vercel".
- Gemini model name: default `gemini-3.5-flash-lite`, editable (letters, digits, dots and dashes). Checked in Google's docs on 6 Dec 2026: `gemini-3.5-flash-lite` is a stable model with structured output and thinking (`minimal` is its default level).

### Choices made where the request was cut off
- The screen also shows: the daily request limit (editable, 0 to 5,000; 0 turns Gemini off for the day), today's Gemini requests, tokens (input, output, thinking) and cards, whether Gemini is paused (until when, and why), Gemini's last error, and whether Studio AI is answering now.
- No "test Gemini" button (it would spend requests); no manual switch between AIs (the founder asked for none).

### Files this change touches
| File | Change |
|---|---|
| `backend/distill/gemini.py` | New: the Gemini adapter (`google-genai` async), per-model thinking and temperature, error mapping, 3-at-once limit, retry rule, token logging |
| `backend/distill/ai_control.py` | New: AI settings, Gemini pause, Studio AI skip window, daily counter and token totals, cache; memory and Postgres versions |
| `backend/distill/backup.py` | New: the router (Studio AI first, then Gemini), the 5-second check, batch curation, detailed summaries with the cache |
| `backend/distill/prompts.py` | Gemini prompts and flat schemas (one story, a batch); Studio AI prompts unchanged |
| `backend/distill/curator.py` | `curate()` split so a verdict from either AI makes the same card; `ai_by`; `live_curator()` returns the router |
| `backend/distill/detail.py` | Uses the router's cache and Gemini path when given; Studio AI path unchanged |
| `backend/distill/models.py` | `Card.ai_by` (optional); batch request and answer models |
| `backend/distill/app.py` | `POST /api/feed/curate-batch`, Distill's `/api/ai/status`, `/api/ai/studio-status`, `GET`/`PUT /api/admin/ai`; refresh with `curate: true` batches on Gemini |
| `pyproject.toml`, `uv.lock`, `requirements.txt` | `google-genai` |
| `src/api.ts`, `src/types.ts` | Batch call, admin AI calls, `ai_by` |
| `src/state.tsx` | Refresh asks the batch route first, then story by story as today |
| `src/screens/AdminAI.tsx` | New: the AI settings screen |
| `src/App.tsx`, `src/screens/Settings.tsx`, `src/screens/AdminSources.tsx`, `src/screens/Post.tsx` | Route and links; the admin's "Summarised by Gemini" line |
| `src/styles.css` | A few styles for the new screen |
| `tests/api/test_us15_backup_ai.py`, `tests/api/conftest.py` | New tests; fixtures keep Studio AI tests unchanged |
| `src/__tests__/us15_backup_ai.test.tsx` | New interface tests |
| `docs/spec/SPEC.md`, `docs/adr/0010-gemini-backup-ai.md`, `docs/architecture/ARCHITECTURE.md`, `docs/plan/PLAN.md`, `docs/plan/TASKS.md`, `docs/quality/TEST-REPORT.md`, `CHANGELOG.md`, `README.md`, `studio.json`, `docs/changes/README.md` | Records |

### Keeping existing data and the app working
- `Card.ai_by` is optional; cards saved by v0.9.0 load unchanged and v0.9.0 ignores the new field. No stored shape changes; the new tables are created when first needed.
- Every existing response keeps its fields; the only additions are the optional `ai_by` on cards and new routes. Tests confirm the shapes.
- With no `GEMINI_API_KEY` (previews, tests, local runs), Distill behaves exactly as v0.9.0.

## What changes
What people notice:
- When the founder's AI computer is off, the feed keeps getting full cards (summaries, points, cover themes, diagrams) and detailed summaries, made by Google Gemini. Readers see no difference.
- The admin has an **AI settings** screen: backup on/off, the key's status, the model name, the daily limit, today's use, and any pause or error.

## Spec impact
| Criterion | Change |
|---|---|
| US-15, AC-15.1 to AC-15.12 | Added |
| AC-3.4, AC-3.5, AC-13.9 | Unchanged wording; "offline" now means neither Studio AI nor the backup can answer (see AC-15.4) |

## Architecture impact
New `gemini.py`, `ai_control.py` and `backup.py`; two new tables (`distill_ai_usage`, `distill_ai_cache`) and three rows in `distill_settings` (`ai_settings`, `gemini_pause`, `studio_ai_skip`). See [ADR-0010](../adr/0010-gemini-backup-ai.md).

## Verification
- Python: 54 new tests in `tests/api/test_us15_backup_ai.py`, with Studio AI and Gemini mocked and the settings in memory, plus the real SQL on a throwaway Postgres (two servers sharing the settings, the atomic daily count, token totals and the cache). They cover: Studio AI first and Gemini never called while it answers; the once-a-minute 5-second check with the kit's defaults unchanged; the 5-minute skip shared through the database and the automatic return; a Studio AI call failing mid-way; the real kit still sending the same prompt, schema and temperature; bad Studio AI answers not sent to Gemini; the same checks on Gemini's answers; detailed summaries with 8,000 characters; `ai_by`; headline-only cards and no calls when neither AI can answer; `/api/ai/status` with and without the backup; thinking and temperature per model; the Google adapter's request (system instruction, JSON schema, output limit, minimal thinking, no temperature for 3.5, token counts) and error sorting (429, 402, 500, 503, 504, 404, 400); the 600 / 2,500 / 1,200 limits; flat schemas; 3 at once; token logs without the key; the batch (one call, ids mapped back, below-0.5 stories dropped, missing and cut-off stories headline-only, unknown and repeated ids ignored, unusable answers); refresh with `curate: true`; the detail and curation caches and their expiry; the 15-minute pause with no retry; one retry after 2 seconds; other errors shown to the admin; the daily limit and the next day; unreadable settings; the admin screen's sign-in rule, switch, key hint, model check and today's use; and no key meaning exactly v0.9.0, unchanged response shapes, and v0.9.0 cards both ways.
- One existing test updated: `test_ac_11_7_what_v0_6_0_saves_stays_readable_by_v0_5_1` lists `ai_by` with the other optional card fields added later.
- Interface: 10 new tests in `src/__tests__/us15_backup_ai.test.tsx` (batch on Gemini, story by story while Studio AI answers or when the batch route is missing, offline batch, the admin's Gemini line, the screen's access, switch, key line, model and limit checks and save, today's use and pause reason).
- Full suites: 283 of 283 Python tests and 136 of 136 interface tests passing (419 in all); Ruff clean; production build passes. Visual check at 375 px and 1280 px, light and dark (see the test report).
