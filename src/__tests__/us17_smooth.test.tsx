import { act, fireEvent, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { KEEPS_PLACE } from "../App";
import { CardView } from "../components/CardView";
import { noteSignedIn, resetSessionForTests, restoreAfterSignIn, sessionEnded, SIGNIN_GUARD_MS } from "../session";
import { keepSame, SYNC_AFTER_MS } from "../state";
import type { UserState } from "../types";
import { H, card, deviceOnly, fakeServer, iso, renderApp, seed } from "./helpers";

const topics = { sections: ["finance"], keywords: [], updated_at: iso(H) };
const recent = { last_refreshed_at: iso(5 * 60_000), theme: "system" as const }; // no refresh on open
const due = { last_refreshed_at: iso(4 * H), theme: "system" as const }; // refresh on open
const setScroll = (y: number) => Object.defineProperty(window, "scrollY", { configurable: true, writable: true, value: y });
const go = (hash: string) => act(() => {
  window.location.hash = hash;
  window.dispatchEvent(new HashChangeEvent("hashchange"));
});
const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));

/** The account echoes what it gets (the simplest merge), and counts the syncs. */
const echoSync = { "PUT /api/me/state": (b: UserState) => ({ json: { state: b, synced_at: "now" } }) };

// Vitest hands CSS imports over empty, so the style sheet is read from disk (Node's fs, typed loosely on purpose).
const fsName = "node:fs";
const fs: { readFileSync: (path: string, enc: string) => string } = await import(/* @vite-ignore */ fsName);
const css = fs.readFileSync("src/styles.css", "utf8"); // tests run from the repo root

