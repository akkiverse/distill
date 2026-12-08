# Changelog

All notable changes to Distill are recorded here. Each entry links to its change request, which explains why.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.12.2] - 2026-12-08

### Fixed
- My Portfolio: mutual funds showed their statement value instead of today's NAV after AMFI added Plan and Option columns to its daily NAV file; both layouts are read now, and a file that can't be read at all is said on the page. See [CR-0018](docs/changes/CR-0018-amfi-new-columns.md).

## [0.12.1] - 2026-12-07

### Fixed
- B16: My Portfolio is now in the menu bar on phones too. The bottom bar has a fifth button, Portfolio, after Topics (only for the Distill admin; everyone else sees the usual four), and the top bar on wide screens keeps its Portfolio link. See [CR-0017](docs/changes/CR-0017-portfolio-in-menu.md).

## [0.12.0] - 2026-12-07

### Added
- E15: My Portfolio, a private page for the Distill admin only. Upload the NSDL or CDSL statement (CAS) PDF with its password (read in memory, never kept) and add EPF, NPS, FDs, PPF, gold and cash by hand. The page shows the total, invested vs today, the mix by asset and by source, holdings with today's value and date (market prices for shares, AMFI's daily NAV for funds), facts worked out by Distill (top 10, stocks above 10%, regular vs direct plans, funds per category, emergency fund in months) and a Gemini check-up of the numbers only, in three parts, for education and not investment advice. The AI settings screen gets a Portfolio check-up box with its own switch and model. See [CR-0016](docs/changes/CR-0016-my-portfolio.md).

## [0.11.1] - 2026-12-06

### Fixed
- B14: Distill is smoother and faster. Scrolling no longer stutters on phones (solid cards instead of frosted glass behind each one, a background drawn once), each story appears as soon as it is summarised during a refresh, coming back to the Feed, Saved or Watchlist keeps your place, cards no longer redraw or replay their animation for unrelated changes, and background changes go to your account in one sync instead of one each (a save made during a sync is never undone). See [CR-0015](docs/changes/CR-0015-smooth-app-and-signin.md).
- B14: no more sign-in asked because the account service was slow: your session is checked on the spot with the hub's public key, the hub isn't asked at all while you're signed in, and the app's own files skip the check. When the 12-hour session runs out while the app is open, you go to sign-in once and come back to the same screen. See [CR-0015](docs/changes/CR-0015-smooth-app-and-signin.md).

## [0.11.0] - 2026-12-06

### Added
- I13: the AI settings screen has a "Test connection" button for Studio AI and one for the backup AI (Google Gemini). Each sends one tiny request and shows OK with how long it took, or why it failed in plain words (key missing or refused, model name not found, spend cap or quota reached, no answer). The Gemini test works with the backup switched off, uses the saved model, isn't counted in the daily limit and never pauses Gemini; one test every 10 seconds per button. See [CR-0014](docs/changes/CR-0014-ai-test-buttons.md).

## [0.10.0] - 2026-12-06

