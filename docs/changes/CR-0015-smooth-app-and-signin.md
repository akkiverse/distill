# CR-0015: A smoother, faster app, and no sign-in asked for no reason

- **Status:** Released
- **Requested by:** Founder (board notes, B14: "Getting Lag in the Application and repeated login required")
- **Date:** 2026-12-06
- **Release:** v0.11.1 (released 2026-12-06)
- **Pull request:** [#32](https://github.com/akkiverse/distill/pull/32)
- **User story:** US-17, issue #31, milestone v0.11.1

## Why
The founder: "Accessing the application is not a smooth experience… I have to login to app each time, creds should be stored in cache so that login won't be required each time. Application should be fast and smooth like Instagram, so that using the app would be exciting not challenging. If it requires some UI update go ahead with that too."

## References
None. The founder attached no files or links. The analysis below is from the code, the production runtime logs (last hour) and the hub's sign-in code.

## What we found
| # | Cause | Effect the founder feels |
|---|---|---|
| 1 | Every card, note and list had a see-through "frosted glass" background (`backdrop-filter: blur`), and the page background was `background-attachment: fixed`. Phones redraw every blurred layer and the whole background on each scroll step. | Stutter while scrolling, worst on phones |
| 2 | Each detailed summary that arrived (up to 15 after opening the app) sent the whole account copy to the server and back, saved it on the device and redrew every card. | The app feels busy and jumpy for the first minute after opening |
| 3 | A sync's answer replaced the device copy even if the reader had changed something meanwhile. | A save could flip back for a moment |
| 4 | During a refresh no story appeared until all of them (up to 15, one by one on the founder's AI server) were summarised. | Long wait with only "Summarising 3 of 12" |
| 5 | Every card redrew whenever anything changed (the refresh counter, sync status, any other card). | Extra work on every update |
| 6 | Coming back from a story always jumped to the top of the feed, and every card replayed its entrance animation. | Losing your place; not app-like |
| 7 | The sign-in check (Vercel middleware, Mumbai region) asked the hub (in the US) whether sign-in is on before looking at the person's session, about once a minute per server instance, and fetched the hub's key list on each new instance. The API did the same, and its key fetch had a 30-second limit. The app's script, style and font files went through the same check. | Slow first loads; if the hub was slow (its database sleeps when idle), a valid session could be treated as signed out and sent to sign-in |
| 8 | The hub's Studio Accounts token lasts **12 hours** and the hub has no "remember me". | Opening the app morning and evening means signing in each time |
| 9 | The AI status was checked twice a minute (two timers). | Extra requests |

## What changes
What the reader notices:
- Scrolling is smooth: cards and notes are solid, the background is drawn once on its own layer, and on touch screens the header and bottom bar aren't frosted. The look stays the same (same colours, covers, glow on hover with a mouse).
- During a refresh each story appears as soon as it is summarised.
- Coming back to the Feed, Saved or Watchlist returns to the same place; cards slide in only the first time.
- Sign-in is no longer asked because the account service was slow: a valid session is checked on the spot with the hub's public key held in the app.
- When the 12-hour session runs out while the app is open, Distill goes to the sign-in page once and comes back to the same screen (nothing unsynced is lost: it stays on the device and syncs after).

Underneath:
- `middleware.js`: checks the session first, with a built-in copy of the hub's public signing key (`HUB_KEYS`); the hub's key list only for an unknown key id (4-second limit); asks the hub's on/off switch only for people without a valid session; `/assets/` and the Apple icon skip the check.
- `backend/distill/studio_auth.py`: the same built-in key first; the hub's key list only for an unknown key, with a 4-second limit.
- `src/state.tsx`: one sync at a time; a change made during a sync is sent again straight after instead of being overwritten; background changes (detailed summaries) wait 0.8 s for more and go in one sync; anything waiting is sent when the page is hidden; the account's answer keeps unchanged objects (`keepSame`); stories shown during a refresh as they arrive (`showNow`); a small card context so cards don't redraw for unrelated changes.
- `src/components/CardView.tsx`: memoised; entrance animation only the first time a card is drawn in a visit.
- `src/App.tsx`: scroll place kept for Feed, Saved and Watchlist; the AI banner is drawn from the app's own status check (the second timer is gone).
- `src/session.ts` (new), `src/api.ts`, `src/me.ts`, `src/main.tsx`: the quiet re-sign-in when the session runs out.
- `src/styles.css`: solid surfaces, fixed aurora layer, touch-screen bars, banner style.

Not changed: the data shapes, every API route and response, the device copy (`distill.v1`) and the synced copy; the hub.

## Out of scope (needs the founder)
- **Staying signed in for longer than 12 hours.** The 12-hour limit and the missing "Keep me signed in" are in the hub (Studio Accounts, `api/_accounts/`), which a product change may not touch. A hub change could add a "Keep me signed in" option (a 30-day hub session that sends people straight back to the app without the password form) for every Studio app. Recommended as a separate change for the founder to approve.
- If the hub ever signs with a new key, Distill keeps working (it fetches the hub's key list as before, just a little slower) until the built-in copy is updated.

## Spec impact
| Criterion | Change |
|---|---|
| AC-17.1 to AC-17.9 | Added (US-17) |
| AC-3.5 | Unchanged in meaning; the banner is now drawn by the app from the same live check |

## Architecture impact
[ADR-0011](../adr/0011-local-session-check-and-sync-coalescing.md): the hub's public key in the app, the sign-in check order, and one coalesced sync at a time. ARCHITECTURE.md has a CR-0015 section.

## Verification
- New: `src/__tests__/us17_smooth.test.tsx` (12 tests), `src/__tests__/us17_middleware.test.ts` (6 tests, Node), `tests/api/test_us17_signin.py` (6 tests).
- Changed: `us15_backup_ai.test.tsx` "AC-15.4" now looks for the Feed's note by its full text, because the top banner now shows reliably as well when the live check says offline (before, a module-level quirk of the old banner hid it in that test).
- Full suites: 309 pytest and 160 Vitest, 469 of 469 passing; Ruff lint and format clean; `npm run build` passes.
- Visual check at 375 px and 1280 px, light and dark: the feed looks as before with solid cards.

## Notes
- Keep `HUB_KEYS` in `middleware.js` and `backend/distill/studio_auth.py` the same (a test checks this). The key is public; it is the hub's `/api/auth/jwks.json`.
- This is a fix (patch release): v0.11.1.