/** A CSS rule's body, by its exact selector (every rule with that selector, joined). */
const rules = (selector: string) => {
  const out: string[] = [];
  const plain = css.replace(/\/\*[\s\S]*?\*\//g, "");
  const re = /([^{}]+)\{([^{}]*)\}/g;
  for (let m = re.exec(plain); m; m = re.exec(plain)) if (m[1].trim() === selector) out.push(m[2]);
  return out.join("\n");
};

afterEach(() => {
  resetSessionForTests();
  sessionStorage.clear();
  setScroll(0);
});

describe("US-17: A fast, smooth app that doesn't ask you to sign in again for no reason (CR-0015)", () => {
  it("AC-17.3: when the session runs out while the app is open, it goes to sign-in once and remembers the screen", async () => {
    noteSignedIn(true);
    fakeServer({ "GET /auth/me": () => ({ json: { signed_in: false } }) });
    window.location.hash = "#/saved";
    const reload = vi.fn();
    expect(await sessionEnded(reload)).toBe(true);
    expect(reload).toHaveBeenCalledTimes(1);
    expect(sessionStorage.getItem("distill.back")).toBe("#/saved");
    // a second "sign in" answer straight after doesn't send them again (no loops)
    resetSessionForTests();
    noteSignedIn(true);
    expect(await sessionEnded(reload)).toBe(false);
    expect(reload).toHaveBeenCalledTimes(1);
    expect(SIGNIN_GUARD_MS).toBe(60_000);
    // back from sign-in, Distill opens where they were
    window.location.hash = "";
    restoreAfterSignIn();
    expect(window.location.hash).toBe("#/saved");
    expect(sessionStorage.getItem("distill.back")).toBeNull();
  });

  it("AC-17.3: someone who wasn't signed in (sign-in switched off), or still is, is never sent to sign-in", async () => {
    const reload = vi.fn();
    fakeServer({ "GET /auth/me": () => ({ json: { signed_in: false } }) });
    expect(await sessionEnded(reload)).toBe(false); // not signed in during this visit
    noteSignedIn(true);
    fakeServer({ "GET /auth/me": () => ({ json: { signed_in: true, user: { name: "A" } } }) });
    expect(await sessionEnded(reload)).toBe(false); // the hub still says signed in: a different 401 (for example admin only)
    expect(reload).not.toHaveBeenCalled();
  });

  it("AC-17.3: an API answer saying 'sign in' after the session ran out starts the quiet sign-in", async () => {
    const server = fakeServer({
      ...deviceOnly,
      "GET /auth/me": () => ({ json: { signed_in: server.calls.filter((c) => c.path === "/auth/me").length <= 1, user: { name: "Akki" } } }),
      "PUT /api/me/state": () => ({ status: 401, json: { error: { code: "signin_required", message: "Sign in to use this app." } } }),
    });
    seed({ topics, settings: recent, cards: [card("a1", { title: "Save later" })] });
    renderApp();
    expect(await screen.findByText("Akki")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Save “Save later”" }));
    // jsdom can't reload; the guard proves the sign-in was started
    await waitFor(() => expect(sessionStorage.getItem("distill.signin.at")).not.toBeNull());
  });

  it("AC-17.4: a run of detailed summaries is sent to the account in one sync, not one each", async () => {
    const server = fakeServer({
      ...deviceOnly,
      ...echoSync,
      "POST /api/feed/detail": () => ({ json: { status: "ready", summary: "Longer.", points: ["One.", "Two.", "Three."] } }),
    });
    seed({ topics, settings: recent, cards: [card("d1"), card("d2"), card("d3"), card("d4")] });
    renderApp();
    await waitFor(() => expect(server.calls.filter((c) => c.path === "/api/feed/detail")).toHaveLength(4));
    await sleep(SYNC_AFTER_MS + 300);
    const syncs = server.calls.filter((c) => c.path === "/api/me/state");
    expect(syncs).toHaveLength(2); // the one on opening, then one for all four summaries
    expect(syncs[1].body.cards.every((c: { detail_status?: string }) => c.detail_status === "ready")).toBe(true);
  });

  it("AC-17.4: a save made while a sync is on its way isn't undone by that sync's answer, and is sent straight after", async () => {
    let release: () => void = () => undefined;
    let first = true;
    const stale: UserState[] = [];
    const server = fakeServer({
      ...deviceOnly,
      "PUT /api/me/state": (b: UserState) => {
        stale.push(b);
        return { json: { state: b, synced_at: "now" } };
      },
    });
    // the first sync (on opening) answers late, with the copy it was sent (the card not saved)
    const plain = server.fetchMock.getMockImplementation()!;
    server.fetchMock.mockImplementation(async (input: RequestInfo | URL, init?: RequestInit) => {
      if (first && (init?.method ?? "GET") === "PUT") {
        first = false;
        const res = await plain(input, init);
        await new Promise<void>((r) => (release = r));
        return res;
      }
      return plain(input, init);
    });
    seed({ topics, settings: recent, cards: [card("s1", { title: "Keep me" })] });
    renderApp();
    const save = await screen.findByRole("button", { name: "Save “Keep me”" });
    await waitFor(() => expect(stale).toHaveLength(1)); // the first sync is on its way
    fireEvent.click(save);
    await act(async () => release());
    await waitFor(() => expect(stale.length).toBeGreaterThanOrEqual(2));
    expect(stale.at(-1)!.cards[0].saved).toBe(true);
    expect(screen.getByRole("button", { name: "Unsave “Keep me”" })).toHaveAttribute("aria-pressed", "true");
    expect(JSON.parse(localStorage.getItem("distill.v1")!).state.cards[0].saved).toBe(true);
  });

  it("AC-17.5: during a refresh each story shows as soon as its summary is ready", async () => {
    let second: () => void = () => undefined;
    const articles = ["n1", "n2"].map((id) => ({ id, title: `Story ${id}`, snippet: "", url: `https://news.example.com/${id}`, source_name: "Mint", published_at: iso(H), section: "finance", via: "rss" }));
    const server = fakeServer({
      ...deviceOnly,
      "POST /api/feed/refresh": () => ({ json: { articles, failed_sources: [], fetched_at: "now" } }),
      "POST /api/feed/curate-batch": () => ({ json: { mode: "studio", results: [] } }),
      "POST /api/feed/curate": (b) => ({ json: { card: card(b.article.id, { title: `Ready ${b.article.id}`, fetched_at: iso(0) }), ai_status: "ok" } }),
    });
    const plain = server.fetchMock.getMockImplementation()!;
    server.fetchMock.mockImplementation(async (input: RequestInfo | URL, init?: RequestInit) => {
      const body = init?.body ? JSON.parse(String(init.body)) : null;
      if (String(input).includes("/api/feed/curate") && body?.article?.id === "n2") await new Promise<void>((r) => (second = r));
      return plain(input, init);
    });
    seed({ topics, settings: due });
    renderApp();
    expect(await screen.findByText("Ready n1")).toBeInTheDocument(); // while the second is still being summarised
    expect(screen.getByText("Summarising 2 of 2")).toBeInTheDocument();
    await act(async () => second());
    expect(await screen.findByText("Ready n2")).toBeInTheDocument();
    await waitFor(() => expect(screen.getAllByTestId("card")).toHaveLength(2)); // no doubles after the final merge
  });

  it("AC-17.6: the account's copy keeps this device's objects wherever nothing changed", () => {
    const a = card("a");
    const b = card("b");
    const prev: UserState = { version: 1, topics: { sections: ["finance"], keywords: [], updated_at: null }, cards: [a, b], settings: { last_refreshed_at: null, theme: "system" }, updated_at: null };
    const copy = JSON.parse(JSON.stringify(prev)) as UserState;
    expect(keepSame(prev, copy)).toBe(prev); // nothing changed: nothing is redrawn
    const changed = { ...copy, cards: [copy.cards[0], { ...copy.cards[1], saved: true }] };
    const out = keepSame(prev, changed);
    expect(out.cards[0]).toBe(a); // unchanged card: same object
    expect(out.cards[1]).not.toBe(b);
    expect(out.cards[1].saved).toBe(true);
    expect(out.topics).toBe(prev.topics);
  });

  it("AC-17.6: story cards are drawn again only when their own story changes", () => {
    expect((CardView as unknown as { $$typeof: symbol }).$$typeof).toBe(Symbol.for("react.memo"));
    const compare = (CardView as unknown as { compare: (a: object, b: object) => boolean }).compare;
    const c = card("x");
    expect(compare({ card: c, index: 8, feed: true }, { card: c, index: 9, feed: true })).toBe(true);
    expect(compare({ card: c, index: 1, feed: true }, { card: { ...c }, index: 1, feed: true })).toBe(false);
  });

  it("AC-17.7: coming back to the feed from a story returns to the same place; other screens open at the top", async () => {
    fakeServer(deviceOnly);
    const scrollTo = vi.fn();
    window.scrollTo = scrollTo as unknown as typeof window.scrollTo;
    seed({ topics, settings: recent, cards: [card("p1", { title: "Read me" })] });
    renderApp();
    await screen.findByText("Read me");
    expect([...KEEPS_PLACE]).toEqual(["/", "/saved", "/watchlist"]);
    setScroll(640);
    go("#/post/p1");
    expect(scrollTo).toHaveBeenLastCalledWith({ top: 0 });
    setScroll(0);
    go("#/");
    expect(scrollTo).toHaveBeenLastCalledWith({ top: 640 });
    go("#/topics");
    expect(scrollTo).toHaveBeenLastCalledWith({ top: 0 });
  });

  it("AC-17.7: a card slides in the first time it is drawn, not again when the reader comes back", async () => {
    fakeServer(deviceOnly);
    seed({ topics, settings: recent, cards: [card("e-first", { title: "Fresh card" })] });
    renderApp();
    expect((await screen.findByText("Fresh card")).closest("article")).toHaveClass("enter");
    go("#/topics");
    go("#/");
    expect((await screen.findByText("Fresh card")).closest("article")).not.toHaveClass("enter");
  });

  it("AC-17.8: cards and notes are solid (no blur behind each one), and the page background isn't repainted on scroll", () => {
    const card = rules(".card");
    expect(card).toContain("background: var(--surface)");
    expect(card).not.toMatch(/backdrop-filter/);
    expect(rules(".note, .box, .side, .wl-list, .res, .wl-empty")).not.toMatch(/backdrop-filter/);
    expect(css).not.toMatch(/background-attachment:\s*fixed/);
    expect(rules("body::before")).toMatch(/position: fixed/);
    expect(rules(".card")).not.toMatch(/animation:/); // only .card.enter slides in
    expect(rules(".card.enter")).toMatch(/animation: rise/);
    expect(css).toMatch(/@media \(hover: none\) \{\s*\.top, \.top::before \{ backdrop-filter: none/);
  });

  it("AC-17.9: the AI status is checked once on opening (one timer), and the banner still shows when it's offline", async () => {
    const server = fakeServer({ ...deviceOnly, "GET /api/ai/status": () => ({ json: { configured: true, online: false } }) });
    seed({ topics, settings: recent, cards: [card("q1")] });
    renderApp();
    expect(await screen.findByText("AI is offline right now. New stories show as headlines until it's back.")).toBeInTheDocument();
    await sleep(50);
    expect(server.calls.filter((c) => c.path === "/api/ai/status")).toHaveLength(1);
  });
});
