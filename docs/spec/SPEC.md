# Distill: Specification

**Status:** Approved 2026-11-25 · **Source:** https://claude.ai/artifact/ARpie2DHmeZ6iPqF3HAGrf
This file is the source of truth for what the product does. Every change to it is made through a change request (see [../changes/](../changes/)).

## Overview
Distill turns a person's chosen news sections and keywords into a short, finished feed of AI summary cards, made by Studio AI (the founder's own Ollama server), that expire after 24 hours unless saved. MVP goal: the founder uses it daily for 30 days and finishes each visit at "You're up to date" in under 5 minutes.

Sign-in uses Studio Accounts (the hub's sign-in kit); AI uses the Studio AI kit (`studio_ai.py`), called only from the server. Neither is a user story here; both are required.

## Users
- **The founder:** follows finance (gold rate), cricket and tech; checks on the phone between tasks and on a laptop at a desk.
- **Invited friend:** follows one or two topics, not technical, uses only the phone.

## User stories and acceptance criteria

### US-1: Choose topics
As a reader I want to pick several sections and add keywords so that my feed matches exactly what I care about.
- **AC-1.1** Given the Topics screen, when it loads, then at least 10 sections are offered (World, India, Business, Finance, Technology, Science, Health, Sports, Entertainment, Politics, Environment, Education) and more than one can be selected at once. *(added CR-0001)*
- **AC-1.2** Given Finance and Sports selected and the keyword "gold rate" typed, when I press Save, then the topics are saved to my account and shown as chips on the Feed screen after a reload. *(added CR-0001)*
- **AC-1.3** Given no section selected, when I press Save, then nothing is saved and the message "Pick at least one section" is shown. *(added CR-0001)*

### US-2: Fetch matching news
As a reader I want news gathered from several free sources so that I don't miss stories.
- **AC-2.1** Given topics Finance + "gold rate" and a mock news source returning 10 articles of which 4 mention "gold rate" (any case) in the title or snippet, when the feed refreshes, then only those 4 are sent on for AI curation. *(added CR-0001)*
- **AC-2.2** Given two sources returning the same story (same URL, or titles with word overlap of 0.8 or more), when the feed refreshes, then it appears once. *(added CR-0001)*
- **AC-2.3** Given one source fails or times out after 8 seconds, when the feed refreshes, then articles from the other sources are still returned and the response lists the failed source by name. *(added CR-0001)*
- **AC-2.4** Given any refresh, then at most 15 articles are sent to AI per refresh. *(added CR-0001)*

### US-3: AI curation
As a reader I want my own AI to keep only useful stories and summarise them so that I read less and learn more.
- **AC-3.1** Given a mock AI that scores an article's relevance below 0.5, when the feed refreshes, then that article produces no card. *(added CR-0001)*
- **AC-3.2** Given a kept article, then its card has a summary of at most 400 characters and 2 to 4 key points. *(added CR-0001)*
- **AC-3.3** Given the AI returns key figures, then a figure is kept only if its number appears in the article's title or snippet; others are dropped. *(added CR-0001)*
- **AC-3.4** Given Studio AI is unavailable, when the feed refreshes, then headline-only cards are returned with `ai_status` "offline" and the Feed shows "AI is offline right now". *(added CR-0001)*
- **AC-3.5** Given every card on screen was made while the AI was offline, when the live AI status check (or the latest refresh) says the AI is online, then the Feed does not show "AI is offline right now"; the note appears only when the latest of those two says offline. *(added CR-0003)*
- **AC-3.6** Given headline-only cards in the feed and the AI back online, when the feed refreshes, then those stories are sent for curation again and their AI summaries replace the headline-only cards (same story id, saved choice and first fetch time kept, so the 24-hour expiry is unchanged); an AI summary also wins over a headline-only copy when devices sync. *(added CR-0003)*

### US-4: Card feed that ends
As a reader I want an Instagram-style feed that stops so that I don't keep scrolling.
- **AC-4.1** Given cards exist, then they are shown newest first, each with source name, time ago, the label "AI summary", the summary and its key points. *(added CR-0001)*
- **AC-4.2** Given a card with 2 or more key figures in the same unit, then it shows a small chart; otherwise it shows key-figure chips or key points only. A card with an AI diagram (AC-11.5) shows that instead. *(added CR-0001, changed CR-0008)*
- **AC-4.3** Given the last card, then the line "You're up to date" appears below it and no more cards load. *(added CR-0001)*
- **AC-4.4** Given no topics saved, then the Feed shows "Choose your topics to start" with a button to Topics. *(added CR-0001)*
- **AC-4.5** Given the last refresh was 15 minutes ago or more, when the Feed opens, then a refresh starts automatically; given it was less than 15 minutes ago, then it does not. The Refresh button is always available. *(added CR-0001, changed CR-0004: was 3 hours)*

### US-5: Read a post in detail
As a reader I want to open a card so that I can see everything and reach the original article.
- **AC-5.1** Given a card, when I tap it, then the detail view shows the summary, all key points, any chart, and a "Read the full article at &lt;source&gt;" link that opens the original in a new tab with `rel="noopener noreferrer"`. *(added CR-0001)*
- **AC-5.2** Given a post id that no longer exists, when the detail view opens, then it shows "This post has expired" and a Back to feed button. *(added CR-0001)*

### US-6: Save, expire and replace
As a reader I want unsaved posts to disappear when they're old or replaced so that my feed stays current.
- **AC-6.1** Given an unsaved card fetched more than 24 hours ago, when the app loads, then it is removed. *(added CR-0001)*
- **AC-6.2** Given a saved card fetched more than 24 hours ago, when the app loads, then it stays and appears in the Saved tab. *(added CR-0001)*
- **AC-6.3** Given an unsaved card and a newer card for the same topic whose story key matches (AI `story_key` equal, or title word overlap 0.6 or more), when the feed refreshes, then the newer card replaces the older one. *(added CR-0001)*
- **AC-6.4** Given a saved card, when I unsave it, then it follows the normal 24-hour expiry from its fetch time. *(added CR-0001)*
- **AC-6.5** Given I save a card on one device, when I open Saved on another device signed in to the same account, then the card is there. *(added CR-0001)*
- **AC-6.6** Given the account database can't be reached, when I save or unsave a card, then the change is kept on the device, the app shows "Saved on this device, will sync later", and it syncs on the next request that reaches the database. *(added CR-0001, changed CR-0002: "data server" is now the account database)*

### US-7: Keep my topics and saved cards in my account *(added CR-0002)*
As a signed-in reader I want my topics and saved cards kept in my account so that they follow me to any device.
- **AC-7.1** Given the account database is set up and I'm signed in, when I change my topics or save a card on one device, then it is stored in my account and another device signed in to the same account gets it on its next sync. *(added CR-0002)*
- **AC-7.2** Given the account database has no Distill table yet, when the first sync arrives, then the table is created automatically and the sync succeeds. *(added CR-0002)*
- **AC-7.3** Given no account database is set up (previews, tests, local runs), then Distill works with everything kept on the device, and tests use a memory store. *(added CR-0002)*
- **AC-7.4** Given the account database can't be reached, when I save, change topics or open the app, then the change stays on the device, the app shows "Saved on this device, will sync later", and nothing is lost. *(added CR-0002)*
- **AC-7.5** Given two devices sync for the same person at the same moment, then both changes are kept (the combine-and-save happens in one database transaction). *(added CR-0002)*
- **AC-7.6** Given topics and cards saved in the format Distill v0.1.0 used, when they are loaded from the account database, then they read unchanged. *(added CR-0002)*

### US-8: See when each story was published, and a feed that stays fresh *(added CR-0004)*
As a reader I want to see when each story was published and have the feed refresh itself while I have it open, so that I know how current each card is without pressing Refresh.
- **AC-8.1** Given a card whose source gave a publish time, then the card and its post detail show it as a full date and time in Indian time, e.g. "26 Nov 2026, 9:14 AM IST", next to the time ago. *(added CR-0004)*
- **AC-8.2** Given a card whose source gave no publish time, then it shows "Time not given by source" instead of a guessed time. *(added CR-0004)*
- **AC-8.3** Given cards in the feed, then they are ordered newest first by publish time (a card without one is placed by when it was fetched). *(added CR-0004)*
- **AC-8.4** Given the Feed is open and visible, then it refreshes by itself every 15 minutes, and when I come back to the tab or app after 15 minutes or more; given the app is in the background, then no refresh runs. The manual Refresh button stays. *(added CR-0004)*
- **AC-8.5** Given stories the AI has already judged (kept, dropped or since replaced), when the feed refreshes, then their links are sent as known and they are not sent to the AI again; headline-only cards are still re-sent once the AI is back (AC-3.6). *(added CR-0004)*
- **AC-8.6** Given an unsaved card and a newer report on the same story (AC-6.3), when the feed refreshes, then the newer card replaces it and shows "Updated &lt;time&gt;" (Indian time). *(added CR-0004)*
- **AC-8.7** Given I'm scrolled down the Feed, when new cards arrive, then nothing on screen moves; a "N new" pill appears and tapping it (or scrolling back to the top) shows them at the top. At the top, new cards appear straight away. *(added CR-0004)*
- **AC-8.8** Given a refresh has happened, then the top of the Feed shows "Last updated &lt;time&gt;" (Indian time). *(added CR-0004)*

### US-9: Price watchlist *(added CR-0005)*
As the founder I want a short list of prices (gold, Indian and US shares) at the top of my Feed, each with the exact time of the price, so that I can check them without opening another app and never mistake an old price for a live one.
- **AC-9.1** Given instruments in the shared market database, when I search by symbol or name (for example "tcs"), then up to 20 matching items are listed (exact symbol matches first) with name, symbol and exchange. *(added CR-0005)*
- **AC-9.2** Given my watchlist, when I add an item, then it is kept with my topics in my account (synced like topics: the newer change wins); given 20 items already, then a 21st is refused with "You can watch up to 20 items". *(added CR-0005; changed CR-0006: was 10)*
- **AC-9.3** Given I add an item, or open the watchlist, then its keys are upserted into `market.watch_symbols` with `last_wanted_at` set to now, so the Market Gateway starts or keeps fetching them. *(added CR-0005)*
- **AC-9.4** Given a price, then the item shows name and symbol, the price with its currency (e.g. "Rs 4,182.50", "$185.20"), the change since the previous close as an amount and a percentage, green when up and red when down, and the time of that price from `as_of` in Indian time, e.g. "26 Nov, 2:41 PM IST". *(added CR-0005)* *(changed CR-0012: rupees are written "₹4,182.50" with Indian digit grouping, a US-dollar price shows in rupees first with the dollars in brackets, and the change has an up or down arrow; see AC-14.1 and AC-14.7)*
- **AC-9.5** Given a price's `delay` and `market_state`, then it is labelled "Market closed, last close" when the market is closed, otherwise "Live" for a live price and "Delayed 15 min" (or the delay given) for a delayed one. *(added CR-0005)*
- **AC-9.6** Given `gateway_status.heartbeat_at` is more than 2 minutes old (or missing), and a watched market is open (AC-10.8, AC-10.9), then the list shows "Prices paused since &lt;time&gt;" and keeps showing the last prices with their times. *(added CR-0005; changed CR-0006: only while a watched market is open; changed CR-0009: gold spot never counts as open, AC-10.14)*
- **AC-9.7** Given an item with no price yet, then it shows "Waiting for the first price" while its market is open, or "First price when NSE opens, Fri 9:15 AM IST" (its market and next opening) while it is closed; given a price row with an error, then the last price stays with the error in plain words. *(added CR-0005; changed CR-0006)*
- **AC-9.8** Given an item whose source is Zerodha (`kite`), then the founder (Studio Accounts role admin) can always search, add and see it; while the admin switch "Share Zerodha prices with other users" is On (the default, AC-14.9), so can every signed-in person; while it is Off, and for anyone not signed in, such items are hidden from search, can't be added or watched, and their prices are never sent. *(added CR-0005; changed CR-0012, founder's decision 27 Nov 2026: was founder only)*
- **AC-9.9** Given prices are on screen (the pinned strip, the Watchlist page or an item's detail; changed CR-0006), then prices are read every 30 seconds while any item's market is open (NSE and BSE 9:15 AM to 3:30 PM IST on weekdays, US 9:30 AM to 4 PM New York time on weekdays, gold spot on weekdays) and every 15 minutes otherwise, in one request for all items; given the app is in the background or no prices are on screen (for example the strip is set to Off or Feed only and another screen is open), then no reads run. *(added CR-0005; changed CR-0006)*
- **AC-9.10** Given `MARKET_DATABASE_URL` is not set (or the market database can't be reached), then Prices shows "Price source not set up yet" (or "Prices can't be reached right now") and every other part of Distill works. *(added CR-0005)*
- **AC-9.11** Given my watchlist in Edit mode, when I remove an item or move it up or down within its group, then the list keeps the new order on this device and in my account. *(added CR-0005; changed CR-0006)*
- **AC-9.12** Given I tap an item (in the strip or the Watchlist), then its detail opens and shows the latest news cards in my feed that mention its symbol or name (or "No news cards mention it right now"). *(added CR-0005; changed CR-0006: on the item's detail)*
- **AC-9.13** Given the market adapter, then Distill only reads `market.instruments`, `market.prices`, `market.gateway_status`, `market.market_calendar` and `market.price_points`, writes only `market.watch_symbols`, and uses `MARKET_DATABASE_URL`, never `DATABASE_URL`, for market tables. *(added CR-0005; changed CR-0006 and CR-0012: the calendar and the price history are read too)*
- **AC-9.14** Given the Prices list, then it shows "For information only. Not investment advice. Prices may be delayed." and, when a gold spot price is shown, the MetalCharts credit link. *(added CR-0005)*
- **AC-9.15** Given the gateway is quiet (as in AC-9.6), every watched item has a last price whose `market_state` is closed, and none of their markets is open now (by the market calendar, AC-10.9, or else the market hours in AC-9.9), then the list shows "Markets closed, prices from the last close" instead of "Prices paused", and keeps the last prices with their times; if any watched market is open (or an item has no price yet), it still shows "Prices paused since &lt;time&gt;". The closed message also says when the first watched market opens (AC-10.8). *(added CR-0005, founder note 26 Nov 2026; changed CR-0006)*

### US-10: Watchlist page and pinned prices strip *(added CR-0006)*
As the founder I want the prices I care about most in a slim pinned strip on top of every screen, and a Watchlist page where I add, group, pin and order items (with the five kinds of gold told apart), so that the Feed stays calm and an old or closed-market price is never mistaken for a problem.
- **AC-10.1** Pinned strip: up to 6 pinned items in a slim strip under the header, each with a short name, price, change and a small type badge (ETF, SGB, MF, Spot, Rs/10 g, NSE, US); tapping one opens its detail. On a phone it scrolls sideways; on a wide screen the tiles wrap and a last tile says "N more slots · Edit". *(added CR-0006)*
- **AC-10.2** Watchlist page replaces the Prices tab (navigation: Feed, Watchlist, Saved, Topics; `#/prices` still opens it); items are grouped Gold, Indian shares, US shares, each with its count. *(added CR-0006)*
- **AC-10.3** Each item has a pin toggle (star, `aria-pressed`); at most 6 are pinned, a 7th is refused with "The strip holds up to 6 items. Unpin one first."; a newly added item is pinned while fewer than 6 are; pins and their order are kept with the watchlist in the account (newer change wins). *(added CR-0006)*
- **AC-10.4** Edit mode: move an item up or down within its group (buttons, or drag on a computer) and remove it; the strip order is set under "On top of every screen" with the same controls. *(added CR-0006)*
- **AC-10.5** Add sheet: search by name or symbol, filter chips All, Gold, Indian shares, US shares; searching "gold" (or choosing Gold) lists the five gold types under their own headings, each with a one-line explanation; items already in the watchlist say "Added". *(added CR-0006)*
- **AC-10.6** Gold types: an item's kind comes from the gateway's `instruments.category`; when the column is missing or empty it is worked out from the key, symbol and name (GOLD:XAU_USD spot, MCX: India gold rate, MF: gold fund, symbol ending -GB or starting SGB a gold bond, an ETF with GOLD in its name and not SILVER a gold ETF). *(added CR-0006)*
- **AC-10.7** Item detail: price, change since the previous close, the price time in IST, the plain-words label, what this type is (e.g. "Sovereign Gold Bond: 1 unit = 1 g of gold, 2.5% yearly interest"), where the price comes from, pin and remove, news cards that mention it, and "For information only. Not investment advice." *(added CR-0006)*
- **AC-10.8** Calm states: amber "Prices paused since &lt;time&gt; while NSE is open" only when a watched market is open and the gateway has been silent for over 2 minutes; otherwise "Markets closed, prices from the last close. NSE opens Fri 9:15 AM IST", or "Prices start when the market opens (NSE 9:15 AM IST)" before any price; per item "First price when NSE opens, Fri 9:15 AM IST"; a US holiday says "US market closed today for a holiday. Opens Fri 8:00 PM IST."; an unreachable source says "Prices can't be reached right now. The last prices stay until it's back." *(added CR-0006; changed CR-0009: gold spot, AC-10.14)*
- **AC-10.9** Market calendar: the gateway's `market.market_calendar` is used when the table exists and its row fits the current time; otherwise Distill's own market hours; Distill keeps working against the gateway as released (no `category`, no `market_calendar`). *(added CR-0006)*
- **AC-10.10** Tidy names: "TATA CONSULTANCY SERV LT" shows as "Tata Consultancy Services": a short-name list for common items and title case for other all-capital names, keeping ETF, NSE, SGB and similar in capitals. *(added CR-0006)*
- **AC-10.11** Strip setting: Every screen (default), Feed only, Off; kept with the watchlist in the account; prices are read only while the strip, the Watchlist or an item is on screen. *(added CR-0006)*
- **AC-10.12** Existing watchlists: a watchlist saved by v0.4.0 loads with its first 6 items pinned and the strip on every screen; a device still on v0.4.0 can't wipe pins, the setting or items 11 to 20; a copy saved by v0.5.0 stays readable by v0.4.0. *(added CR-0006)*
- **AC-10.13** Gold search keeps the fixed gold rows: searching "gold" (or choosing Gold) always lists gold spot, and the India gold rate for the founder (AC-9.8), whenever the gateway has them, however many bonds, ETFs and funds also match; they join only when every word typed is in their names, after an exact symbol match; Sovereign Gold Bonds are read after the other gold rows; when the India rate isn't in the price service, its heading says it comes from the studio's Zerodha connection. *(added CR-0007)*
- **AC-10.14** Gold spot and a quiet gateway: gold spot never counts as an open market for "Prices paused" (the gateway reads it only every few hours and rests while NSE, MCX and the US market are shut). With other items watched, the calm "Markets closed" note adds "Gold spot price from &lt;time&gt;"; with only gold spot watched and the gateway quiet, it says "Gold spot updates a few times a day. Price from &lt;time&gt;." "Prices paused since &lt;time&gt;" still shows while NSE, MCX or the US market is open and the gateway has been silent for over 2 minutes. *(added CR-0009)*

### US-11: A smoother look, a theme switch and AI-drawn story diagrams *(added CR-0008, #18)*
As a reader I want a polished app I can switch between light and dark, with each story given a short theme and a small diagram by the AI, so that the feed is pleasant to open and a story's shape is clear at a glance.
- **AC-11.1** Given any screen, then the header has a theme switch with System, Light and Dark (the current one marked `aria-checked`); choosing one applies it at once to every screen, keeps it on the device and saves it with my topics in the account; System follows the device's setting. *(added CR-0008)*
- **AC-11.2** Given a theme saved on this device, when the app opens, then that theme is applied before the app draws (no flash of the other theme), and the browser's bar colour (`theme-color`) matches it. *(added CR-0008)*
- **AC-11.3** Given two devices with different theme choices, when they sync, then the choice made last wins; given a device that sends no theme time (v0.5.1), then it can't overwrite a newer choice. *(added CR-0008)*
- **AC-11.4** Given an AI-summarised card, then it has a cover band in its topic's colour showing the theme the AI gave the story (2 to 5 words, trimmed to 40 characters, e.g. "The AI chip rush"); given no theme from the AI, then the band shows the topic's name. Headline-only cards keep the plain look. *(added CR-0008)*
- **AC-11.5** Given the AI's answer, then it may add one diagram of a kind it picks for the story: bars (2 to 6 numbers in the same unit), change (a value before and after, e.g. a price from 72,300 to 74,100), trend (3 to 8 values in time order) or steps (2 to 5 short stages, each at most 60 characters); every number must appear in the headline or snippet (as AC-3.3); a diagram that fails a check, or has too few points, is dropped and the card falls back to AC-4.2. *(added CR-0008)*
- **AC-11.6** Given a card with a diagram, then the feed card shows it compactly and the post shows it full size with its title; each diagram has a text version (`role="img"` with an `aria-label` listing its values or steps). *(added CR-0008)*
- **AC-11.7** Given cards and settings saved by v0.5.1 (no cover, diagram or theme time), when they load on the device or from the account, then they read unchanged and show with the topic's cover colour and the key-figure chart as before; v0.5.1 can still read what v0.6.0 saves. *(added CR-0008)*

### US-12: News sources the founder manages, chosen per person *(added CR-0010, #21)*
As the founder I want Distill's news sources in a list I manage, and as a reader I want to switch sources on or off for my own Distill, so that each feed comes from sources we trust.
- **AC-12.1** Given the News sources screen (`#/admin/sources`, linked from Idea Studio admin: Apps → Distill → News sources), then only Distill's admin role can use it (signed out: "sign in"; other roles: "admin only"), and it starts with today's sources: every publisher feed in `feeds.py` with its sections, Google News and GDELT; The Guardian, NewsData, Currents and Marketaux are listed as "Needs a key" while their key isn't set. *(added CR-0010)*
- **AC-12.2** Given the list, then each source shows its name, address, sections, On or Paused, and its last check: "OK · N stories", or "Failing since <when>: <why>" (the first failure time is kept until it answers again). "Check all now" asks every source that is on once (8-second limit each); the screen does this by itself when the last full check is more than 12 hours old. *(added CR-0010)*
- **AC-12.3** Given a new source (name, feed address, one or more sections), when it is saved, then the address is checked from the server at once (8-second limit) and saved only if it answers, is an RSS or Atom feed and has at least one story; otherwise it is refused with a plain reason: didn't answer in time, couldn't be reached, blocked or an error from the site, a web page and not a news feed, no stories, already in the list, not a web address or a private-network address. Nothing invalid is stored. *(added CR-0010)*
- **AC-12.4** Given a source, then its name, sections or address can be edited; a changed address is checked as in AC-12.3 before saving, and a failing one leaves the source as it was. Google News, GDELT and the keyed services keep their own address and sections (only the name can change). *(added CR-0010)*
- **AC-12.5** Given Pause, then the source stays listed but is not fetched for anyone until Resume. Given Remove, then the screen asks to confirm first, and the source goes from the list and from every feed. Google News and GDELT can be paused but not removed. *(added CR-0010)*
- **AC-12.6** Given Settings → Sources (`#/settings`, the gear in the header) and a signed-in person, then it shows the active sources grouped by section (and "Your keywords"), each with an on/off switch, all on by default; a source that serves several sections has one switch shown in each. The choice is saved to the person's account and follows them to every device (the change made last wins; a device on v0.6.1 can't undo it), and it changes only their own feed. *(added CR-0010)*
- **AC-12.7** Given a person's switched-off sources, when their feed refreshes, then those sources aren't asked; sources the founder adds later start on for everyone; paused, removed and key-less sources aren't listed. *(added CR-0010)*
- **AC-12.8** Given a signed-out visitor or the demo, then every active source is used (the server ignores any switched-off list it is sent), and Settings → Sources says so instead of showing switches. *(added CR-0010)*
- **AC-12.9** Given someone turns off every source for a section, then that section shows the warning "Every source for <Section> is off: your <Section> section will be empty." *(added CR-0010)*
- **AC-12.10** Given nobody changed a setting, then each feed is built from exactly the sources v0.6.1 used; existing topics, saved cards and watchlists read unchanged; and if the source list can't be read, the built-in list is used instead of an empty feed. *(added CR-0010)*

### US-13: Detailed story summaries in bullet points *(added CR-0011, #23)*
As a reader I want each story summarised in detail, as bullet points from the real article, so that I can understand it without leaving Distill.
- **AC-13.1** Given a summarised story in the feed, when its detailed summary is made, then the server reads the article page (8-second limit) and gives the article's main text (its paragraphs, without menus, scripts, captions, related links or footers) to Studio AI, which answers a longer summary and bullet points. *(added CR-0011)*
- **AC-13.2** Given the AI's detailed summary, then only facts stated in the article are used: any bullet point or summary sentence with a number not written in the article or headline is dropped. *(added CR-0011)*
- **AC-13.3** Given a detailed summary, then only the AI's summary and points are kept (in the card, synced to the account), never the article text, and the "Read the full article" link to the publisher stays. *(added CR-0011)*
- **AC-13.4** Given the page can't be read (a paywall or teaser under 400 characters, the site blocks or errors, it takes longer than 8 seconds, it isn't a web page, it redirects into a private network, or it is a Google News link), then the card keeps its short summary with "Detailed summary not available for this source", and it isn't tried again. An unusable AI answer is tried twice at most (once per visit), then treated the same way. *(added CR-0011)*
- **AC-13.5** Given a story with a detailed summary, then cards outside the feed (Saved) look as they do now, with the longer summary (4 to 5 sentences, at most 900 characters) from the article in place of the short one. *(added CR-0011)*
- **AC-13.6** Given a feed card with a detailed summary, then it shows its summary as bullet points only (up to 10), the first 3 to 4 on the card, with slides spread evenly (10 points: 4, 3, 3); a right arrow (and a swipe on phones) moves to the next points, a left arrow back, and dots show how many slides there are. The arrows and swipes don't open the story. *(added CR-0011)*
- **AC-13.7** Given a feed card, when it is tapped, then the full view shows the headline, source, time and every bullet point, with "Read the full article at <source>" at the bottom; keyboard users move between a card's slides with the left and right arrow keys. Works on phone and desktop, light and dark. *(added CR-0011)*
- **AC-13.8** Given summarised stories without a detailed summary, when the app opens or a refresh ends, then their detailed summaries are made in the background, one story at a time, newest first, and kept in the card, so each story is summarised once and opens instantly afterwards (syncing keeps a detailed summary made on any device). Until it is ready, the card shows its short summary with "Detailed points are being prepared". *(added CR-0011)*
- **AC-13.9** Given the AI server is offline or not set up, then no article page is read, nothing more is asked while it is away, and every card works as today with its short summary (and no "being prepared" note); detailed summaries resume once the AI is back. *(added CR-0011)*
- **AC-13.10** Given cards and saved cards made by v0.7.0 (no detailed summary), then they load and show their short summary as before, and v0.7.0 can still read cards saved by this version. *(added CR-0011)*

### US-14: Prices in rupees first, with a trend graph *(added CR-0012, #25)*
As a reader in India, I want every price in rupees first, the dollar-to-rupee rate as an item, a small graph of today's price on each item and a bigger one on tap, and (founder's decision) the Zerodha prices shared with everyone signed in, so that I can follow my watchlist at a glance in my own currency.

