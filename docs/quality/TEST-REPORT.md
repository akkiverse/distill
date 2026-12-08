# Distill: Test report

**Run:** 2026-12-08 · **Commit:** latest on `cr/0018-amfi-new-columns` (CR-0018) · **Result:** 539 of 539 tests passing (358 pytest, 181 Vitest); every acceptance criterion covered (AC-18.10 changed) · **Database tests:** against throwaway local Postgres databases started by the test run · **Build:** `npm run build` passes; Ruff lint and format clean

Previous runs: CR-0017 (2026-12-07) 537 of 537 passing; CR-0015 (2026-12-06) 469 of 469 passing; CR-0014 (2026-12-06) 445 of 445 passing; CR-0013 (2026-12-06) 419 of 419 passing; CR-0012 (2026-11-27) 355 of 355 passing; CR-0011 (2026-11-27) 308 of 308 passing; CR-0010 (2026-11-27) 257 of 257 passing; CR-0009 (2026-11-27) 228 of 228 passing; CR-0008 (2026-11-27) 225 of 225 passing; CR-0007 (2026-11-26) 202 of 202 passing; CR-0006 (2026-11-26) 194 of 194 passing; CR-0005 (2026-11-26) 132 of 132 passing; CR-0004 (2026-11-26) 81 of 81 passing; CR-0003 (2026-11-26) 63 of 63 passing; CR-0002 (2026-11-26) 58 of 58 passing; CR-0001 (2026-11-25) 51 of 51 passing.

## Traceability: acceptance criteria to tests

