# CR-0018: Fund NAVs not read since AMFI added columns to its NAV file

- **Status:** Released
- **Requested by:** Founder (8 Dec 2026, after Market Gateway showed "AMFI sent no gold fund NAVs"; the same file feeds My Portfolio)
- **Date:** 2026-12-08
- **Release:** v0.12.2 (2026-12-08; bug fix, patch version)
- **Pull request:** [#38](https://github.com/akkiverse/distill/pull/38)
- **Issue:** #37, milestone v0.12.2

## Why
AMFI changed its free daily NAV file (`NAVAll.txt`) in December 2026. Each scheme line now has 8 columns,
`Scheme Code;ISIN Div Payout/ ISIN Growth;ISIN Div Reinvestment;Scheme Name;Plan;Option;Net Asset Value;Date`,
instead of 6. My Portfolio read the NAV from the fifth column, which is now the plan ("Direct Plan"), so no fund was found and every mutual fund quietly showed its statement value and date instead of today's NAV, with no note saying why.

## References
None attached. AMFI's file checked on 8 Dec 2026 (the header above). Market Gateway has the same fix in its CR-0006.

## What changes
- **What the founder notices:** mutual funds on My Portfolio show "Fund NAV (AMFI)" with the latest date again. If AMFI ever changes the file so that nothing in it can be read, the page says "Today's fund prices (AMFI) can't be read right now" instead of quietly using the statement values.
- **Underneath:** `backend/distill/navs.py` takes the NAV and date from the last two columns (old and new layouts both work) and skips lines that don't start with a scheme code; a downloaded file with no readable line at all raises `NavsUnavailable`. An empty result is never cached.

## Spec impact
| Criterion | Change |
|---|---|
| AC-18.10 | Changed: both AMFI layouts are read; a file with no readable line counts as "can't be read" |

## Architecture impact
None. No new setting, table or dependency; stored data untouched, so rolling back to v0.12.1 is safe.

## Verification
- `tests/api/test_us18_portfolio.py::test_ac_18_10_amfi_eight_column_file_parsed` and `test_ac_18_10_unreadable_amfi_file_is_said_on_the_page` (the live adapter on a mock AMFI answer: 8-column file read, unreadable file refused, a fund not in the file is simply missing).
- Full suites: 358 pytest and 181 Vitest, 539 of 539 passing; Ruff lint and format clean.