- **AC-14.1** Given an item priced in US dollars (US shares, international gold) and the gateway's `FX:USDINR` rate, then its price shows in rupees first with the dollar price in brackets, e.g. "₹15,221.69 ($164.63)", and its change in rupees with the same %; an Indian item shows rupees only, e.g. "₹2,640.30"; rupees use Indian digit grouping ("₹1,52,217.50"). *(added CR-0012)*
- **AC-14.2** Given a rupee price made from a dollar price, then the rate used and its time show on hover or tap ("₹/$ 92.46 at 8:30 PM IST", with the date when it isn't today), and the item's detail says which rate was used. The rate is read in the same request as the prices, only when a dollar price is shown. *(added CR-0012)*
- **AC-14.3** Given international gold (gold spot, priced in dollars), then it follows AC-14.1 like a US share. *(added CR-0012)*
- **AC-14.4** Given the rate isn't available (a gateway before Market Gateway E4, no rate yet, or an unusable rate), then a dollar price shows alone as before with "₹ rate not available"; a last rate kept with an error is still used. *(added CR-0012)*
- **AC-14.5** Given "US dollar in rupees" (`FX:USDINR`), then it can be added and watched like any other item; it shows in a "Currency" group with the badge FX, its price in rupees, the label "Daily reference rate", and it never makes the list say prices are paused or markets closed (a rate has no trading hours). *(added CR-0012)*
- **AC-14.6** Given the Add sheet, then a "Currency" filter lists the dollar rate with nothing typed, and searching "usd", "dollar", "rupee" or "inr" lists it too. *(added CR-0012)*
- **AC-14.7** Given today's points in `market.price_points` for an item (today in its market's time: New York for US shares, Indian time otherwise), then the Watchlist row and the pinned strip show a small line graph of them, green when the price is up since yesterday's close and red when down, next to an up or down arrow with the change and % since yesterday's close; with no points yet (a new item, or a market not open yet today), only the arrow and the change show. Today's points are read with the prices, at most every 5 minutes while a watched market is open and every 30 minutes otherwise. *(added CR-0012)*
- **AC-14.8** Given I tap an item, then its detail shows a bigger graph with 1D, 1W and 1M (today; the last 7 days; the last 30 days; at most 160 points each), its high and low, its first and last times, and on 1D a dashed line at yesterday's close; given the gateway keeps no history yet, then it says "Price graphs start once the price service keeps a history", and with too few points, "No graph yet today" or "Not enough prices yet for this graph". History is only sent for items the person may see (AC-9.8). *(added CR-0012)*
- **AC-14.9** Given the Distill admin, then Settings shows the switch "Share Zerodha prices with other users" (On by default); changing it is saved in the account database and applies to everyone within 30 seconds, with no release. Nobody else sees the switch or can change it. *(added CR-0012)*
- **AC-14.10** Given the switch can't be read (the account database doesn't answer), then Zerodha items are shown to the founder only until it can (the safe side). *(added CR-0012)*
- **AC-14.11** Given sharing is On, then each person's own watchlist and pins stay private to them: nobody sees anyone else's list, and the price answers name no one. *(added CR-0012)*
- **AC-14.12** Given watchlists, pins and settings saved by v0.8.0, then they load and work unchanged, on phone and desktop, in light and dark. *(added CR-0012)*

