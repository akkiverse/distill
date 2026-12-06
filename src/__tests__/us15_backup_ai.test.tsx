import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { keyLine, readyLine } from "../screens/AdminAI";
import { localMerge } from "../state";
import type { AdminAi } from "../types";
import { H, card, deviceOnly, fakeServer, iso, renderApp, seed } from "./helpers";

const topics = { sections: ["finance"], keywords: ["gold"], updated_at: iso(H) };
const due = { last_refreshed_at: iso(4 * H), theme: "system" as const }; // refresh on open
const art = (id: string, title: string) => ({
  id, title, snippet: "", url: `https://news.example.com/${id}`, source_name: "Mint", published_at: iso(H), section: "finance", via: "rss",
});
const ARTICLES = [art("g1", "Gold rises again"), art("g2", "Rupee ends flat"), art("g3", "Sensex dips")];

const feedServer = (over: Record<string, any> = {}) => ({
  ...deviceOnly,
  "POST /api/feed/merge": (b: any) => ({ json: { cards: localMerge(b.cards, b.new_cards) } }),
  "POST /api/feed/refresh": () => ({ json: { articles: ARTICLES, failed_sources: [], fetched_at: "now" } }),
  "POST /api/feed/curate": (b: any) => ({ json: { card: card(b.article.id, { title: b.article.title, summary: `Studio: ${b.article.title}.`, fetched_at: iso(0), ai_by: "studio" }), ai_status: "ok" } }),
  ...over,
});

function adminAi(over: Partial<AdminAi> = {}): AdminAi {
  return {
    backup_on: true, model: "gemini-3.5-flash-lite", daily_limit: 200, updated_at: null, key_set: true, key_hint: "a1B2", ready: true,
    not_ready_reason: "", paused_until: null, pause_reason: "", last_error: "", last_error_at: null, last_ok_at: "2026-12-06T05:30:00Z",
    today: { day: "2026-12-06", requests: 7, daily_limit: 200, input_tokens: 12345, output_tokens: 2400, thinking_tokens: 60, stories: 41 },
    studio: { configured: true, online: false, skipped_until: "2026-12-06T06:05:00Z" }, saved_in_database: true, ...over,
  };
}

const asAdmin = (role = "admin", over: Record<string, any> = {}) => ({
  ...deviceOnly,
  "GET /auth/me": () => ({ json: { signed_in: true, user: { name: "Akki", role } } }),
  "PUT /api/me/state": (b: any) => ({ json: { state: b, synced_at: "now" } }),
  "GET /api/sources": () => ({ json: { sources: [] } }),
  "GET /api/admin/ai": () => ({ json: adminAi() }),
  ...over,
});

