# CR-0014: Test connection buttons on the AI settings screen

- **Status:** In review
- **Requested by:** Founder (board notes, change I13)
- **Date:** 2026-12-06
- **Release:** not yet (planned v0.11.0)
- **Pull request:** see `docs/changes/README.md` (opened from `cr/0014-ai-test-buttons`)
- **Issue:** #29 (US-16), milestone v0.11.0
- **Kind:** Improvement (minor version)

## Why
The I12 request (CR-0013) was cut off by the board's 4,000-character limit, so its "Test connection" part never reached the build (CR-0013 noted "No test Gemini button"). The founder wants to check, from the AI settings screen, whether Studio AI and Gemini each answer, how fast, and if not, why.

## References
None: the request came with no files or links.

## What changes
On the AI settings screen (admin only):
- A **Test connection** button in the Studio AI box and one in the Backup AI (Google Gemini) box.
- Each sends one tiny request (a one-word answer: at most 8 output tokens for Studio AI, 32 for Gemini) and shows **OK with how long it took**, or the reason it failed in plain words: key missing or refused, model name not found, spend cap or quota reached, no answer, or not set up.
- The **Gemini test** works with the backup switch off and during a pause, uses the model saved on the screen (the screen says so), doesn't count towards the daily request limit and never starts the 15-minute pause; its tokens are added to today's counts, which refresh after the test (unsaved form edits are kept).
- A model name Google doesn't know says to check the model code in Google's docs (with the address of Google's model list).
- **At most one test every 10 seconds per button**: the button counts down after a test, and the server refuses a faster one (429 `too_soon`, with the wait), kept in the account database so every server instance agrees.
- The **Studio AI test** doesn't start or end the feed's 5-minute Studio AI skip; it only reports.

**Safety:** the Gemini key stays only in Vercel's `GEMINI_API_KEY`; it is never put in a test result, a log line or the browser (an error that happened to repeat the key is shown with `[key]` instead). Signed out gets 401, anyone but the admin 403, and nothing is called.

## Plan
| File | Change |
|---|---|
| `backend/distill/ai_test.py` | New: the two tiny requests, plain-words failures, the 10-second limit (memory and `distill_settings` row `ai_test_last`) |
| `backend/distill/app.py` | `POST /api/admin/ai/test/{studio|gemini}` (admin only) |
| `backend/distill/backup.py` | `reset()` also clears the test times (tests) |
| `src/screens/AdminAI.tsx`, `src/api.ts`, `src/types.ts`, `src/styles.css` | The buttons, their countdown and result lines |
| `tests/api/test_us16_ai_test_buttons.py`, `src/__tests__/us16_ai_test_buttons.test.tsx` | New tests |
| Records | SPEC (US-16), architecture, plan, tasks, test report, changelog, README, studio.json |

### Keeping existing data and the app working
No stored shape changes: one new row in `distill_settings` (`ai_test_last`), ignored by v0.10.0, so a rollback is safe. No existing route or response changes. The feed's AI routing (Studio AI first, Gemini's switch, pause and daily limit) is untouched; the test bypasses it only for its own one request.

## Spec impact
| Criterion | Change |
|---|---|
| US-16, AC-16.1 to AC-16.6 | Added |
| AC-15.11 | Unchanged; the "no test button" choice noted in CR-0013 is replaced by US-16 |

## Architecture impact
New module `ai_test.py` and one admin route; no new tables. See ARCHITECTURE.md (CR-0014).

## Verification
- Python: 20 new tests in `tests/api/test_us16_ai_test_buttons.py` (Studio AI OK, no answer without starting the skip, key refused, not set up, the tiny request through the real kit; Gemini OK, switched off with the saved model, not counted at the daily limit or during a pause with tokens added, 429 without a pause or retry, bad key, missing key, unknown model, no answer; the 10-second limit per button, shared through the database and kept in memory when the database is down; admin only; unknown button; the key never in a result or a log; every error kind mapped; unchanged responses).
- Interface: 6 new tests in `src/__tests__/us16_ai_test_buttons.test.tsx` (Studio AI button and result, Gemini button with the switch off and refreshed tokens, a failure in plain words, unsaved form kept, the countdown and a server refusal, non-admins see no buttons).
- Full suites: 303 of 303 Python tests and 142 of 142 interface tests passing (445 in all); Ruff clean; production build passes. Visual check at 375 px and 1280 px, light and dark (see the test report).