### US-15: Gemini backup AI when Studio AI is offline *(added CR-0013, #27)*
As the founder, I want Google Gemini to take over automatically when my own AI server (Studio AI) doesn't answer, at low cost and never above my monthly limit, with an admin screen to control it, so that the feed keeps working when my computer is off.

- **AC-15.1** Given Studio AI is set up, then it is always tried first, exactly as before (the same models, prompts and 12,000-character article text); Distill checks it with its own 5-second connection check (at most once a minute while it answers, without changing the shared kit's defaults), and when no Studio AI server answers (connection error, timeout, 5xx), Studio AI is skipped for 5 minutes on every server instance and then tried again on its own, with no manual switching. *(added CR-0013)*
- **AC-15.2** Given Studio AI doesn't answer and Gemini may be used, then Gemini makes the feed cards (summary, points, figures, cover theme and diagram) and the detailed summaries, and its answers pass the same checks as Studio AI's (numbers must be in the text, lengths and counts); given Studio AI answers badly (an unusable or mismatched answer), it is handled as before and Gemini is not called. *(added CR-0013)*
- **AC-15.3** Given a summarised card, then it records which AI made it (`ai_by`: "studio" or "gemini"; nothing on headline-only cards); readers see no difference, and the admin sees "Summarised by Gemini (backup AI)" in the card's full view. *(added CR-0013)*
- **AC-15.4** Given neither Studio AI nor Gemini can answer (Gemini switched off, paused, at its daily limit, without a key or failing), then readers get today's headline-only cards and "AI is offline right now", nothing crashes and nothing is retried in a loop; while Gemini can stand in, the app's AI status says online, so no offline note shows. *(added CR-0013)*
- **AC-15.5** Given a Gemini call, then it uses the official `google-genai` async client, passes the system prompt separately, asks for JSON with a flat response schema, uses the least thinking the model allows (temperature 0 only for Gemini 2.x, which still use it; ADR-0010), allows at most 600 output tokens for one story, 2,500 for a batch and 1,200 for a detailed summary, runs at most 3 at once, and logs its input, output and thinking tokens, never the key. *(added CR-0013)*
- **AC-15.6** Given a refresh while Gemini stands in, then all its new stories (up to 15) go in one Gemini call, each with an id, and the answers are mapped back to the cards; a story missing from the reply (or cut off) gets a headline-only card with no extra call; while Studio AI answers, the app curates story by story as before. *(added CR-0013)*
- **AC-15.7** Given a detailed summary on Gemini, then at most 8,000 characters of the article are sent; detailed summaries are kept by article address for 36 hours in the account database, so another reader opening the same story while Gemini stands in causes no call; Gemini's feed curation is reused only for readers with the same sections and keywords. *(added CR-0013)*
- **AC-15.8** Given Gemini answers 429 RESOURCE_EXHAUSTED or 402, then there is no retry and Gemini is paused for 15 minutes for every server instance (kept in the account database); given 500 or 503, one retry after 2 seconds, then give up; given the admin's daily request limit is reached (default 200; a batch counts as one), then readers get headline-only cards until the next day (Indian time); given the settings can't be read, Gemini isn't used. *(added CR-0013)*
- **AC-15.9** Given the Distill admin, then an AI settings screen next to News sources (linked from Settings and News sources, with the same sign-in rule: signed out 401, others 403) has a Backup AI on/off switch (On by default); changes apply at once on that server and within 30 seconds on the others, with no release. *(added CR-0013)*
- **AC-15.10** Given the AI settings screen, then the Gemini key is read only from `GEMINI_API_KEY` in Vercel, with no key box; the screen shows "Set in Vercel, ends in …XXXX" or "Not set: add GEMINI_API_KEY in Vercel"; the Gemini model name is `gemini-3.5-flash-lite` by default (checked in Google's docs on 6 Dec 2026), editable, and checked before saving. *(added CR-0013)*
- **AC-15.11** Given the AI settings screen, then it shows the daily request limit (editable, 0 to 5,000), today's Gemini requests, stories and tokens, whether Gemini is ready or why not (including a pause with its real reason and until when), Gemini's last error and last answer, and whether Studio AI is answering now. *(added CR-0013; the founder's request was cut off at this point, see CR-0013)*
- **AC-15.12** Given no `GEMINI_API_KEY`, then Distill behaves exactly as v0.9.0; cards saved by v0.9.0 load unchanged, v0.9.0 reads new cards, and every API response the app already used keeps its fields (cards only gain the optional `ai_by`). *(added CR-0013)*

### US-16: Test the AI connections from the AI settings screen *(added CR-0014, #29)*
As the Distill admin, I want a "Test connection" button for Studio AI and for the backup AI (Google Gemini), so I can see straight away whether each one answers, how fast, and if not, why.

- **AC-16.1** Given the AI settings screen, then the Studio AI box and the Backup AI (Google Gemini) box each have a "Test connection" button. *(added CR-0014)*
- **AC-16.2** Given a test, then it sends one tiny request (a one-word answer, very few tokens) and shows OK with how long it took, or the reason it failed in plain words: key missing or refused, model name not found, spend cap or quota reached, no answer (or Studio AI not set up). A Studio AI test neither starts nor ends the feed's 5-minute skip. *(added CR-0014)*
- **AC-16.3** Given the Gemini test, then it works even when the backup switch is off (and during a pause), uses the model saved on the screen, doesn't count towards the daily request limit and never starts the 15-minute pause; its tokens are added to today's counts. *(added CR-0014)*
- **AC-16.4** Given the Gemini model name isn't found, then the message says to check the model code in Google's docs. *(added CR-0014)*
- **AC-16.5** Given a test has just run, then that button can run again only after 10 seconds (on every server instance); the button counts down, and a faster request is refused with the wait. *(added CR-0014)*
- **AC-16.6** Given anyone but the Distill admin, then neither test can run (signed out 401, others 403); the Gemini key never appears in a test result, the logs or the browser. *(added CR-0014)*

### US-17: A fast, smooth app that doesn't ask you to sign in again for no reason *(added CR-0015, #31)*
As a Distill reader, I want the app to open, scroll and update smoothly like a social app, and not to ask me to sign in again for no reason, so that using it feels effortless.

- **AC-17.1** Given a signed-in person, then their pages and API calls go straight through without any call to the Studio Accounts hub; the hub's sign-in switch is only asked about for people without a valid session, and the app's own files (`/assets/`) skip the sign-in check. *(added CR-0015)*
- **AC-17.2** Given a valid session, then it is accepted even when the hub is slow or can't be reached, by the sign-in check and by the API (the hub's public key is held in the app; only an unknown key id is looked up on the hub, with a 4-second limit). Forged, expired and other-app tokens are still refused. *(added CR-0015)*
- **AC-17.3** Given the session runs out while the app is open, then the next answer saying "sign in" takes the reader to the sign-in page once (never twice within a minute, and never for someone who wasn't signed in during the visit), and after signing in they come back to the same screen; changes not yet synced stay on the device and sync afterwards. *(added CR-0015)*
- **AC-17.4** Given changes made in quick succession in the background (detailed summaries arriving), then they go to the account in one sync after a short pause (0.8 s), and what is waiting is sent when the page is hidden; given a change made while a sync is on its way, then that sync's answer never undoes it and the newer copy is sent straight after. *(added CR-0015)*
- **AC-17.5** Given a refresh, then each story appears in the feed as soon as its summary is ready (the "N new" pill still holds them while the reader is scrolled down), and the account's merge rules apply once at the end. *(added CR-0015)*
- **AC-17.6** Given anything else changes (the refresh counter, sync status, another card, a sync answer with the same content), then a card whose own story didn't change is not redrawn. *(added CR-0015)*
- **AC-17.7** Given the reader comes back to the Feed, Saved or the Watchlist, then it opens at the place they left; every other screen opens at the top. A card slides in only the first time it is drawn in a visit. *(added CR-0015)*
- **AC-17.8** Given a long feed on a phone, then scrolling stays light: cards and notes have solid backgrounds (no blur behind each one), the page background is drawn once on a fixed layer instead of being repainted on scroll, and on touch screens the header and bottom bar are near-solid instead of frosted. *(added CR-0015)*
- **AC-17.9** Given the app is open, then the AI status is checked once on opening and once a minute by one timer (not two), and the "AI is offline" banner still follows that check. *(added CR-0015)*

### US-18: My Portfolio page with an AI check-up (founder only) *(added CR-0016, #33)*
As the Distill admin, I want one private page that shows all my investments (shares, mutual funds, NPS, EPF and other savings) with facts worked out by the app and an AI check-up in plain words, so I can see what looks right, what needs attention and what to consider.

- **AC-18.1** Given anyone but the Distill admin, then the page, its links (menu bars and Settings) and its data are not shown, and every portfolio API route refuses (signed out 401, others 403). The data is kept under the admin's own user id. *(added CR-0016, changed CR-0017)*
- **AC-18.2** Given the admin uploads a Consolidated Account Statement PDF (NSDL or CDSL; CAMS and KFintech are read too) with its password, then it is read on the server in memory; the PDF and the password are never kept or logged; a file over 4 MB is refused. *(added CR-0016)*
- **AC-18.3** Given a statement is read, then only each holding's name, ISIN, units, cost (if given), value, asset type, source (Zerodha, Groww, fund houses, NPS or the broker's name) and the statement date are kept; PAN, the investor's name, address, email, mobile, folio, DP, client and PRAN numbers are dropped. *(added CR-0016)*
- **AC-18.4** Given a wrong password, a file that isn't a PDF, a scanned PDF or a layout Distill can't read, then the page says why in plain words and nothing changes. *(added CR-0016)*
- **AC-18.5** Given a newer statement, then its holdings replace the older one's and the page lists what changed (added, removed, units changed); a statement older than the one kept is refused and changes nothing. *(added CR-0016)*
- **AC-18.6** Given the admin adds by hand EPF (balance, as-of date, my and my employer's monthly contribution), NPS not in the statement, an FD, PPF, gold or cash, then it counts on the page; entries can be edited and deleted. *(added CR-0016)*
- **AC-18.7** Given "Delete all my portfolio data" and a confirmation, then holdings, entries, goal settings and the check-up are all deleted; without the confirmation nothing is. *(added CR-0016)*
- **AC-18.8** Given the page, then it shows the total value, invested vs today and the gain in rupees and %, counting only holdings whose cost is known and saying how many. *(added CR-0016)*
- **AC-18.9** Given the page, then it shows the mix by asset (equity, debt, gold, cash, retirement) and by source (Zerodha, Groww, fund houses, NPS, EPF, bank and other). *(added CR-0016)*
- **AC-18.10** Given the page, then holdings are grouped by type with today's value: shares and ETFs at the shared market database's price, mutual funds at AMFI's daily NAV, EPF, NPS and other entries as of their date; every value shows where it comes from and its date, and a price older than 5 days (a statement or entry older than 35 days) says it is old. When prices can't be read, the statement's value and date are shown with a note. AMFI's file is read in its old 6-column and its 8-column layout (since December 2026); a file with no readable line counts as "can't be read". *(added CR-0016, changed CR-0018)*
- **AC-18.11** Given the page, then facts worked out in Python (not by AI) show: the top 10 holdings and their share, any single stock above 10%, regular vs direct plans (count and value), the number of funds per category, and the emergency fund in months (cash, FDs and liquid funds over monthly expenses). *(added CR-0016)*
- **AC-18.12** Given goal settings (age 18 to 100, years to goal 0 to 60, risk comfort low, medium or high, monthly expenses), then they are kept and used for the emergency fund and the check-up. *(added CR-0016)*
- **AC-18.13** Given "Check my portfolio", then Gemini (never Studio AI) gets only the numbers of AC-18.8 to AC-18.11 and the goal settings, never holding names, ISINs, PAN or account numbers, and uses the Portfolio model. *(added CR-0016)*
- **AC-18.14** Given Gemini's answer, then it shows in three parts (What looks right, What needs attention, Suggestions to consider); each point names the number it rests on; a point whose number isn't in the input, or that says to buy or sell something, is dropped; the check-up is labelled "AI check-up for education, not investment advice." *(added CR-0016)*
- **AC-18.15** Given a check-up, then the latest one is kept with its date and is run again only on request or after a new upload (a newer statement marks it out of date and the page asks for a new one). *(added CR-0016)*
- **AC-18.16** Given a check-up, then it uses the feed's `GEMINI_API_KEY`, daily request limit, 15-minute pause on 429 or 402 and token counts; the AI settings screen has a Portfolio check-up box with its own switch and Portfolio model (default `gemini-3.5-flash-lite`). *(added CR-0016)*
- **AC-18.17** Given Gemini isn't set up, is switched off, paused or over the daily limit, then the page still shows everything else and says why there's no check-up. *(added CR-0016)*
- **AC-18.18** Given portfolio data, then it lives only in Distill's account database (table `distill_portfolio`, the admin's row), never in the device copy, the synced account copy, logs or the repository; previews without the database keep it in server memory and say so. *(added CR-0016)*
- **AC-18.19** Given this change, then Feed, Saved, Watchlist, prices and AI settings work as before; AI settings saved before load unchanged with the portfolio defaults, and the feed's backup AI keeps its own switch and model. *(added CR-0016)*
- **AC-18.20** Given the Distill admin on any screen size, then My Portfolio sits in the main menu bar next to Feed, Watchlist, Saved and Topics (the top bar on wide screens, the bottom bar on phones, with its own icon), marked as the current page while it is open; nobody else sees it there. *(added CR-0017, #35)*

## Screens and flows
| Screen | Shows | Empty state | Error state |
|---|---|---|---|
| Sign-in (Studio Accounts kit) | Email and password | n/a | "Wrong email or password" |
| Feed (home) | Topic chips, Refresh button, "Last updated" time, "N new" pill while new cards wait, card list with publish times, "You're up to date" | "Choose your topics to start" + button | "AI is offline right now" banner with headline-only cards; "Couldn't reach &lt;source&gt;" note |
| Topics | Multi-select section grid, keyword input with chips, Save | No keywords is fine | "Pick at least one section" |
| Post detail | Cover band with the AI theme, summary, key points, AI diagram or chart, source link, Save toggle, Back *(changed CR-0008)* | n/a | "This post has expired" + Back to feed |
| Saved | Saved cards, newest first, Unsave | "Nothing saved yet. Tap the bookmark on any post." | n/a |
| Pinned strip (under the header) *(added CR-0006)* | Up to 6 pinned items: short name, type badge, price (rupees first, dollars in brackets, CR-0012), change with an arrow and today's small graph (CR-0012); a calm one-line note; on wide screens "N more slots · Edit" | Hidden when nothing is pinned or the setting is Off | One-line amber "Prices paused" only while a watched market is open; "Prices can't be reached right now" |
| Watchlist (its own tab; replaces Prices) *(added CR-0005, changed CR-0006, CR-0012)* | Items grouped Gold, Indian shares, US shares, Currency with today's small graph, price (rupees first; tap a dollar item's price for the rate), change with an arrow and a star to pin; Edit mode (reorder, remove); "On top of every screen" order; "Show pinned prices" setting; the information-only note | "Add gold or a share to follow its price" + Add button | "Price source not set up yet"; "Prices paused since &lt;time&gt; while NSE is open"; "Markets closed, prices from the last close. NSE opens Fri 9:15 AM IST"; "Prices start when the market opens (NSE 9:15 AM IST)"; "US market closed today for a holiday"; "Prices can't be reached right now" |
| Add to watchlist (sheet over the Watchlist) *(added CR-0006)* | Search by name or symbol, chips All, Gold, Indian shares, US shares, Currency (CR-0012); results grouped, the five gold types each with a one-line explanation; Add / Added | "Search by name or symbol" | "No matches yet"; "Price source not set up yet"; "You can watch up to 20 items" |
| Settings → Sources *(added CR-0010)* | Active sources grouped by section and "Your keywords", each with an on/off switch; "N of M sources on"; admin link for the admin | Signed out: "Sign in to choose your sources. Until then, Distill uses every active source." | "The list of sources can't be loaded right now"; amber "your <Section> section will be empty" |
| Settings → Prices (admin) *(added CR-0012)* | The switch "Share Zerodha prices with other users" and what On or Off means | n/a | "The setting can't be loaded right now"; "can't be saved right now. Nothing was changed" |
| My Portfolio (admin) *(added CR-0016)* | Total value, invested vs today and gain; mix by asset and by source; Facts; AI check-up (button, label, three parts, date); holdings by type with value, source and date; Statement upload (PDF and password) with what changed; Added by hand (EPF, NPS, FD, PPF, gold, cash); Goal settings; Delete all | "Start with your statement" | The server's plain reason for an unreadable statement; "Share prices / fund prices can't be read right now"; why there's no check-up; "This page is only for the Distill admin" |
| News sources (admin) *(added CR-0010)* | Each source: name, address, sections, On / Paused / Needs a key, last check; Check all now; Add a source; Edit, Pause or Resume, Remove (with a confirmation) | n/a | The server's plain reason for a refused feed; "This screen is for the Distill admin" |
| Item detail *(added CR-0006, changed CR-0012)* | Badge, symbol and exchange, name, price (rupees first, with the rate used), change with an arrow, the market state with the next opening, Pin on top / Remove, "Price trend" graph with 1D, 1W, 1M, "What this is", price time, label, source, updates, "In your news", the information-only note | "No news cards mention it right now" | "This item isn't in your watchlist" + back to the Watchlist |

Flow: sign in → Topics (first time) → Feed → Refresh (progress shows "Fetching news", then "Summarising 3 of 12") → tap card → detail → back. Bottom navigation on phones: Feed, Watchlist, Saved, Topics (the old `#/prices` link opens the Watchlist). *(changed CR-0005, CR-0006)*

## Look and feel
*(changed CR-0008: the founder asked for a smoother, cooler look with a light and dark switch; see [CR-0008](../changes/CR-0008-ui-refresh.md) and [DESIGN.md](../design/DESIGN.md))*
- **Personality:** calm, clear, finished; smooth and cool ("Night desk").
- **Feels right for:** someone on a phone in a short break who wants to be done in two minutes, and at a desk in the morning.
- **Colour mood:** deep blue-black glass in dark mode and crisp cool white in light mode, with a teal-to-cyan accent and one colour per topic for card covers; no red alert colours except real errors. *(changed CR-0008)*
- **Typography:** crisp sans for UI (system), Sora (geometric display) for headlines. *(changed CR-0008)*
- **Take cues from:** a single-column card rhythm, editorial headline typography, calm spacing. No ad slots, no infinite scroll, no busy colour blocks.
- **Avoid:** autoplay, red badges and counters, "trending" sections, streaks or anything that pulls you back.
- **Delight moment:** reaching the end: a gentle "You're up to date" with a small check and the time of the next refresh.

## Stack
Tier R, React + FastAPI on Vercel (Singapore, `sin1`). See [ADR-0002](../adr/0002-stack.md).
News sources sit behind a `NewsSource` adapter, built from the founder's news source list (CR-0010): GDELT DOC API, Google News and publisher RSS feeds need no key; The Guardian, NewsData.io, Currents and Marketaux are switched on only when their key environment variables are set. A mock source is used in tests. AI sits behind a `Curator` adapter using the Studio AI kit, with a mock for tests.

## API outline
| Method | Path | Purpose |
|---|---|---|
| GET | /api/health | Health check |
| GET | /api/sections | List of sections offered |
| GET | /api/ai/status | Whether Studio AI answers (for the offline banner) |
| POST | /api/feed/refresh | Takes topics (sections, keywords) and existing story keys; returns candidate articles (or curated cards), `ai_status` and failed sources |
| POST | /api/feed/curate | Curates one article (used to show progress card by card within the function time limit) |
| POST | /api/feed/detail | Reads one story's article page and answers its detailed summary and points, or `unavailable`, `offline`, `not_configured`, `error`; the article text is never kept *(added CR-0011)* |
| POST | /api/feed/merge | Applies the expiry and replacement rules to a set of cards (works without the account database) |
| GET | /api/market/search | Search the shared market database's instruments (Zerodha items as AC-9.8 allows); optional `group` (gold, india, us, currency); each result carries its category, group, tidy name and short name *(added CR-0005, changed CR-0006)* |
| POST | /api/market/watch | Upsert keys into `market.watch_symbols` (AC-9.3) *(added CR-0005)* |
| GET | /api/market/prices | Latest prices for up to 20 keys, with labels, category and tidy names, the gateway's paused state, and a `markets` map (state, next open, holiday note; from `market_calendar` or Distill's own clock); from CR-0012 each dollar item's `price_inr`, `prev_close_inr`, `change_inr` and the `fx` rate used *(added CR-0005, changed CR-0006, CR-0012)* |
| GET | /api/market/history | Price history for up to 20 keys from `market.price_points`: `range` 1d, 1w or 1m; `available` false before Market Gateway E4 *(added CR-0012)* |
| GET, PUT | /api/admin/market-sharing | The switch "Share Zerodha prices with other users" (admin only) *(added CR-0012)* |
| GET | /api/sources | The active sources a reader can switch on or off *(added CR-0010)* |
| GET, POST | /api/admin/sources | The full source list; add a source after a server check (admin only) *(added CR-0010)* |
| PATCH, DELETE | /api/admin/sources/{id} | Edit, pause or resume, or remove a source (admin only) *(added CR-0010)* |
| POST | /api/admin/sources/check | Check every source that is on and keep each result (admin only) *(added CR-0010)* |
| GET, PUT | /api/me/state | Reads and syncs the signed-in person's topics, cards and settings with the account database |
| POST | /api/feed/curate-batch | All new stories of one refresh: "studio" (curate story by story) or every card from one Gemini call *(added CR-0013)* |
| GET | /api/ai/status | `{configured, online}`: online while Studio AI or the backup can answer *(changed CR-0013)* |
| GET | /api/ai/studio-status | Studio AI's own status (the shared kit's route, moved) *(added CR-0013)* |
| GET, PUT | /api/admin/ai | The AI settings: backup switch, model, daily limit, today's use, pause and errors (admin only) *(added CR-0013)* |
| GET, DELETE | /api/admin/portfolio | The founder's portfolio valued today, with facts and the check-up state; DELETE with `confirm=yes` deletes it all (admin only) *(added CR-0016)* |
| POST | /api/admin/portfolio/statement | Body: URL-encoded password, a newline, then the PDF (up to 4 MB); read in memory (admin only) *(added CR-0016)* |
| POST, PUT, DELETE | /api/admin/portfolio/manual[/{id}] | Add, edit, delete an EPF, NPS, FD, PPF, gold or cash entry (admin only) *(added CR-0016)* |
| PUT | /api/admin/portfolio/goals | Goal settings (admin only) *(added CR-0016)* |
| POST | /api/admin/portfolio/checkup | One Gemini check-up of the numbers (admin only) *(added CR-0016)* |
| POST | /api/admin/ai/test/{studio\|gemini} | One tiny test request: `{target, ok, reason, message, seconds, model, tested_at}`; 429 `too_soon` within 10 seconds (admin only) *(added CR-0014)* |