### Added
- I12: Google Gemini stands in automatically when Studio AI (the founder's own AI server) doesn't answer, for feed cards and detailed summaries, with one call per refresh, a cache, a daily request limit and a 15-minute pause if Gemini's spend cap is reached. Readers see no difference. A new admin screen, AI settings, has the backup switch, the key's status, the model name, the daily limit and today's use. See [CR-0013](docs/changes/CR-0013-gemini-backup-ai.md).

## [0.9.0] - 2026-11-27

### Added
- E11: every price in rupees first (dollars in brackets for US shares and international gold, with the rate on hover or tap), "US dollar in rupees" as an item under a new Currency filter, a small graph of today's price with an arrow on every item, and a bigger graph with 1D, 1W and 1M on an item's detail. See [CR-0012](docs/changes/CR-0012-rupees-and-trends.md).

### Changed
- Zerodha prices (Indian shares, ETFs, gold bonds, the India gold rate) are shown to everyone signed in, with an admin switch "Share Zerodha prices with other users" to turn that off. See [CR-0012](docs/changes/CR-0012-rupees-and-trends.md).

## [0.8.0] - 2026-11-27

### Added
- E10: detailed story summaries read from the real article. Feed cards show up to 10 bullet points as slides (arrows, swipe, arrow keys, dots), tapping a card shows every point, and Saved cards get a longer summary. Pages that can't be read keep the short summary. See [CR-0011](docs/changes/CR-0011-detailed-summaries.md).

## [0.7.0] - 2026-11-27

### Added
- E9: a News sources admin screen (add with an immediate feed check, edit, pause, remove, last check per source, Check all now) and Settings → Sources, where each signed-in person switches sources on or off for their own feed. See [CR-0010](docs/changes/CR-0010-news-sources.md).

### Fixed
- Wide screens no longer scroll sideways into empty space. See [CR-0010](docs/changes/CR-0010-news-sources.md).

## [0.6.1] - 2026-11-27

### Fixed
- B8: overnight, gold spot no longer brings up the amber "Prices paused" note; the calm note gives gold's own price time instead, and "Prices paused" still shows while NSE, MCX or the US market is open and the price service is silent. See [CR-0009](docs/changes/CR-0009-gold-not-paused.md).

## [0.6.0] - 2026-11-27

### Added
- E7: a theme switch in the header (System, Light, Dark), applied at once on every screen, remembered on the device with no flash when the app opens, and kept with your account so it follows you to other devices. See [CR-0008](docs/changes/CR-0008-ui-refresh.md).
- E7: every AI-summarised card gets a cover band in its topic's colour with a short theme the AI picked for the story ("The AI chip rush"), and, when the story suits one, a small diagram the AI chose: bars, a before-and-after change, a trend or a flow of steps; the post shows it full size. Every number in a diagram must be in the story's text. See [CR-0008](docs/changes/CR-0008-ui-refresh.md).

### Changed
- E7: a new look, "Night desk": deep blue-black glass in dark mode and crisp cool white in light mode, a teal-to-cyan accent with a soft glow, a frosted header, Sora headlines, topic chips with icons and smoother movement (off when the device asks for reduced motion). See [CR-0008](docs/changes/CR-0008-ui-refresh.md).

## [0.5.1] - 2026-11-27

### Fixed
- B6: searching "gold" (or choosing Gold) in the Add sheet always shows gold spot, and the India gold rate whenever the price service has it, however many gold bonds, ETFs and funds also match; when the India rate isn't there yet, its heading says why. See [CR-0007](docs/changes/CR-0007-gold-search-fixed-rows.md).

## [0.5.0] - 2026-11-26

### Added
- E5: a slim strip of up to 6 pinned prices under the header on every screen (or the Feed only, or off), each with a short name, a type badge, the price and the change; tap one for its detail. See [CR-0006](docs/changes/CR-0006-watchlist-strip.md).
- E5: a Watchlist page replaces the Prices tab: items grouped Gold, Indian shares and US shares, a star to pin each, Edit mode to reorder and remove, the strip's order and the strip setting. See [CR-0006](docs/changes/CR-0006-watchlist-strip.md).
- E5: an Add sheet with filter chips; searching "gold" lists the five kinds of gold (India gold rate, international spot, gold ETFs, Sovereign Gold Bonds, gold mutual funds), each explained in a line. See [CR-0006](docs/changes/CR-0006-watchlist-strip.md).
- E5: an item detail page: price, change, price time in IST, label, what the item is, where the price comes from, pin and remove, and the news cards that mention it. See [CR-0006](docs/changes/CR-0006-watchlist-strip.md).

### Changed
- E5: closed markets stay calm: "Markets closed, prices from the last close. NSE opens Fri 9:15 AM IST", "Prices start when the market opens", "First price when NSE opens", and a US holiday message; amber "Prices paused" only while a watched market is open. Uses the Market Gateway's market calendar when it has one, Distill's own market hours otherwise. See [CR-0006](docs/changes/CR-0006-watchlist-strip.md).
- E5: up to 20 watched items (was 10); names shown tidied ("Tata Consultancy Services", not "TATA CONSULTANCY SERV LT"). Watchlists saved by v0.4.0 keep working, with their first 6 items pinned. See [CR-0006](docs/changes/CR-0006-watchlist-strip.md).

### Removed
- E5: the folding Prices panel at the top of the Feed (replaced by the pinned strip). See [CR-0006](docs/changes/CR-0006-watchlist-strip.md).

## [0.4.0] - 2026-11-26

### Added
- A Prices watchlist at the top of the Feed (it folds away) and as its own tab: search and add up to 10 items (gold, Indian and US shares), each with its latest price, the change since the previous close and the exact time of the price in Indian time, labelled Live, Delayed or Market closed; "Prices paused" when the Market Gateway is quiet while a watched market is open, and "Markets closed, prices from the last close" when every watched market is shut; news cards that mention an item. Zerodha prices are shown to the founder only. See [CR-0005](docs/changes/CR-0005-price-watchlist.md).

## [0.3.0] - 2026-11-26

### Added
- Every card and post shows when the source published the story, in Indian time (or "Time not given by source"); cards are ordered by publish time. See [CR-0004](docs/changes/CR-0004-fresh-feed.md).
- The Feed refreshes by itself every 15 minutes while it is open and on screen, and when you come back after 15 minutes or more; "Last updated" at the top, "Updated" on a card that replaced an older report, and a "N new" pill so the page never jumps while reading. See [CR-0004](docs/changes/CR-0004-fresh-feed.md).

### Changed
- Opening the Feed refreshes it when the last refresh is 15 minutes old or more (was 3 hours). See [CR-0004](docs/changes/CR-0004-fresh-feed.md).

## [0.2.1] - 2026-11-26

### Fixed
- The "AI is offline right now" note no longer stays after the AI is back, and the next refresh replaces headline-only cards with AI summaries. See [CR-0003](docs/changes/CR-0003-ai-offline-note.md).

## [0.2.0] - 2026-11-26

### Changed
- Topics and saved cards are kept in each signed-in person's account in a hosted database (Neon), so they follow you to any device; the home data server is no longer used. See [CR-0002](docs/changes/CR-0002-neon-sync.md).

## [0.1.0] - 2026-11-25

### Added
- First version (MVP), built from the approved spec. See [CR-0001](docs/changes/CR-0001-mvp.md).

[0.12.2]: https://github.com/akkiverse/distill/pull/38
[0.12.1]: https://github.com/akkiverse/distill/pull/36
[0.12.0]: https://github.com/akkiverse/distill/pull/34
[0.11.1]: https://github.com/akkiverse/distill/pull/32
[0.11.0]: https://github.com/akkiverse/distill/pull/30
[0.10.0]: https://github.com/akkiverse/distill/pull/28
[0.9.0]: https://github.com/akkiverse/distill/pull/26
[0.8.0]: https://github.com/akkiverse/distill/pull/24
[0.7.0]: https://github.com/akkiverse/distill/pull/22
[0.6.1]: https://github.com/akkiverse/distill/pull/20
[0.6.0]: https://github.com/akkiverse/distill/pull/19
[0.5.1]: https://github.com/akkiverse/distill/pull/17
[0.5.0]: https://github.com/akkiverse/distill/pull/16
[0.4.0]: https://github.com/akkiverse/distill/pull/14
[0.3.0]: https://github.com/akkiverse/distill/pull/12
[0.2.1]: https://github.com/akkiverse/distill/pull/10
[0.2.0]: https://github.com/akkiverse/distill/pull/9
[0.1.0]: https://github.com/akkiverse/distill/pull/7
