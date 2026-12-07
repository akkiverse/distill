import { screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { H, deviceOnly, fakeServer, iso, renderApp, seed } from "./helpers";

// B16 (CR-0017, #35): My Portfolio sits in the menu bar next to Feed, Watchlist, Saved and Topics.
const topics = { sections: ["finance"], keywords: [], updated_at: iso(H) };
const as = (role: string | null) => ({
  ...deviceOnly,
  "GET /auth/me": () => ({ json: role ? { signed_in: true, user: { name: "Akki", role } } : { signed_in: false } }),
  "PUT /api/me/state": (b: any) => ({ json: { state: b, synced_at: "now" } }),
  "GET /api/sources": () => ({ json: { sources: [] } }),
  "GET /api/admin/portfolio": () => ({ json: { error: { code: "test", message: "not needed here" } }, status: 500 }),
});

const bars = () => screen.getAllByRole("navigation", { name: "Main" });
const labels = (bar: HTMLElement) => within(bar).getAllByRole("link").map((a) => a.textContent?.trim());

describe("B16: My Portfolio in the menu bar (CR-0017)", () => {
  it("AC-18.20: the admin has Portfolio after Topics in both the top bar and the phone's bottom bar", async () => {
    fakeServer(as("admin"));
    seed({ topics });
    renderApp("#/");
    await waitFor(() => expect(within(bars()[1]).queryByRole("link", { name: "Portfolio" })).not.toBeNull());
    const [top, bottom] = bars();
    expect(labels(top)).toEqual(["Feed", "Watchlist", "Saved", "Topics", "Portfolio"]);
    expect(labels(bottom)).toEqual(["Feed", "Watchlist", "Saved", "Topics", "Portfolio"]);
    expect(within(bottom).getByRole("link", { name: "Portfolio" })).toHaveAttribute("href", "#/portfolio");
    expect(within(bottom).getByRole("link", { name: "Portfolio" }).querySelector("svg")).not.toBeNull();
  });

  it("AC-18.20: on the Portfolio page its menu button is marked as the current page", async () => {
    fakeServer(as("admin"));
    seed({ topics });
    renderApp("#/portfolio");
    await waitFor(() => expect(within(bars()[1]).queryByRole("link", { name: "Portfolio" })).not.toBeNull());
    for (const bar of bars()) {
      expect(within(bar).getByRole("link", { name: "Portfolio" })).toHaveAttribute("aria-current", "page");
      expect(within(bar).getByRole("link", { name: "Topics" })).not.toHaveAttribute("aria-current");
    }
  });

  it("AC-18.20, AC-18.1: a signed-in reader who isn't the admin sees only the four usual buttons", async () => {
    fakeServer(as("user"));
    seed({ topics });
    renderApp("#/");
    await screen.findAllByRole("navigation", { name: "Main" });
    await new Promise((r) => setTimeout(r, 50));
    for (const bar of bars()) expect(labels(bar)).toEqual(["Feed", "Watchlist", "Saved", "Topics"]);
  });

  it("AC-18.20, AC-18.1: signed out (or sign-in off), the menu bars stay as they were", async () => {
    fakeServer(as(null));
    seed({ topics });
    renderApp("#/");
    await screen.findAllByRole("navigation", { name: "Main" });
    await new Promise((r) => setTimeout(r, 50));
    for (const bar of bars()) expect(labels(bar)).toEqual(["Feed", "Watchlist", "Saved", "Topics"]);
  });
});