## Data model
User data (topics, cards, saved state) lives in the account database: hosted Postgres on Neon (Singapore), connected to the Vercel project as `DATABASE_URL` (Production only), reached through a `Store` adapter (`PostgresStore`). One table, `distill_user_state`, one JSON document per person, created automatically when missing. The browser keeps a copy first, so the feed works when the database can't be reached. Previews, tests and local runs have no `DATABASE_URL` and stay device-only (a memory store in tests). The Vercel functions stay stateless. Each row carries the user id from Studio Accounts. *(changed CR-0002; see [ADR-0004](../adr/0004-account-database-on-neon.md))*

| Entity | Fields |
|---|---|
| Topics | sections (list), keywords (list), updated_at |
| Card | id, topic_section, title, source_name, source_url, published_at, fetched_at, summary, key_points (list), key_figures (list of {label, value, unit}), story_key, relevance, saved (bool), saved_changed_at, ai_status, replaced_at (optional, added CR-0004), cover (optional, added CR-0008), visual (optional {kind, title, unit, points: [{label, value}], steps: [text]}, added CR-0008), detail_status (optional `ready` or `unavailable`), detail_summary, detail_points (up to 10), detail_tries (all optional, added CR-0011) |
| Settings | last_refreshed_at, theme (`system`, `light` or `dark`), theme_changed_at (optional, added CR-0008), sources_off (optional list of source ids, added CR-0010), sources_changed_at (optional, added CR-0010) |
| News source list *(added CR-0010)* | One JSON document in the table `distill_settings` (key `news_sources`): version, sources [{id, name, url, sections, kind (rss, google-news, gdelt, guardian, newsdata, currents, marketaux), paused, builtin, note, check {at, ok, stories, error, failing_since}, added_at, updated_at}], checked_at, updated_at. Missing: the built-in list. See [ADR-0007](../adr/0007-news-source-list-in-the-account-database.md) |
| Backup AI *(added CR-0013)* | `distill_settings` rows `ai_settings` (backup_on, model, daily_limit, updated_at), `gemini_pause` (until, reason, at), `studio_ai_skip` (until, why), `gemini_status` (last_error, last_error_at, last_ok_at); table `distill_ai_usage` (one row per day in Indian time: requests, input/output/thinking tokens, stories); table `distill_ai_cache` (key, kind, value, expires_at: detailed summaries by address for 36 h, Gemini curation by address and topics for 24 h). Cards gain `ai_by`. See [ADR-0010](../adr/0010-gemini-backup-ai.md) |
| My Portfolio *(added CR-0016)* | Table `distill_portfolio` (user_id, data, updated_at), the admin's row only: version, holdings [{id, name, isin, kind (share, etf, fund, bond, nps), asset, source, units, cost, value, statement_date, symbol, exchange, category, plan}], statement_date, statement_kind, uploaded_at, changes, manual [{id, kind, label, value, as_of, invested, my_monthly, employer_monthly}], goals {age, years_to_goal, risk, monthly_expenses}, checkup {at, model, right, attention, suggestions, dropped, statement_date}, checkup_stale. `ai_settings` gains portfolio_on and portfolio_model. AMFI NAVs of the founder's funds cached in `distill_ai_cache` (kind `nav`, 6 h). See [ADR-0012](../adr/0012-portfolio-statement-in-memory-and-numbers-only-ai.md) |
| Zerodha sharing switch *(added CR-0012)* | One JSON document in `distill_settings` (key `market_sharing`): share_kite (bool, true when missing), updated_at. See [ADR-0009](../adr/0009-rupee-prices-history-and-zerodha-sharing.md) |
| Watchlist *(added CR-0005, changed CR-0006)* | keys (the first 10 market keys such as `NSE:TCS`, `US:EPAM`, `GOLD:XAU_USD`, in display order), more (items 11 to 20), pinned (up to 6 keys, in strip order), strip (`every`, `feed` or `off`), version (2; absent in v0.4.0 copies, which the migration upgrades), updated_at |