describe("US-15: Gemini backup AI (CR-0013)", () => {
  it("AC-15.6: while Gemini stands in, a refresh gets every story from one batch call and asks nothing story by story", async () => {
    const server = fakeServer(feedServer({
      "POST /api/feed/curate-batch": (b: any) => ({ json: { mode: "gemini", results: [
        { article_id: "g1", card: card("g1", { title: "Gold rises again", summary: "Gold rose for a third day.", fetched_at: iso(0), ai_by: "gemini" }), ai_status: "ok" },
        { article_id: "g2", card: null, ai_status: "ok" },
        { article_id: "g3", card: card("g3", { title: "Sensex dips", summary: "", key_points: [], ai_status: "error", fetched_at: iso(0) }), ai_status: "error" },
      ].filter(() => b.articles.length === 3) } }),
    }));
    seed({ topics, settings: due });
    renderApp();
    expect(await screen.findByText("Gold rose for a third day.")).toBeInTheDocument();
    const sent = server.calls.find((c) => c.path === "/api/feed/curate-batch")!;
    expect(sent.body).toMatchObject({ sections: ["finance"], keywords: ["gold"] });
    expect(sent.body.articles.map((a: { id: string }) => a.id)).toEqual(["g1", "g2", "g3"]);
    expect(server.calls.filter((c) => c.path === "/api/feed/curate")).toHaveLength(0);
    const cards = await screen.findAllByTestId("card");
    expect(cards.map((c) => c.querySelector("h2, h3")?.textContent)).not.toContain("Rupee ends flat"); // judged not useful
    const sensex = cards.find((c) => c.textContent?.includes("Sensex dips"))!;
    expect(within(sensex).queryByText("AI summary")).toBeNull(); // missing from the reply: headline only, tried again next time
    const seen = JSON.parse(localStorage.getItem("distill.seen.v1") ?? "{}");
    expect(Object.keys(seen)).toEqual(expect.arrayContaining(["https://news.example.com/g1", "https://news.example.com/g2"]));
    expect(Object.keys(seen)).not.toContain("https://news.example.com/g3");
  });

  it("AC-15.1, AC-15.6: while Studio AI answers, the stories are curated one by one exactly as before", async () => {
    const server = fakeServer(feedServer({ "POST /api/feed/curate-batch": () => ({ json: { mode: "studio", results: [] } }) }));
    seed({ topics, settings: due });
    renderApp();
    expect(await screen.findByText("Studio: Sensex dips.")).toBeInTheDocument();
    expect(server.calls.filter((c) => c.path === "/api/feed/curate").map((c) => c.body.article.id)).toEqual(["g1", "g2", "g3"]);
    expect(server.calls.filter((c) => c.path === "/api/feed/curate")[0].body).toEqual({ article: ARTICLES[0], sections: ["finance"], keywords: ["gold"] });
  });

  it("AC-15.12: with a server that has no batch route (or a blip), the stories are curated one by one as before", async () => {
    const server = fakeServer(feedServer()); // no curate-batch route: 404
    seed({ topics, settings: due });
    renderApp();
    expect(await screen.findByText("Studio: Gold rises again.")).toBeInTheDocument();
    expect(server.calls.filter((c) => c.path === "/api/feed/curate")).toHaveLength(3);
  });

  it("AC-15.4: when neither AI can answer, the batch gives headline-only cards and the offline note, with no more calls", async () => {
    const server = fakeServer(feedServer({
      "GET /api/ai/status": () => ({ json: { configured: true, online: false } }),
      "POST /api/feed/curate-batch": (b: any) => ({ json: { mode: "offline", results: b.articles.map((a: any) => (
        { article_id: a.id, card: card(a.id, { title: a.title, summary: "", key_points: [], ai_status: "offline", fetched_at: iso(0) }), ai_status: "offline" })) } }),
    }));
    seed({ topics, settings: due });
    renderApp();
    // the Feed's note (the top banner shows too, since the live check says offline: CR-0015 draws it reliably)
    expect(await screen.findByText(/AI is offline right now\. You'll see headlines only/)).toBeInTheDocument();
    expect(await screen.findAllByTestId("card")).toHaveLength(3);
    expect(server.calls.filter((c) => c.path === "/api/feed/curate")).toHaveLength(0);
  });

  it("AC-15.3: only the admin sees that a card was made by Gemini; readers see no difference", async () => {
    const c = card("p1", { title: "Gold rises again", ai_by: "gemini" });
    fakeServer(asAdmin());
    seed({ topics, settings: { last_refreshed_at: iso(60_000), theme: "system" }, cards: [c] });
    const { unmount } = renderApp("#/post/p1");
    expect(await screen.findByText("Summarised by Gemini (backup AI)")).toBeInTheDocument();
    unmount();
    fakeServer(asAdmin("user"));
    renderApp("#/post/p1");
    expect(await screen.findByRole("heading", { name: "Gold rises again" })).toBeInTheDocument();
    await new Promise((r) => setTimeout(r, 30));
    expect(screen.queryByText(/Summarised by Gemini/)).toBeNull();
  });

  it("AC-15.9: the AI settings screen is for the admin only, and linked from Settings and News sources", async () => {
    fakeServer(asAdmin("user"));
    seed({ topics });
    const { unmount } = renderApp("#/admin/ai");
    expect(await screen.findByText(/This screen is for the Distill admin/)).toBeInTheDocument();
    unmount();
    fakeServer(asAdmin());
    renderApp("#/settings");
    expect(await screen.findByRole("link", { name: "AI settings (admin)" })).toHaveAttribute("href", "#/admin/ai");
  });

  it("AC-15.9: the admin switches the backup off and on", async () => {
    const server = fakeServer(asAdmin("admin", { "PUT /api/admin/ai": (b: any) => ({ json: adminAi({ ...b, ready: b.backup_on, not_ready_reason: b.backup_on ? "" : "switched_off" }) }) }));
    seed({ topics });
    renderApp("#/admin/ai");
    const sw = await screen.findByRole("switch", { name: /Use Gemini when Studio AI doesn't answer/ });
    expect(sw).toBeChecked();
    await userEvent.click(sw);
    await waitFor(() => expect(screen.getByRole("switch", { name: /Use Gemini/ })).not.toBeChecked());
    expect(server.calls.find((c) => c.method === "PUT" && c.path === "/api/admin/ai")!.body).toEqual({ backup_on: false, model: "gemini-3.5-flash-lite", daily_limit: 200 });
    expect(screen.getByTestId("ready-line")).toHaveTextContent("Off: when Studio AI doesn't answer, readers get headline-only cards.");
  });

  it("AC-15.10: the key shows only as set or not set, with its last four characters; no key box", async () => {
    fakeServer(asAdmin());
    seed({ topics });
    renderApp("#/admin/ai");
    expect(await screen.findByTestId("key-line")).toHaveTextContent("Set in Vercel, ends in …a1B2");
    expect(screen.queryByLabelText(/key/i)).toBeNull();
    expect(keyLine({ key_set: false, key_hint: "" })).toBe("Not set: add GEMINI_API_KEY in Vercel");
  });

  it("AC-15.10, AC-15.8: the model name and daily limit are checked, then saved", async () => {
    const server = fakeServer(asAdmin("admin", { "PUT /api/admin/ai": (b: any) => ({ json: adminAi({ ...b, today: { ...adminAi().today, daily_limit: b.daily_limit } }) }) }));
    seed({ topics });
    renderApp("#/admin/ai");
    const model = await screen.findByLabelText("Gemini model");
    expect(model).toHaveValue("gemini-3.5-flash-lite");
    await userEvent.clear(model);
    await userEvent.type(model, "Gemini Pro!");
    await userEvent.click(screen.getByRole("button", { name: "Save" }));
    expect(await screen.findByRole("alert")).toHaveTextContent(/model's code from Google's docs/);
    expect(server.calls.some((c) => c.method === "PUT" && c.path === "/api/admin/ai")).toBe(false);
    await userEvent.clear(model);
    await userEvent.type(model, "gemini-3.6-flash");
    const limit = screen.getByLabelText("Daily request limit");
    await userEvent.clear(limit);
    await userEvent.type(limit, "50");
    await userEvent.click(screen.getByRole("button", { name: "Save" }));
    await waitFor(() => expect(server.calls.some((c) => c.method === "PUT" && c.path === "/api/admin/ai")).toBe(true));
    expect(server.calls.find((c) => c.method === "PUT" && c.path === "/api/admin/ai")!.body).toEqual({ backup_on: true, model: "gemini-3.6-flash", daily_limit: 50 });
    expect(await screen.findByTestId("today")).toHaveTextContent("7 of 50");
  });

  it("AC-15.11: the screen shows today's use, Studio AI's state and any pause with its real reason", async () => {
    const paused = adminAi({ ready: false, not_ready_reason: "paused", paused_until: "2026-12-06T06:15:00Z", pause_reason: "429 RESOURCE_EXHAUSTED: the Gemini project's quota or spend cap is used up", last_error: "429 RESOURCE_EXHAUSTED: the Gemini project's quota or spend cap is used up", last_error_at: "2026-12-06T06:00:00Z" });
    fakeServer(asAdmin("admin", { "GET /api/admin/ai": () => ({ json: paused }) }));
    seed({ topics });
    renderApp("#/admin/ai");
    const today = await screen.findByTestId("today");
    expect(today).toHaveTextContent("7 of 200");
    expect(today).toHaveTextContent("41");
    expect(today).toHaveTextContent("12,345 in · 2,400 out · 60 thinking");
    expect(screen.getByTestId("ready-line")).toHaveTextContent(/Paused until .*: 429 RESOURCE_EXHAUSTED/);
    expect(screen.getByTestId("studio-line")).toHaveTextContent(/Not answering\. Distill tries it again after/);
    expect(readyLine(adminAi({ ready: false, not_ready_reason: "daily_limit" }))).toMatch(/limit of 200 requests is used up/);
  });
});
