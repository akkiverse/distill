# ADR-0010: Gemini as a backup AI behind Studio AI, with its limits kept in the account database

- **Status:** Accepted
- **Date:** 2026-12-06
- **Change request:** [CR-0013](../changes/CR-0013-gemini-backup-ai.md)

## Context
Distill's only AI is the founder's own server (Studio AI). When that computer is off, readers get headline-only cards. The founder asked (I12) for Google Gemini to take over automatically, at low cost and never above his monthly limit (a USD 10 spend cap on the Gemini project), without changing how Studio AI works and without changing the shared `studio_ai.py` kit other apps use. The Studio rule "products never call AI providers directly or hold AI keys" is overridden here by the founder's explicit request for this product only; the key stays a Vercel variable (`GEMINI_API_KEY`, Production) that nobody types into the app.

Distill runs as Vercel functions: many short-lived instances, nothing kept between calls, a 120-second limit per call.

## Decision
1. **A router in front of the two AIs** (`backup.py`): `RoutedCurator` and `RoutedDetailer` call the unchanged `StudioAICurator` / `StudioAIDetailer` first, and Gemini only on `AIUnavailable`. A bad Studio AI answer (`AIError`, schema mismatch) is handled exactly as before. Without `GEMINI_API_KEY` the live curator and detailer are the plain Studio AI ones, so Distill is then exactly v0.9.0.
2. **Fail fast without touching the kit:** Distill calls the kit's own `status(quick=True, timeout=5)` before using Studio AI (at most once a minute while it answers). A failed check or call skips Studio AI for 5 minutes, kept both in memory and in `distill_settings` (`studio_ai_skip`) so every instance skips it. The kit's own waits (20-second connect, 90-second answer) are unchanged for real calls.
3. **Shared limits in the account database** (`ai_control.py`): the admin's settings, the 15-minute pause after 429/402, Gemini's last error, an atomic per-day request counter (`insert … on conflict … where requests < limit returning`), token totals and a small cache (`distill_ai_cache`) live in Neon, read at most every 30 seconds per instance. If they can't be read, Gemini isn't used (the limit couldn't be kept); Studio AI is still tried. Previews and tests keep the same state in memory.
4. **One Gemini call per refresh:** the app first asks `POST /api/feed/curate-batch`. While Studio AI answers, it replies `mode: "studio"` at once and the app curates story by story with `/api/feed/curate`, unchanged. While Gemini stands in, every story goes in one call with short ids (1 to 15); answers are mapped back by id, unknown or repeated ids are ignored, and an answer cut off by the token limit keeps its complete stories.
5. **Flat schemas:** Gemini's answer puts the diagram's fields at the top level (`visual_kind`, `visual_points`, …); Python puts them back in Studio AI's shape so the same checks run on both.
6. **Thinking and temperature per model family:** Google's docs (checked 6 Dec 2026) say Gemini 3.5 Flash-Lite and later ignore `temperature` (and later models will refuse it with an error), and that `thinking_level` replaces `thinking_budget` from Gemini 3. So: Gemini 3 and later get `thinking_level="minimal"` (Pro: `"low"`) and no temperature; Gemini 2.5 gets `thinking_budget=0` (Pro: 128) and temperature 0; older 2.x models get temperature 0. The founder asked for temperature 0; for the default model it has no effect, and the system instruction keeps answers steady.

## Consequences
- Readers keep full cards when the founder's computer is off; the admin sees which AI made each card and today's Gemini use.
- Each Gemini call costs a few database round trips (settings, count, totals); Studio AI calls cost none extra apart from the once-a-minute check.
- The 3-at-once limit is per instance; across instances the daily limit and Google's spend cap are the real guards.
- The 5-second check can, on a slow Tailscale handshake, find Studio AI late and hand a few minutes to Gemini; the daily limit bounds the cost.