Prices are not stored by Distill: they are read from the founder's shared market database (`MARKET_DATABASE_URL`, the contract's `app` role) through a `MarketData` adapter; see [ADR-0005](../adr/0005-market-data-from-shared-database.md). *(added CR-0005)*

## Non-functional requirements
- Works from 360px wide with no sideways scroll; bottom navigation on phones.
- First load under 2 seconds on 4G; a refresh of 3 topics finishes in under 60 seconds when Studio AI is up.
- Accessible: labels on every control, AA contrast, keyboard navigation, alt text for charts (a one-line text version of the figures).
- Light and dark themes: follow the system setting by default, or the reader's choice (AC-11.1). *(changed CR-0008)*
- Clear error messages; every card links to its source and shows the source name (attribution).
- No full article text stored or shown; only headline, snippet and the AI summary.

## Out of scope
- Push or email digests; any refresh while the app is in the background. *(changed CR-0004: refreshing on a timer while the Feed is open and visible is now in scope, AC-8.4)*
- AI-drawn diagrams beyond the four kinds in AC-11.5 (bars, change, trend, steps); AI-made images. *(changed CR-0008)*
- A second database or storage service for Distill's own data; everything Distill keeps stays in the one Neon database. *(changed CR-0002; CR-0005 only reads the founder's separate market database)*
- Calling Zerodha, Finnhub, MetalCharts or a currency service from Distill, and price alerts. *(added CR-0005; changed CR-0012: price graphs are now in scope, US-14; changed CR-0016: reading AMFI's public daily NAV file for the founder's own funds is in scope, US-18)*
- Investment advice: the portfolio check-up is for education only and never says to buy or sell anything. *(added CR-0016)*
- Paid news APIs, payments, ads, sharing, comments, multiple languages.
- Calling Ollama from the browser.

## Decisions (founder, 25 Nov 2026)
- **Database:** saved posts and topics sync across devices. *(changed CR-0002)* On 26 Nov 2026 the founder chose Neon (hosted Postgres, Singapore) over the home data server, to be able to check usage; it is connected to the Vercel project as `DATABASE_URL` for Production only. Up to 4 people, signed in with Studio Accounts. The home data server kit in `data-server/` is no longer used.
- **News keys:** the founder adds free keys in Vercel when wanted; GDELT, Google News and RSS are always on.
- **RSS defaults:** the founder's list, approved 25 Nov 2026, is in [backend/distill/feeds.py](../../backend/distill/feeds.py). Each section fetches only its own feeds, in parallel with an 8-second timeout. Dead feeds found during the build are dropped. Cards are built from the headline and snippet only.
- **Refresh:** automatic when the Feed opens and the last refresh is 15 minutes old or more, every 15 minutes while the Feed is open and visible, and on coming back after 15 minutes or more, plus a manual Refresh button. *(changed CR-0004, 26 Nov 2026)*

## Open questions
- Whether to turn Distill into a business is revisited after 30 days of use.