| Criterion | Test | Result |
|---|---|---|
| AC-1.1 | `test_us1_topics.py::test_ac_1_1_offers_at_least_ten_sections`; `us1_topics.test.tsx` "AC-1.1" | Pass |
| AC-1.2 | `test_us1_topics.py::test_ac_1_2_topics_saved_to_account_and_read_back`; `us1_topics.test.tsx` "AC-1.2" | Pass |
| AC-1.3 | `test_us1_topics.py::test_ac_1_3_refresh_without_sections_is_refused`; `us1_topics.test.tsx` "AC-1.3" | Pass |
| AC-2.1 | `test_us2_fetch.py::test_ac_2_1_only_keyword_matches_go_to_ai` | Pass |
| AC-2.2 | `test_us2_fetch.py::test_ac_2_2_same_story_from_two_sources_appears_once` | Pass |
| AC-2.3 | `test_us2_fetch.py::test_ac_2_3_failed_or_slow_source_is_named_and_others_still_return`, `test_ac_2_3_timeout_is_eight_seconds` | Pass |
| AC-2.4 | `test_us2_fetch.py::test_ac_2_4_at_most_fifteen_articles_go_to_ai` | Pass |
| AC-3.1 | `test_us3_curation.py::test_ac_3_1_low_relevance_produces_no_card` | Pass |
| AC-3.2 | `test_us3_curation.py::test_ac_3_2_summary_at_most_400_and_two_to_four_points` | Pass |
| AC-3.3 | `test_us3_curation.py::test_ac_3_3_figures_not_in_the_text_are_dropped` | Pass |
| AC-3.4 | `test_us3_curation.py::test_ac_3_4_ai_offline_gives_headline_cards`; `us4_feed.test.tsx` "AC-3.4" | Pass |
| AC-3.5 | `cr0003_ai_back.test.tsx` "AC-3.5" (online check hides the note over old headline-only cards; offline check shows it) | Pass |
| AC-3.6 | `test_us3_curation.py::test_ac_3_6_ai_summary_replaces_headline_only_copy`; `cr0003_ai_back.test.tsx` "AC-3.6" (refresh re-sends headline-only stories; device fallback merge) | Pass |
| AC-4.1 | `us4_feed.test.tsx` "AC-4.1" | Pass |
| AC-4.2 | `us4_feed.test.tsx` "AC-4.2"; `us11_look.test.tsx` "AC-11.5, AC-4.2 (changed CR-0008)"; `test_us11_look_and_diagrams.py::test_ac_11_5_an_invented_number_drops_the_diagram` | Pass |
| AC-4.3 | `us4_feed.test.tsx` "AC-4.3" | Pass |
| AC-4.4 | `us4_feed.test.tsx` "AC-4.4" | Pass |
| AC-4.5 | `us4_feed.test.tsx` "AC-4.5" (both directions, 15 minutes; changed CR-0004) | Pass |
| AC-5.1 | `us5_post.test.tsx` "AC-5.1" | Pass |
| AC-5.2 | `us5_post.test.tsx` "AC-5.2" | Pass |
| AC-6.1 | `test_us6_save_expire.py::test_ac_6_1_unsaved_card_older_than_24_hours_is_removed`; `us6_saved.test.tsx` "AC-6.1" | Pass |
| AC-6.2 | `test_us6_save_expire.py::test_ac_6_2_saved_card_older_than_24_hours_stays`; `us6_saved.test.tsx` "AC-6.2" (2) | Pass |
| AC-6.3 | `test_us6_save_expire.py::test_ac_6_3_newer_card_on_same_story_replaces_older`, `test_ac_6_3_saved_card_is_never_replaced` | Pass |
| AC-6.4 | `test_us6_save_expire.py::test_ac_6_4_unsaved_card_follows_normal_expiry`; `us6_saved.test.tsx` "AC-6.4" | Pass |
| AC-6.5 | `test_us6_save_expire.py::test_ac_6_5_saved_on_one_device_appears_on_another` | Pass |
| AC-6.6 | `test_us6_save_expire.py::test_ac_6_6_database_offline_answers_will_sync_later`; `us6_saved.test.tsx` "AC-6.6" | Pass |
| AC-7.1 | `test_us7_account.py::test_ac_7_1_topics_and_cards_follow_the_person_to_another_device` (real Postgres) | Pass |
| AC-7.2 | `test_us7_account.py::test_ac_7_2_table_is_created_when_missing` (real Postgres, fresh database) | Pass |
| AC-7.3 | `test_us7_account.py::test_ac_7_3_without_a_database_everything_stays_on_the_device` | Pass |
| AC-7.4 | `test_us7_account.py::test_ac_7_4_unreachable_database_says_will_sync_later` | Pass |
| AC-7.5 | `test_us7_account.py::test_ac_7_5_two_devices_syncing_at_once_keep_both_changes` (8 syncs at once; fails if the row lock is removed) | Pass |
| AC-7.6 | `test_us7_account.py::test_ac_7_6_rows_saved_by_v0_1_0_read_unchanged` (compatibility with v0.1.0 data) | Pass |
| AC-8.1 | `us8_fresh_feed.test.tsx` "AC-8.1" (format and Indian time incl. midnight and noon; card and post detail) | Pass |
| AC-8.2 | `us8_fresh_feed.test.tsx` "AC-8.2" (missing and unreadable publish time) | Pass |
| AC-8.3 | `us8_fresh_feed.test.tsx` "AC-8.3" | Pass |
| AC-8.4 | `us8_fresh_feed.test.tsx` "AC-8.4" (15-minute timer with fake clock; none in the background; refresh on coming back; none on coming back early) | Pass |
| AC-8.5 | `test_us8_fresh_feed.py::test_ac_8_5_known_links_are_not_sent_to_the_ai_again`; `us8_fresh_feed.test.tsx` "AC-8.5" (dropped story sent as known; headline-only not) | Pass |
| AC-8.6 | `test_us8_fresh_feed.py` (4 tests: replacement label, arriving together, saved card, sync from an older copy); `us8_fresh_feed.test.tsx` "AC-8.6"; compatibility: `test_ac_8_6_cards_saved_by_v0_2_1_still_read` | Pass |
| AC-8.7 | `us8_fresh_feed.test.tsx` "AC-8.7" (held while scrolled down, the replaced card stays on screen, "1 new" pill scrolls to the top; at the top cards appear at once; scrolling up releases) | Pass |
| AC-8.8 | `us8_fresh_feed.test.tsx` "AC-8.8" ("Last updated 10:42 AM", next refresh 15 minutes later) | Pass |
| AC-9.1 | `test_us9_watchlist.py::test_ac_9_1_search_by_symbol_or_name`, `test_ac_9_1_search_is_capped_at_20`, Postgres: `test_ac_9_13_postgres_market_works_as_the_app_role`; `us9_prices.test.tsx` "AC-9.1" | Pass |
| AC-9.2 (changed CR-0006) | `test_us9_watchlist.py::test_ac_9_2_watchlist_kept_in_account_newer_wins`, `test_ac_9_2_twenty_first_item_is_refused` (20 allowed, 21st refused; items 11 to 20 in `more`); `us9_prices.test.tsx` "AC-9.2" | Pass |
| AC-9.3 | `test_us9_watchlist.py::test_ac_9_3_adding_or_opening_upserts_watch_symbols`, `test_ac_9_3_unknown_keys_are_not_watched`, Postgres test (first_wanted_at kept); `us9_prices.test.tsx` "AC-9.3" | Pass |
| AC-9.4 | `test_us9_watchlist.py::test_ac_9_4_price_change_and_time`; `us9_prices.test.tsx` "AC-9.4" (Rs and $ formats, green and red, "26 Nov, 2:41 PM IST") | Pass |
| AC-9.5 | `test_us9_watchlist.py::test_ac_9_5_labels` (7 cases), `test_ac_9_5_labels_reach_the_app`; `us9_prices.test.tsx` "AC-9.5" | Pass |
| AC-9.6 (changed CR-0006, CR-0009) | `test_us9_watchlist.py::test_ac_9_6_paused_after_two_minutes`; `us9_prices.test.tsx` "AC-9.6" (paused only while NSE is open); `us10_watchlist.test.tsx` "AC-10.8" ; `us10_watchlist.test.tsx` "AC-10.14" (paused kept for NSE, MCX and US) | Pass |
| AC-9.7 (changed CR-0006) | `test_us9_watchlist.py::test_ac_9_7_waiting_and_error`; `us9_prices.test.tsx` "AC-9.7" ("First price when NSE opens, Fri 9:15 AM IST" while closed, "Waiting for the first price" while open, error keeps the last price) | Pass |
| AC-9.8 | `test_us9_watchlist.py::test_ac_9_8_zerodha_prices_for_the_founder_only` (user, signed out, empty role), `test_ac_9_8_founder_sees_zerodha`, `test_ac_9_8_role_comes_from_studio_accounts`; `us9_prices.test.tsx` "AC-9.8" | Pass |
| AC-9.9 (changed CR-0006) | `us9_prices.test.tsx` "AC-9.9" (3 tests: market hours incl. US daylight saving and weekends; one read for all items, again after 30 s, none in the background; none on the Feed with the strip Off); `us10_watchlist.test.tsx` "AC-10.9", "AC-10.11" | Pass |
| AC-9.10 | `test_us9_watchlist.py::test_ac_9_10_not_set_up_and_offline`, `test_ac_9_10_unreachable_market_database`; `us9_prices.test.tsx` "AC-9.10" (2 tests) | Pass |
| AC-9.11 (changed CR-0006) | `test_us9_watchlist.py::test_ac_9_11_order_is_kept`; `us9_prices.test.tsx` "AC-9.11" (Edit mode) | Pass |
| AC-9.12 (changed CR-0006) | `us9_prices.test.tsx` "AC-9.12" (row links to the item's detail; symbol and name matches, whole words only, empty state) | Pass |
| AC-9.13 | `test_us9_watchlist.py::test_ac_9_13_market_url_is_its_own`, `test_ac_9_13_only_watch_symbols_is_written` (code scan), `test_ac_9_13_postgres_market_works_as_the_app_role` (real SQL as a role with only the contract's `app` rights; writing prices is refused) | Pass |
| AC-9.14 | `us9_prices.test.tsx` "AC-9.14" | Pass |
| AC-9.15 (changed CR-0006) | `test_us9_watchlist.py::test_ac_9_15_markets_closed_when_every_item_is_closed`, `::test_ac_9_15_one_open_market_keeps_prices_paused`; `us9_prices.test.tsx` "AC-9.15" (3: closed with the next opening, open still paused, the clock fallback) | Pass |
| AC-10.1 | `test_us10_watchlist_strip.py::test_ac_10_1_short_names_for_the_strip`; `us10_watchlist.test.tsx` "AC-10.1" (2: short name, badge, price, change, detail link, "2 more slots · Edit"; six pinned in order) | Pass |
| AC-10.2 | `test_us10_watchlist_strip.py::test_ac_10_6_and_10_2_items_carry_kind_and_group`; `us10_watchlist.test.tsx` "AC-10.2" (navigation, `#/prices` opens the Watchlist, groups with counts) | Pass |
| AC-10.3 | `test_us10_watchlist_strip.py::test_ac_10_3_pins_kept_in_the_account_newer_wins`; `us10_watchlist.test.tsx` "AC-10.3" (2: star with `aria-pressed`, 7th refused, synced; new items pinned while there is room) | Pass |
| AC-10.4 | `us10_watchlist.test.tsx` "AC-10.4" (2: within-group up and down, drag within a group, no drop across groups, remove; strip order by buttons and drag) | Pass |
| AC-10.5 | `test_us10_watchlist_strip.py::test_ac_10_5_searching_gold_lists_every_gold_type`, `::test_ac_10_5_filter_chips_and_gold_with_nothing_typed`, `::test_ac_10_5_twenty_results_keep_the_kinds_apart`; `us10_watchlist.test.tsx` "AC-10.5" (2: five headings with explanations, Added, chips send `group`) | Pass |
| AC-10.6 | `test_us10_watchlist_strip.py::test_ac_10_6_category_is_worked_out_when_the_gateway_has_none` (12 cases), `::test_ac_10_6_the_gateways_category_wins`, Postgres E1 test (category column alone marks a gold ETF); `us10_watchlist.test.tsx` "AC-10.6" (badges) | Pass |
| AC-10.7 | `us10_watchlist.test.tsx` "AC-10.7" (2: SGB detail with price, change, closed line with next opening, "What this is", source, news, note, pin and remove; item no longer in the list) | Pass |
| AC-10.8 (changed CR-0009) | `us10_watchlist.test.tsx` "AC-10.8" (2: every message and when amber shows; the strip's one-line note and Watchlist link) ; `us10_watchlist.test.tsx` "AC-10.14" (gold spot wording) | Pass |
| AC-10.9 | `test_us10_watchlist_strip.py::test_ac_10_9_clock_fallback_knows_the_next_opening`, `::test_ac_10_9_gateway_calendar_is_used_when_it_fits`, `::test_ac_10_9_a_stale_row_is_replaced_by_the_clock`, `::test_ac_10_9_works_with_the_gateway_as_released`, Postgres: `::test_ac_10_9_postgres_against_the_gateway_as_released`, `::test_ac_10_9_postgres_against_the_gateway_with_e1`; `us10_watchlist.test.tsx` "AC-10.9" | Pass |
| AC-10.10 | `test_us10_watchlist_strip.py::test_ac_10_10_tidy_names` (11 cases); `us10_watchlist.test.tsx` "AC-10.10" | Pass |
| AC-10.11 | `test_us10_watchlist_strip.py::test_ac_10_11_strip_setting_kept_in_the_account`; `us10_watchlist.test.tsx` "AC-10.11" (Every screen, Feed only, Off; synced; no reads with Off) | Pass |
| AC-10.12 | `test_us10_watchlist_strip.py::test_ac_10_12_v040_account_copy_is_upgraded`, `::test_ac_10_12_a_v040_device_cant_wipe_the_new_fields`, `::test_ac_10_12_v050_copy_stays_readable_by_v040`, `::test_ac_10_12_migration_tidies_any_copy`; `us10_watchlist.test.tsx` "AC-10.12" (2: v0.4.0 device copy upgraded and shown on the strip; items 11 to 20 kept apart, bad data tidied) | Pass |
| AC-10.13 | `test_cr0007_gold_search.py::test_ac_10_13_gold_spot_and_india_rate_survive_a_crowd_of_matches`, `::test_ac_10_13_everyone_else_still_gets_gold_spot_but_not_the_zerodha_rate`, `::test_ac_10_13_fixed_rows_only_when_the_words_fit`, `::test_ac_10_13_an_exact_symbol_match_still_leads`, `::test_ac_10_13_missing_rows_are_simply_not_there`, `::test_ac_10_13_bonds_come_after_the_other_gold_rows`, Postgres: `::test_ac_10_13_postgres_crowded_gateway`; `us10_watchlist.test.tsx` "AC-10.13" (the India rate heading explains itself) | Pass |
| AC-10.14 (added CR-0009) | `us10_watchlist.test.tsx` "AC-10.14" (3 tests: overnight with shares and gold, and gold alone, by server states and the device clock; Prices paused kept for NSE, MCX and US; the Watchlist with only gold spot) | Pass |
| AC-11.1 | `test_us11_look_and_diagrams.py::test_ac_11_1_the_choice_is_kept_in_the_account`; `us11_look.test.tsx` "AC-11.1" (switch, every screen, kept on the device and sent to the account) and "AC-11.1: a theme kept in the account is applied when the app opens" | Pass |
| AC-11.2 | `us11_look.test.tsx` "AC-11.2" (runs the start-up script from `index.html`: theme set, bar colour matches, a damaged copy ignored) | Pass |
| AC-11.3 | `test_us11_look_and_diagrams.py::test_ac_11_3_the_theme_chosen_last_wins`, `::test_ac_11_3_a_v0_5_1_device_cannot_overwrite_a_newer_choice`, `::test_ac_11_1_the_choice_is_kept_in_the_account` | Pass |
| AC-11.4 | `test_us11_look_and_diagrams.py::test_ac_11_4_cover_theme_from_the_ai`, `::test_ac_11_4_cover_theme_rules`, `::test_ac_11_4_no_cover_means_an_empty_theme`; `us11_look.test.tsx` "AC-11.4" | Pass |
| AC-11.5 | `test_us11_look_and_diagrams.py::test_ac_11_5_change_with_numbers_from_the_text`, `::test_ac_11_5_trend_and_bars_from_the_text`, `::test_ac_11_5_an_invented_number_drops_the_diagram`, `::test_ac_11_5_too_few_or_too_many_points_are_dropped`, `::test_ac_11_5_steps_rules`, `::test_ac_11_5_none_and_malformed_answers_give_no_diagram`, `::test_ac_11_5_the_prompt_asks_for_a_cover_and_a_diagram`; `us11_look.test.tsx` "AC-11.5, AC-4.2" | Pass |
| AC-11.6 | `us11_look.test.tsx` "AC-11.6: each kind draws on the card and the post" and "AC-11.6: the text version says which way a change went" | Pass |
| AC-11.7 | `test_us11_look_and_diagrams.py::test_ac_11_7_cards_and_settings_saved_by_v0_5_1_read_unchanged`, `::test_ac_11_7_what_v0_6_0_saves_stays_readable_by_v0_5_1`; `us11_look.test.tsx` "AC-11.7" | Pass |
| AC-12.1 | `test_us12_news_sources.py::test_ac_12_1_admin_only_and_starts_with_todays_sources`; `us12_sources.test.tsx` "AC-12.1: the News sources screen is for the Distill admin only" and "AC-12.1, AC-12.2" | Pass |
| AC-12.2 | `test_us12_news_sources.py::test_ac_12_2_check_all_records_ok_counts_and_failing_since`; `us12_sources.test.tsx` "AC-12.1, AC-12.2" and "AC-12.2: the screen checks every source by itself" | Pass |
| AC-12.3 | `test_us12_news_sources.py::test_ac_12_3_a_new_feed_is_checked_and_saved_only_when_it_has_stories`, `::test_ac_12_3_a_bad_feed_is_refused_with_a_plain_reason_and_not_stored` (6 cases), `::test_ac_12_3_duplicates_bad_addresses_and_missing_fields_are_refused`; `us12_sources.test.tsx` "AC-12.3" | Pass |
| AC-12.4 | `test_us12_news_sources.py::test_ac_12_4_edit_name_sections_and_a_checked_new_address` | Pass |
| AC-12.5 | `test_us12_news_sources.py::test_ac_12_5_pause_resume_and_remove`; `us12_sources.test.tsx` "AC-12.5" | Pass |
| AC-12.6 | `test_us12_news_sources.py::test_ac_12_6_each_persons_switches_are_saved_to_their_account_and_newest_wins`, `::test_ac_12_6_person_list_shows_active_sources_only`; `us12_sources.test.tsx` "AC-12.6" | Pass |
| AC-12.7 | `test_us12_news_sources.py::test_ac_12_7_a_refresh_leaves_out_the_persons_switched_off_sources`, `::test_ac_12_6_person_list_shows_active_sources_only`; `us12_sources.test.tsx` "AC-12.7" | Pass |
| AC-12.8 | `test_us12_news_sources.py::test_ac_12_8_signed_out_visitors_use_every_active_source`; `us12_sources.test.tsx` "AC-12.8" | Pass |
| AC-12.9 | `us12_sources.test.tsx` "AC-12.9" | Pass |
| AC-12.10 | `test_us12_news_sources.py::test_ac_12_10_built_in_list_asks_exactly_what_v0_6_1_asked`, `::test_ac_12_10_an_unreadable_list_falls_back_to_the_built_in_one`, `::test_ac_12_10_state_saved_by_v0_6_1_loads_unchanged`, `::test_ac_12_10_the_list_is_kept_in_the_account_database` | Pass |
| AC-13.1 | `test_us13_detailed_summaries.py::test_ac_13_1_main_text_keeps_article_paragraphs_only`, `::test_ac_13_1_main_text_without_article_tag_uses_all_paragraphs`, `::test_ac_13_1_live_reader_fetches_the_page`, `::test_ac_13_1_detail_route_reads_article_and_answers_points`, `::test_ac_13_1_live_detailer_uses_studio_ai_with_schema` | Pass |
| AC-13.2 | `test_us13_detailed_summaries.py::test_ac_13_2_points_with_numbers_not_in_the_article_are_dropped`, `::test_ac_13_2_summary_sentences_with_unknown_numbers_are_dropped`, `::test_ac_13_2_detail_route_applies_the_number_rule` | Pass |
| AC-13.3 | `test_us13_detailed_summaries.py::test_ac_13_3_answer_carries_no_article_text`, `::test_ac_13_3_stored_card_has_no_article_text_and_keeps_the_link`; `us13_detail.test.tsx` "AC-13.8: detailed summaries are made in the background" (stored card has no article text) | Pass |
| AC-13.4 | `test_us13_detailed_summaries.py::test_ac_13_4_unreadable_pages` (4 cases), `::test_ac_13_4_slow_site_is_unreadable`, `::test_ac_13_4_redirect_to_private_address_is_refused`, `::test_ac_13_4_redirects_are_followed_to_the_article`, `::test_ac_13_4_google_news_links_are_unreadable_without_a_request`, `::test_ac_13_4_route_answers_unavailable_and_does_not_call_ai`, `::test_ac_13_4_unusable_ai_answer_is_error` (3 cases), `::test_ac_13_4_short_text_minimum_is_meaningful`; `us13_detail.test.tsx` "AC-13.4" (2 tests) | Pass |
| AC-13.5 | `test_us13_detailed_summaries.py::test_ac_13_5_summary_is_at_most_five_sentences`; `us13_detail.test.tsx` "AC-13.5: on the Saved screen" | Pass |
| AC-13.6 | `test_us13_detailed_summaries.py::test_ac_13_6_at_most_ten_clean_points`, `::test_ac_13_6_card_holds_up_to_ten_points`; `us13_detail.test.tsx` "AC-13.6" (4 tests: slide sizes, bullets only with dots, arrows, swipe) | Pass |
| AC-13.7 | `us13_detail.test.tsx` "AC-13.7: keyboard users move between slides" and "AC-13.7: tapping the card opens the full view"; visual check below | Pass |
| AC-13.8 | `test_us13_detailed_summaries.py::test_ac_13_8_merge_keeps_a_detailed_summary_from_either_copy`, `::test_ac_13_8_ready_beats_unavailable_on_merge`, `::test_ac_13_8_account_sync_keeps_detailed_summaries`, `::test_ac_13_8_state_round_trip_through_the_api`; `us13_detail.test.tsx` "AC-13.8" (4 tests) | Pass |
| AC-13.9 | `test_us13_detailed_summaries.py::test_ac_13_9_ai_offline_answers_offline`, `::test_ac_13_9_ai_not_set_up_reads_no_page`, `::test_ac_13_9_ai_error_answers_error`; `us13_detail.test.tsx` "AC-13.9" (2 tests) | Pass |
| AC-13.10 | `test_us13_detailed_summaries.py::test_ac_13_10_v070_cards_load_without_detail`, `::test_ac_13_10_v070_state_syncs_and_keeps_saved_cards`; `test_us11_look_and_diagrams.py::test_ac_11_7_what_v0_6_0_saves_stays_readable_by_v0_5_1` (only optional fields added); `us13_detail.test.tsx` "AC-13.10"; all earlier suites unchanged and passing | Pass |
| AC-9.4 (changed CR-0012) | `us9_prices.test.tsx` "AC-9.4"; `us10_watchlist.test.tsx` "AC-10.1", "AC-10.7"; `us14_rupees.test.tsx` "AC-14.1" | Pass |
| AC-9.8 (changed CR-0012) | `test_us14_rupees_trend.py::test_ac_9_8_signed_in_users_see_zerodha_while_shared`, `::test_ac_14_9_founder_switch`; sharing Off: `test_us9_watchlist.py::test_ac_9_8_zerodha_prices_for_the_founder_only`, `test_us10_watchlist_strip.py::test_ac_9_8_india_gold_rate_and_bonds_are_founder_only`, `test_cr0007_gold_search.py::test_ac_10_13_everyone_else_still_gets_gold_spot_but_not_the_zerodha_rate`; `us14_rupees.test.tsx` "AC-9.8 (changed CR-0012)" | Pass |
| AC-9.13 (changed CR-0012) | `test_us9_watchlist.py::test_ac_9_13_only_watch_symbols_is_written`; `test_us14_rupees_trend.py::test_ac_14_8_postgres_history_and_fx_as_the_app_role` | Pass |
| AC-14.1 | `test_us14_rupees_trend.py::test_ac_14_1_dollar_prices_come_with_rupee_prices`; `us14_rupees.test.tsx` "AC-14.1" (2 tests) | Pass |
| AC-14.2 | `test_us14_rupees_trend.py::test_ac_14_2_the_rate_and_its_time_come_with_the_prices`; `us14_rupees.test.tsx` "AC-14.2" (2 tests) | Pass |
| AC-14.3 | `test_us14_rupees_trend.py::test_ac_14_3_gold_spot_in_rupees_too`; `us14_rupees.test.tsx` "AC-14.1, AC-14.3" | Pass |
| AC-14.4 | `test_us14_rupees_trend.py::test_ac_14_4_without_a_rate_prices_show_as_before` (3 cases), `::test_ac_14_4_a_last_rate_with_an_error_is_still_used`; `us14_rupees.test.tsx` "AC-14.4" | Pass |
| AC-14.5 | `test_us14_rupees_trend.py::test_ac_14_5_the_rate_is_an_item_like_any_other`, `::test_ac_14_5_category_without_the_gateway_column`; `us14_rupees.test.tsx` "AC-14.5" | Pass |
| AC-14.6 | `test_us14_rupees_trend.py::test_ac_14_6_currency_search` (5 cases), `::test_ac_14_6_currency_filter`; `us14_rupees.test.tsx` "AC-14.6" | Pass |
| AC-14.7 | `test_us14_rupees_trend.py::test_ac_14_7_today_points_for_the_small_graph`, `::test_ac_14_7_no_history_yet_is_an_empty_line`; `us14_rupees.test.tsx` "AC-14.7" (3 tests) | Pass |
| AC-14.8 | `test_us14_rupees_trend.py::test_ac_14_8_week_and_month`, `::test_ac_14_8_gateway_without_history`, `::test_ac_14_8_history_follows_who_may_see`, `::test_ac_14_8_postgres_history_and_fx_as_the_app_role`; `us14_rupees.test.tsx` "AC-14.8" (3 tests) | Pass |
| AC-14.9 | `test_us14_rupees_trend.py::test_ac_14_9_founder_switch`, `::test_ac_14_9_only_the_founder_changes_it` (2 cases), `::test_ac_14_9_postgres_switch`; `us14_rupees.test.tsx` "AC-14.9" (2 tests) | Pass |
| AC-14.10 | `test_us14_rupees_trend.py::test_ac_14_10_unreadable_switch_means_founder_only`, `::test_ac_14_10_switch_is_read_at_most_every_30_seconds`, `::test_ac_14_9_postgres_switch` (unreachable database) | Pass |
| AC-14.11 | `test_us14_rupees_trend.py::test_ac_14_11_each_watchlist_stays_private` | Pass |
| AC-14.12 | `test_us14_rupees_trend.py::test_compat_v080_watchlist_and_prices_unchanged`; `us14_rupees.test.tsx` "AC-14.12"; every earlier suite unchanged and passing; visual check below | Pass |
| AC-15.1 | `test_us15_backup_ai.py::test_ac_15_1_studio_ai_first_and_gemini_not_called`, `test_ac_15_1_check_once_a_minute_while_studio_answers`, `test_ac_15_1_check_uses_5_seconds_and_kit_defaults_stay`, `test_ac_15_1_studio_skipped_for_5_minutes_on_every_server`, `test_ac_15_1_studio_failing_mid_call_hands_over_to_gemini`, `test_ac_15_1_studio_answers_through_the_real_kit_unchanged`; `us15_backup_ai.test.tsx` "AC-15.1, AC-15.6" | Pass |
| AC-15.2 | `test_ac_15_2_bad_studio_answer_is_not_sent_to_gemini`, `test_ac_15_2_gemini_answers_get_the_same_checks`, `test_ac_15_2_gemini_writes_detailed_summaries` | Pass |
| AC-15.3 | `test_ac_15_3_each_card_records_its_ai`; `us15_backup_ai.test.tsx` "AC-15.3" (admin sees the Gemini line, a reader doesn't) | Pass |
| AC-15.4 | `test_ac_15_4_both_away_gives_headline_cards_without_calls`, `test_ac_15_4_switched_off_or_no_key_means_offline`, `test_ac_15_4_status_says_online_while_gemini_can_answer`, `test_ac_15_4_status_without_gemini_is_as_before`; `us15_backup_ai.test.tsx` "AC-15.4"; earlier AC-3.4, AC-3.5 and AC-13.9 tests unchanged | Pass |
| AC-15.5 | `test_ac_15_5_thinking_and_temperature_per_model`, `test_ac_15_5_google_adapter_builds_a_low_cost_request`, `test_ac_15_5_google_errors_are_sorted` (7 cases), `test_ac_15_5_output_limits`, `test_ac_15_5_schemas_are_flat`, `test_ac_15_5_at_most_three_requests_at_once`, `test_ac_15_5_token_use_logged_and_counted_never_the_key` | Pass |
| AC-15.6 | `test_ac_15_6_batch_is_one_call_mapped_back_by_id`, `test_ac_15_6_batch_while_studio_answers_changes_nothing`, `test_ac_15_6_cut_off_answer_keeps_complete_stories`, `test_ac_15_6_unknown_and_repeated_ids_are_ignored`, `test_ac_15_6_unusable_batch_answer_gives_headline_cards`, `test_ac_15_6_refresh_with_curate_batches_on_gemini`; `us15_backup_ai.test.tsx` "AC-15.6" | Pass |
| AC-15.7 | `test_ac_15_7_detailed_summary_cached_for_the_next_reader`, `test_ac_15_7_studio_summary_saves_a_gemini_call_later`, `test_ac_15_7_cache_expires`, `test_ac_15_7_curation_shared_only_for_the_same_topics`, `test_ac_15_2_gemini_writes_detailed_summaries` (8,000 characters) | Pass |
| AC-15.8 | `test_ac_15_8_spend_limit_pauses_15_minutes_without_retry` (429 and 402), `test_ac_15_8_server_error_one_retry_after_2_seconds`, `test_ac_15_8_other_errors_no_retry_and_shown_to_admin`, `test_ac_15_8_daily_limit`, `test_ac_15_8_unreadable_settings_mean_no_gemini`, `test_ac_15_8_postgres_state_shared_by_servers` (real Postgres, two servers, atomic count) | Pass |
| AC-15.9 | `test_ac_15_9_admin_only`, `test_ac_15_9_switch_off_stops_gemini`; `us15_backup_ai.test.tsx` "AC-15.9" (2) | Pass |
| AC-15.10 | `test_ac_15_10_key_shown_only_as_its_last_four`, `test_ac_15_10_model_name_default_and_editable`; `us15_backup_ai.test.tsx` "AC-15.10" (2) | Pass |
| AC-15.11 | `test_ac_15_11_screen_shows_todays_use_and_studio`, `test_ac_15_11_settings_unreachable_on_save`; `us15_backup_ai.test.tsx` "AC-15.11" | Pass |
| AC-15.12 | `test_ac_15_12_without_a_key_everything_is_as_before`, `test_ac_15_12_batch_route_with_plain_studio_curator`, `test_ac_15_12_response_shapes_unchanged`, `test_ac_15_12_cards_from_v0_9_0_and_back`; `us15_backup_ai.test.tsx` "AC-15.12"; every earlier suite passing (one AC-11.7 test now lists `ai_by` among the optional fields added later) | Pass |
| AC-16.1 | `test_us16_ai_test_buttons.py::test_ac_16_1_studio_ai_test_ok_with_time`, `test_ac_16_1_gemini_test_ok_with_time`; `us16_ai_test_buttons.test.tsx` "AC-16.1, AC-16.2", "AC-16.1, AC-16.3" | Pass |
| AC-16.2 | `test_ac_16_2_studio_ai_test_no_answer`, `test_ac_16_2_studio_ai_test_key_refused_and_not_set_up`, `test_ac_16_2_studio_ai_test_is_tiny_through_the_real_kit`, `test_ac_16_2_gemini_test_bad_key`, `test_ac_16_2_gemini_test_key_missing`, `test_ac_16_2_gemini_test_no_answer`, `test_ac_16_2_failures_in_plain_words`; `us16_ai_test_buttons.test.tsx` "AC-16.2, AC-16.4" | Pass |
| AC-16.3 | `test_ac_16_3_gemini_test_works_switched_off_with_the_saved_model`, `test_ac_16_3_gemini_test_not_counted_and_tokens_shown`, `test_ac_16_3_gemini_test_429_doesnt_pause`, `test_ac_16_3_existing_responses_unchanged`; `us16_ai_test_buttons.test.tsx` "AC-16.1, AC-16.3", "AC-16.3" | Pass |
| AC-16.4 | `test_ac_16_4_gemini_test_unknown_model`; `us16_ai_test_buttons.test.tsx` "AC-16.2, AC-16.4" | Pass |
| AC-16.5 | `test_ac_16_5_one_test_every_10_seconds_per_button`, `test_ac_16_5_limit_shared_by_servers`, `test_ac_16_5_limit_kept_in_memory_when_database_is_down`; `us16_ai_test_buttons.test.tsx` "AC-16.5" | Pass |
| AC-16.6 | `test_ac_16_6_admin_only`, `test_ac_16_6_unknown_button`, `test_ac_16_6_key_never_in_result_or_logs`; `us16_ai_test_buttons.test.tsx` "AC-16.6" | Pass |
| AC-17.1 | `us17_middleware.test.ts` "AC-17.1" (signed-in request: no hub call; `/assets/` skip the check; without a session the switch is asked and the person is sent to sign in) | Pass |
| AC-17.2 | `us17_middleware.test.ts` "AC-17.2" (hub down: still accepted; forged token refused; unknown key looked up; built-in key is public only); `test_us17_signin.py::test_ac_17_2_valid_session_checked_without_the_hub`, `test_ac_17_2_expired_forged_and_other_app_tokens_are_refused`, `test_ac_17_2_unknown_key_is_looked_up_on_the_hub_and_a_failure_is_a_calm_no`, `test_ac_17_2_api_uses_the_signed_in_person`, `test_ac_17_2_built_in_key_matches_the_middleware_copy`, `test_ac_17_2_hub_key_list_has_a_short_timeout` | Pass |
| AC-17.3 | `us17_smooth.test.tsx` "AC-17.3" (once, remembers the screen, no loops; never for someone not signed in; an API "sign in" answer starts it) | Pass |
| AC-17.4 | `us17_smooth.test.tsx` "AC-17.4" (four detailed summaries, one sync; a save during a sync isn't undone and is sent after) | Pass |
| AC-17.5 | `us17_smooth.test.tsx` "AC-17.5" (first story shows while the second is summarised; no doubles after the merge); `us8_fresh_feed.test.tsx` "AC-8.7" still passing | Pass |
| AC-17.6 | `us17_smooth.test.tsx` "AC-17.6" (`keepSame` keeps unchanged objects; `CardView` memoised on its own story) | Pass |
| AC-17.7 | `us17_smooth.test.tsx` "AC-17.7" (back to the Feed at the same place, other screens at the top; entrance only on first draw) | Pass |
| AC-17.8 | `us17_smooth.test.tsx` "AC-17.8" (style sheet: solid cards and notes, no fixed page background, fixed aurora layer, touch-screen bars) | Pass |
| AC-17.9 | `us17_smooth.test.tsx` "AC-17.9" (one status call on opening; banner shows when offline) | Pass |
| AC-18.1 | `test_us18_portfolio.py::test_ac_18_1_non_admin_refused` (6 routes), `test_ac_18_1_row_is_the_admins_own`; `us18_portfolio.test.tsx` "AC-18.1" (3 tests: links only for the admin, in both menu bars and Settings; no portfolio call for others); `b16_portfolio_menu.test.tsx` "AC-18.20, AC-18.1" (2 tests) | Pass |
| AC-18.2 | `test_us18_portfolio.py::test_ac_18_2_upload_ok_read_in_memory`, `test_ac_18_2_larger_than_4_mb_refused`, `test_ac_18_2_live_reader_refuses_big_files_itself`; `us18_portfolio.test.tsx` "AC-18.2, AC-18.15" | Pass |
| AC-18.3 | `test_us18_portfolio.py::test_ac_18_3_personal_fields_dropped_depository`, `test_ac_18_3_personal_fields_dropped_rta_and_stored`, `test_ac_18_3_decimal_inputs_become_numbers` | Pass |
| AC-18.4 | `test_us18_portfolio.py::test_ac_18_4_unreadable_reasons_real_reader` (casparser on made-up PDFs: not a PDF, wrong password, scanned, not a statement), `test_ac_18_4_wrong_password_changes_nothing`, `test_ac_18_4_unreadable_from_reader`; `us18_portfolio.test.tsx` "AC-18.4" | Pass |
| AC-18.5 | `test_us18_portfolio.py::test_ac_18_5_newer_statement_replaces_with_change_list`, `test_ac_18_5_older_statement_refused`; `us18_portfolio.test.tsx` "AC-18.5" | Pass |
| AC-18.6 | `test_us18_portfolio.py::test_ac_18_6_epf_entry_add_edit_delete`, `test_ac_18_6_bad_entries_refused`; `us18_portfolio.test.tsx` "AC-18.6" | Pass |
| AC-18.7 | `test_us18_portfolio.py::test_ac_18_7_delete_all_needs_confirm`; `us18_portfolio.test.tsx` "AC-18.7" | Pass |
| AC-18.8 | `test_us18_portfolio.py::test_ac_18_8_totals_invested_and_gain`; `us18_portfolio.test.tsx` "AC-18.8, AC-18.9" | Pass |
| AC-18.9 | `test_us18_portfolio.py::test_ac_18_9_mix_by_asset_and_source`; `us18_portfolio.test.tsx` "AC-18.8, AC-18.9" | Pass |
| AC-18.10 | `test_us18_portfolio.py::test_ac_18_10_amfi_eight_column_file_parsed`, `test_ac_18_10_unreadable_amfi_file_is_said_on_the_page` (CR-0018), `test_ac_18_10_values_and_dates`, `test_ac_18_10_prices_unreachable_use_statement`, `test_ac_18_10_amfi_file_parsed`; `us18_portfolio.test.tsx` "AC-18.10" | Pass |
| AC-18.11 | `test_us18_portfolio.py::test_ac_18_11_facts_maths`, `test_ac_18_11_facts_unit_top_10_and_no_expenses`; `us18_portfolio.test.tsx` "AC-18.11" | Pass |
| AC-18.12 | `test_us18_portfolio.py::test_ac_18_12_goals_saved_and_checked`; `us18_portfolio.test.tsx` "AC-18.12" | Pass |
| AC-18.13 | `test_us18_portfolio.py::test_ac_18_13_gemini_request_holds_no_personal_fields` | Pass |
| AC-18.14 | `test_us18_portfolio.py::test_ac_18_14_three_parts_and_number_rule`, `test_ac_18_14_nothing_usable_is_an_error`; `us18_portfolio.test.tsx` "AC-18.14" | Pass |
| AC-18.15 | `test_us18_portfolio.py::test_ac_18_15_kept_with_date_and_stale_after_upload`; `us18_portfolio.test.tsx` "AC-18.2, AC-18.15", "AC-18.15" | Pass |
| AC-18.16 | `test_us18_portfolio.py::test_ac_18_16_daily_limit_tokens_and_pause`, `test_ac_18_16_portfolio_model_box`; `us18_portfolio.test.tsx` "AC-18.16" | Pass |
| AC-18.17 | `test_us18_portfolio.py::test_ac_18_17_no_checkup_but_facts_shown` (no key, switched off, paused, daily limit), `test_ac_18_17_no_data_no_checkup`; `us18_portfolio.test.tsx` "AC-18.17" | Pass |
| AC-18.18 | `test_us18_portfolio.py::test_ac_18_18_not_in_device_copy_or_logs`, `test_ac_18_18_postgres_round_trip`; `us18_portfolio.test.tsx` "AC-18.18" | Pass |
| AC-18.19 | `test_us18_portfolio.py::test_ac_18_19_ai_settings_saved_before_still_load`, `test_ac_18_19_feed_backup_still_follows_its_own_switch`; every earlier test still passing | Pass |
| AC-18.20 | `b16_portfolio_menu.test.tsx` "AC-18.20" (4 tests: Portfolio after Topics in the top and bottom bars with an icon; marked current on its page; non-admin and signed-out see the usual four) | Pass |
| AC-9.8 with CR-0006 | `test_us10_watchlist_strip.py::test_ac_9_8_india_gold_rate_and_bonds_are_founder_only` (MCX gold rate and Sovereign Gold Bonds come from Zerodha) | Pass |
| Compatibility (CR-0006) | Account copies and device copies saved by v0.4.0 (`AC-10.12` tests above); a copy saved by v0.5.0 validates against v0.4.0's watchlist model, so a rollback stays safe | Pass |
| Compatibility (CR-0005) | `test_us9_watchlist.py::test_compat_v030_copy_loads_with_empty_watchlist` (account copy from v0.3.0; a v0.3.0 device can't wipe the list); `us9_prices.test.tsx` "CR-0005: a device copy saved by v0.3.0" | Pass |

Supporting tests (not tied to one criterion): RSS parsing, the RSS adapter over HTTP, which sources each refresh asks, known links skipped, the Studio AI happy path and not-configured path, untrusted AI answers, sync without sign-in or set-up, the table check running once per instance, the memory store's sync contract, a database driver that fails to load (answers "will sync later"), health, AI status, error shape, the user id from the Studio session, and the feed check. External services are always mocked (news, Studio AI, the hub); the account database is a throwaway local Postgres.

## Design checklist
- [x] Colours as CSS custom properties with a designed dark theme (`prefers-color-scheme`)
- [x] 360px to 1440px with no sideways scroll (checked at 375px and 1280px); tap targets 44px or more
- [x] Semantic HTML, labelled controls, visible focus, skip link, AA contrast
- [x] `prefers-reduced-motion` respected; one entrance moment (cards rise, the end check draws)
- [x] Plain-English copy; empty, loading and error states designed (see DESIGN.md)
- [x] Favicon, title, meta description, Open Graph, theme-color, web manifest
- [x] Inline SVG icons, no emoji; footer "Part of Idea Studio by AkkiVerse"
- [x] No test counts or build details shown to users

## Visual check
Built UI served locally with the API, sample cards (marked "Sample:") seeded on the device, screenshots in headless Chromium of Feed, Post and Topics at 375px and 1280px in light and dark, plus the empty Feed. No sideways scroll at either width. Fixes made: none needed after review; bottom navigation on phones and top tabs on desktop behave as designed, the chart and figure chips render in both themes, and the end-of-feed moment sits below the last card.

## Visual check (CR-0009)
No layout or style change: the new wording uses the existing calm note (moon or clock icon) on the Watchlist and the one-line strip note, checked by the Vitest screen test "AC-10.14" (the Watchlist with only gold spot). No new screenshots were needed.

## Feed check
Checked from the Vercel preview (Singapore) with `/api/feeds/check` on 2026-11-25: **74 of 76** feeds answered with stories (all 12 Google News section feeds among them). Business Standard (latest) and Yahoo Finance answered with HTTP errors and are listed in `feeds.DROPPED`, so they are not asked; every section still has working feeds.

## Visual check (CR-0002)
No screen changed; the only interface edit is the "Not synced yet" tooltip text. The 17 interface tests and the production build pass unchanged.

## Visual check (CR-0004)
Built UI served locally with the API mocked in the browser, sample cards seeded on the device (one replaced report, one with no publish time), screenshots in headless Chromium of the Feed and a post at 375px and 1280px in light and dark. No sideways scroll at either width (page width equals viewport). The publish time and time ago sit on their own line under the source and topic; the "Updated" tag uses the soft teal chip; "Time not given by source" reads clearly. No fixes needed.

## Visual check (CR-0005)
The built interface was served locally with the API answered by fixed sample prices (TCS, GOLDBEES, EPAM, gold spot) and screenshotted with Chromium at 375 px and 1280 px, light and dark, on the Feed (Prices folded open at the top) and the Prices tab with one item opened to its news. No sideways scroll at either width. Prices align on the right in tabular figures; up is green and down red in both themes; the Live, Delayed and Market closed labels are distinct (teal, amber, grey); move and remove buttons are 44 px. Disabled "move up" on the first item and "move down" on the last are dimmed.

Markets-closed note (AC-9.15, founder note 26 Nov): served the same way with TCS and gold both closed on a Saturday and the gateway quiet; at 375 px and 1280 px, light and dark, the list shows a quiet grey note with a moon icon, "Markets closed, prices from the last close", above the last prices, and no amber "Prices paused". No sideways scroll. No fixes needed.

## Visual check (CR-0006)
The built interface was served locally with the API answered in the browser by sample answers that Distill's own market code produced from a fake market (sample prices; Thursday 26 Nov evening, US closed for Thanksgiving, NSE and MCX closed), and screenshotted with Chromium at 375 px and 1280 px, light and dark: the Feed with the pinned strip, the Watchlist, Edit mode, the Add sheet searching "gold", and an item's detail; plus the paused (amber) and unreachable states on the Feed. No sideways scroll on any screen. Screenshots: [docs/quality/screenshots/](screenshots/) (`cr0006-*.png`).

Fixes made after looking: the Watchlist title row now keeps Edit and Add beside the title on a phone, with the pin count under it (as in the design); on a wide screen the table columns got fixed widths so prices, changes and times stay on one line, and Edit mode hides the change and time columns so names keep their room; the "Add an item" label lost a double space; the closed-markets line no longer names gold spot when its hours only follow NSE and the US market; the MetalCharts credit on an item's detail shows only for gold spot; the sheet's backdrop is a fixed dark tint in both themes.

Round-1 designs followed, with these small departures: the Watchlist keeps the app header and navigation on a phone (the mockup shows the page alone) and hides the strip there, since the page lists the same prices; the pin star keeps one label ("Pin <name>") with `aria-pressed` for its state instead of switching between "Pin" and "Unpin"; the Add sheet's MCX result is named "Gold rate, India" like everywhere else (the mockup says "Gold Mini, MCX"); the holiday message adds the holiday's name in brackets when the gateway gives one; the table's time column shows the price time with its label underneath.

## Visual check (CR-0007)
Not repeated with screenshots: the only visible change is one line of text under the "Gold rate, India" heading in the Add sheet, in the same small grey style as the existing "None in the price service yet." note (checked at 375 px and 1280 px, light and dark, in CR-0006). Confirm on the preview by searching "gold".

## Design checklist (CR-0006)
- [x] New colours as tokens with designed dark values (`--gold`, `--gold-soft`); amber kept for real problems only
- [x] 375 px and 1280 px with no sideways scroll; the strip scrolls sideways inside itself on a phone; tap targets 44 px (strip tiles, stars, arrows, chips, Add buttons)
- [x] Labelled controls: the strip is a `nav` named "Pinned prices", the setting a named button group with `aria-pressed`, the Add sheet a modal dialog that closes with Escape or Done
- [x] Plain-English states: closed with the next opening, before the first price, holiday, paused, unreachable, not set up, item gone
- [x] Inline SVG icons (star, grip, calendar, clock, moon, pause, warning); no emoji
- [x] Motion: only the sheet's short slide-in, off with `prefers-reduced-motion`

## Visual check (CR-0008)
The built interface was served locally (`vite preview`) with the API answered in the browser (sync off, AI online) and six sample cards seeded on the device, one per case: bars, change, trend and steps diagrams, a card saved by v0.5.1 (no AI theme, key-figure chart) and a headline-only card. Screenshotted with Chromium at 375 px and 1280 px, in light and dark: the Feed (top and scrolled), a post with the steps diagram, Topics, and the Watchlist after choosing Light on a device set to dark (the choice wins and survives a reload). No sideways scroll on any screen. Screenshots: [docs/quality/screenshots/](screenshots/) (`cr0008-*.png`).

Fixes made after looking: the diagram's outer frame shared a class name with the change and steps layouts, which pushed the caption beside the numbers (renamed to `kind-*`); the post's horizontal steps had a large gap between the numbers and the text (rows now pack to the top); the frosted header now runs the full width of the window on a computer.

## Design checklist (CR-0008)
- [x] Both themes designed with the same token names (not inverted); an explicit choice overrides the device setting; the browser bar colour follows
- [x] Text pairs meet AA in both themes (ink and muted on paper, surface and the cover tints; white on the accent gradient only on large text and icons)
- [x] 375 px and 1280 px with no sideways scroll; the theme switch is 44 px per option on touch screens and shows its labels from 1000 px
- [x] Labelled controls: the switch is a `radiogroup` named "Theme" with `aria-checked`; every diagram has a text version
- [x] Inline SVG icons (sun, moon, monitor and one per section); no emoji; the references' photos, "Bullish" tag and strip trend lines left out on purpose (see CR-0008)
- [x] Motion: cards rise once, bars grow and trend lines draw once, buttons ease; all off with `prefers-reduced-motion`

## Visual check (CR-0012)
The production build served locally with the API answered by sample data (prices, the USD to INR rate, 1D/1W/1M history, the admin switch), screenshots in headless Chromium of the Watchlist, a US share's detail, an Indian share's detail (1D on phones, 1W on desktop) and Settings, at 375 px and 1280 px, light and dark. No sideways scroll at either width. Fixes made: the detail graph first drew at half width because its class clashed with the story-chart style (renamed to `tchart`); the Watchlist's % under the price showed twice on desktop and the Change column ran into the time (columns resized, change text slightly smaller); the small graph is narrower on phones so names keep more room; the rate line on the detail was reworded ("Rate used: ₹/$ 92.46 at …").

## Design checklist (CR-0012)
- [x] Colours from the existing tokens (`--up`, `--down`, `--muted`, `--teal`) in light and dark; no new palette
- [x] Arrows and graphs are inline SVG; graphs have a text alternative (`aria-label` with first, last, low and high) and the small graph says up or down
- [x] Tap targets: the 1D/1W/1M buttons and the rate button are at least 44 px or sit inside a 60 px row; the admin switch reuses the Settings switch row
- [x] Empty and error states for the graph ("No graph yet today", "Not enough prices yet", "Price graphs start once the price service keeps a history", "can't be loaded right now")
- [x] No motion added

## Visual check (CR-0013)

Built UI served locally (`vite preview`) with the API answered by Playwright, at 375 px and 1280 px, light and dark: the AI settings screen with Studio AI not answering, Gemini paused after a 429 (with its reason), the key set, and today's use. Fix made after looking: the model and limit boxes used the browser's plain inputs; they now match the app's other text boxes (44 px tall, rounded, focus ring). No sideways scroll at either width.

## Design checklist (CR-0013)
- [x] Existing tokens and components only (panels, switch row, notes, the failing colour); light and dark checked
- [x] Labelled fields, a real switch (`role="switch"`), errors in `role="alert"`, status lines in `role="status"`
- [x] Tap targets at least 44 px (switch row 48 px, inputs 44 px, Save button)
- [x] Plain-English copy for every state: ready, off, paused (with Google's reason), daily limit used, settings unreadable, no key
- [x] No motion added; readers see no change on cards

## Visual check (CR-0014)
Built UI served with `vite preview` and sample answers, AI settings screen after pressing both buttons (Studio AI OK, Gemini "model name not found"), at 375 px and 1280 px in light and dark: buttons sit under each box's facts, 44 px tall, countdown readable; the OK line is teal with a check icon, the failure red with an alert icon and wraps cleanly (long address included); the hint "Tests the saved model…" sits beside the button on wide screens and wraps under it on phones; no sideways scrolling (page width equals the viewport in all four).

## Design checklist (CR-0014)
- Colours only from the existing tokens (`--teal`, `--danger`), designed in both themes; inline SVG icons, no emoji.
- Buttons are real `<button>`s with names that start with their visible text ("Test connection: Studio AI"); results are `role="status"` so screen readers hear them; disabled state while testing and counting down.

## Visual check (CR-0015)

Built UI served locally (`vite preview`) with the API answered by Playwright (sample data), at 375 px (touch) and 1280 px, light and dark: the Feed with detailed and headline-only cards. The cards look as before, now solid; the aurora shows at the top; on the phone the header and bottom bar are near-solid. No sideways scroll, no page errors.

## Design checklist (CR-0015)
- Same tokens and look; only the per-card and per-note blur, the fixed page background and (on touch screens) the frosted bars were removed, because they cost the most while scrolling.
- Hover lift and glow only with a mouse (`hover: hover`); keyboard focus keeps the glow.
- One entrance moment kept (cards slide in on first draw); `prefers-reduced-motion` still turns it off.

## Visual check (CR-0016)

Built UI served locally (`vite preview`) with the API answered by Playwright (sample data, no real person), at 375 px and 1280 px, light and dark: the whole My Portfolio page (summary, mix bars, facts, check-up, holdings with dates and "old" marks, upload, entries, goals, delete). No sideways scroll. The check-up label and button were put on separate lines after the first look.

## Design checklist (CR-0016)
- Same tokens, panels and buttons as the AI settings screen; the total in the display font with tabular figures; mix bars with a text legend and an accessible name.
- Labelled fields, 44 px targets, visible focus; old values marked in amber with words ("old"), not colour alone.
- No new motion; no emoji; inline SVG icons only.

## Visual check (CR-0017)

Built UI served locally (`vite preview`) with the API answered by Playwright (admin sample, no real person), on My Portfolio at 360, 375 and 1280 px, light and dark: the phone bottom bar shows five buttons (Feed, Watchlist, Saved, Topics, Portfolio) with readable labels, no sideways scroll, and the current-page marker on Portfolio; the wide top bar shows Portfolio highlighted after Topics.

## Design checklist (CR-0017)
- Same bar, tokens and current-page marker as the other buttons; a new inline SVG pie-chart icon in the same 1.8 stroke style; no emoji.
- Tap targets stay at least 44 px high and 72 px wide at 360 px; no new motion.

## Releases
- v0.12.2 (2026-12-08): CR-0018 Fund NAVs not read since AMFI added columns (B17), 539 of 539 tests passing, released through [PR #38](https://github.com/akkiverse/distill/pull/38).
- v0.12.1 (2026-12-07): CR-0017 My Portfolio in the menu bar on phones too (B16), 537 of 537 tests passing, released through [PR #36](https://github.com/akkiverse/distill/pull/36).
- v0.12.0 (2026-12-07): CR-0016 My Portfolio page with an AI check-up, founder only (E15), 533 of 533 tests passing, released through [PR #34](https://github.com/akkiverse/distill/pull/34).
- v0.11.1 (2026-12-06): CR-0015 A smoother, faster app, and no sign-in asked for no reason (B14), 469 of 469 tests passing, released through [PR #32](https://github.com/akkiverse/distill/pull/32).
- v0.11.0 (2026-12-06): CR-0014 Test connection buttons on the AI settings screen (I13), 445 of 445 tests passing, released through [PR #30](https://github.com/akkiverse/distill/pull/30).
- v0.10.0 (2026-12-06): CR-0013 Gemini backup AI when Studio AI is offline, with an AI settings screen for the admin (I12), 419 of 419 tests passing, released through [PR #28](https://github.com/akkiverse/distill/pull/28).
- v0.9.0 (2026-11-27): CR-0012 prices in rupees first, dollars in brackets, with a trend graph (E11), 355 of 355 tests passing, released through [PR #26](https://github.com/akkiverse/distill/pull/26).
- v0.8.0 (2026-11-27): CR-0011 detailed story summaries in bullet points (E10), 308 of 308 tests passing, released through [PR #24](https://github.com/akkiverse/distill/pull/24).
- v0.7.0 (2026-11-27): CR-0010 news sources master list in admin and on/off per person in Settings (E9), 257 of 257 tests passing, released through [PR #22](https://github.com/akkiverse/distill/pull/22).
- v0.6.1 (2026-11-27): CR-0009 gold spot no longer brings up "Prices paused" overnight (B8), 228 of 228 tests passing, released through [PR #20](https://github.com/akkiverse/distill/pull/20).
- v0.6.0 (2026-11-27): CR-0008 a smoother look, a theme switch and AI-drawn story diagrams (E7), 225 of 225 tests passing, released through [PR #19](https://github.com/akkiverse/distill/pull/19).
- v0.5.1 (2026-11-27): CR-0007 gold search always shows gold spot and the India gold rate (B6), 202 of 202 tests passing, released through [PR #17](https://github.com/akkiverse/distill/pull/17).
- v0.5.0 (2026-11-26): CR-0006 Watchlist page and pinned prices strip (E5), 194 of 194 tests passing, released through [PR #16](https://github.com/akkiverse/distill/pull/16).
- v0.4.0 (2026-11-26): CR-0005 price watchlist (E4), 132 of 132 tests passing, released through [PR #14](https://github.com/akkiverse/distill/pull/14).
- v0.3.0 (2026-11-26): CR-0004 publish times and a feed that stays fresh (E3), 81 of 81 tests passing, released through [PR #12](https://github.com/akkiverse/distill/pull/12).
- v0.2.1 (2026-11-26): CR-0003 "AI is offline" note fix, 63 of 63 tests passing, released through [PR #10](https://github.com/akkiverse/distill/pull/10).
- v0.2.0 (2026-11-26): CR-0002 topics and saved cards kept in each person's account (Neon), 58 of 58 tests passing, released through [PR #9](https://github.com/akkiverse/distill/pull/9).
- v0.1.0 (2026-11-25): CR-0001 first version (MVP), 51 of 51 tests passing, released through [PR #7](https://github.com/akkiverse/distill/pull/7).

## Visual check (CR-0010)

Built UI served locally (`vite preview`) with the API answered by Playwright, at 375 px and 1280 px, light and dark: Settings → Sources (some sources off, two section warnings) and News sources (OK, failing, paused, needs-a-key rows). Fixes made after looking: the off switch was hard to see in dark mode (track now a muted grey); wide screens could scroll sideways into empty space because the header's background band reaches past the edge (pre-existing since CR-0008), fixed with `html { overflow-x: clip }`, checked with a sideways scroll attempt (stays at 0). No sideways scroll at either width.

## Visual check (CR-0011)

Built UI served locally (`vite preview`) with the API answered by Playwright, at 375 px and 1280 px, light and dark: the Feed with a detailed card (first slide of 4 points, then the second slide after Next), a card still being prepared and a card whose source can't be read, and the full view with all 8 points. Fix made after looking: a disabled arrow kept the hover tint after a click (now plain). No sideways scroll at either width.
