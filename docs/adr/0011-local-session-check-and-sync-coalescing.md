# ADR-0011: Check sessions with the hub's public key held in the app, and sync one coalesced copy at a time

- **Status:** Accepted
- **Date:** 2026-12-06
- **Change request:** [CR-0015](../changes/CR-0015-smooth-app-and-signin.md)

## Context
The founder reported lag and being asked to sign in again and again (B14). Distill's sign-in check (Vercel Routing Middleware, which runs in Mumbai) asked the Studio Accounts hub (in the US, whose Python function and database sleep when idle) whether sign-in is on before it looked at the person's session, and each new server instance fetched the hub's key list before it could check any session; the API did the same with a 30-second limit. A slow hub meant slow pages and, at worst, a valid session treated as signed out. On the device, every background change sent the whole account copy to the server and back, and a sync's answer could overwrite a change made while it was on its way.

## Decision
1. **The hub's public signing key is kept in the app** (`HUB_KEYS` in `middleware.js` and `backend/distill/studio_auth.py`, the same copy, checked by a test). A session is checked with it on the spot. Only a token signed with a key id Distill doesn't know is checked against the hub's key list (`/api/auth/jwks.json`), with a 4-second limit. Public keys are meant to be published, so this weakens nothing: forged, expired and other-app tokens are refused exactly as before.
2. **The session is checked before the hub's sign-in switch.** A valid session passes without asking the hub; the switch (cached for a minute, as before) is only asked for people without one. `/assets/` (the built scripts, styles and fonts, which hold no private data) skip the check, like the icons already did. The matcher stays `/:path*`, so nothing new is left unguarded by a matcher mistake.
3. **One sync at a time, coalesced.** The device sends its copy, and if it changed while the sync was on its way it doesn't take the answer wholesale; it sends the newer copy straight after. Background changes wait 0.8 seconds for more and go together; anything waiting is sent when the page is hidden. The server's merge rules are unchanged.

## Consequences
- Signed-in pages and API calls no longer wait on the hub at all; a slow or sleeping hub can't sign anyone out.
- If the hub starts signing with a new key, Distill still works (through the key list) until `HUB_KEYS` is updated; update both copies together.
- Switching a person off in the hub still takes effect when their 12-hour token ends, as before (the token was always trusted until it expired).
- How long a sign-in lasts is still the hub's 12 hours. A "Keep me signed in" belongs in the hub and is out of scope for a product change.
