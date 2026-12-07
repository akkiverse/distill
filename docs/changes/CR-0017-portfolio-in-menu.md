# CR-0017: My Portfolio in the menu bar on phones too

- **Status:** In review
- **Requested by:** Founder (board notes, B16)
- **Date:** 2026-12-07
- **Release:** (on release, a patch: v0.12.1)
- **Pull request:** https://github.com/akkiverse/distill/pull/36
- **Issue:** #35

## Why
B16 · Bug fix: "Currently the my portfolio is under setting menu. But i want in menu bar alongside feed watchlist saved and topics for easy access."

In v0.12.0 the Portfolio link was in the top bar, but the top bar only shows on wide screens (760 px and up). On a phone the menu is the bottom bar, which had only Feed, Watchlist, Saved and Topics, so the admin could reach My Portfolio only through Settings.

## References
None, the request came with no files or links.

## What changes
- **What the admin notices:** on a phone, the bottom menu bar has a fifth button, Portfolio (with a small pie-chart icon), after Topics. It lights up while My Portfolio is open, like the other buttons. On wide screens the top bar keeps its Portfolio link, now built from the same list so both bars always match.
- **What everyone else notices:** nothing. Readers who aren't the Distill admin, and people signed out or with sign-in off, still see the four usual buttons.
- The "My Portfolio (admin)" link in Settings stays, as a second way in.
- **Underneath:** `App.tsx` builds one menu list (the four usual items, plus Portfolio for the admin) and draws both bars from it; a new `IconPortfolio` in `components/Icons.tsx`. No API, data or style change.

## Spec impact
| Criterion | Change |
|---|---|
| AC-18.1 | Changed: "its links (menu bars and Settings)" instead of "(top bar and Settings)" |
| AC-18.20 | Added: Portfolio in both menu bars for the admin, marked current while open; nobody else sees it |

## Architecture impact
None. Front end only; no new ADR.

## Verification
- New `src/__tests__/b16_portfolio_menu.test.tsx` (4 tests): the admin's top and bottom bars read Feed, Watchlist, Saved, Topics, Portfolio with an icon in the bottom bar; Portfolio is marked current on its page; a non-admin and a signed-out visitor see only the four usual buttons. The two admin tests fail on v0.12.0 and pass with the fix.
- `us18_portfolio.test.tsx` "AC-18.1: the admin sees the links" now expects Portfolio in both bars.
- Full suites: 537 of 537 passing (356 pytest, 181 Vitest); `npm run build`, Ruff lint and format clean.
- Visual check at 360, 375 and 1280 px, light and dark: five buttons fit the phone bar with no sideways scroll; the current-page marker sits on Portfolio.

## Notes
Data saved by v0.12.0 is untouched (no stored shape changed), so a rollback to v0.12.0 would be safe.
