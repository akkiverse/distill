import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import type { AdminAi, AiTestResult } from "../types";
import { H, deviceOnly, fakeServer, iso, renderApp, seed } from "./helpers";

const topics = { sections: ["finance"], keywords: ["gold"], updated_at: iso(H) };

function adminAi(over: Partial<AdminAi> = {}): AdminAi {
  return {
    backup_on: false, model: "gemini-3.5-flash-lite", daily_limit: 200, updated_at: null, key_set: true, key_hint: "a1B2", ready: false,
    not_ready_reason: "switched_off", paused_until: null, pause_reason: "", last_error: "", last_error_at: null, last_ok_at: null,
    today: { day: "2026-12-06", requests: 3, daily_limit: 200, input_tokens: 1000, output_tokens: 200, thinking_tokens: 10, stories: 9 },
    studio: { configured: true, online: true, skipped_until: null }, saved_in_database: true, ...over,
  };
}

const result = (over: Partial<AiTestResult>): AiTestResult => ({
  target: "gemini", ok: true, reason: "ok", message: "OK: gemini-3.5-flash-lite answered in 0.8 s.", seconds: 0.8, model: "gemini-3.5-flash-lite",
  tested_at: "2026-12-06T06:40:00Z", ...over,
});

const asAdmin = (role = "admin", over: Record<string, any> = {}) => ({
  ...deviceOnly,
  "GET /auth/me": () => ({ json: { signed_in: true, user: { name: "Akki", role } } }),
  "PUT /api/me/state": (b: any) => ({ json: { state: b, synced_at: "now" } }),
  "GET /api/sources": () => ({ json: { sources: [] } }),
  "GET /api/admin/ai": () => ({ json: adminAi() }),
  ...over,
});

describe("US-16: Test connection buttons on the AI settings screen (CR-0014)", () => {
  it("AC-16.1, AC-16.2: the Studio AI box has a Test connection button that shows OK and how long it took", async () => {
    const server = fakeServer(asAdmin("admin", {
      "POST /api/admin/ai/test/studio": () => ({ json: result({ target: "studio", message: "OK: gemma4:e4b answered in 1.2 s.", model: "gemma4:e4b" }) }),
    }));
    seed({ topics });
    renderApp("#/admin/ai");
    await userEvent.click(await screen.findByRole("button", { name: "Test connection: Studio AI" }));
    expect(await screen.findByTestId("test-studio")).toHaveTextContent("OK: gemma4:e4b answered in 1.2 s.");
    expect(server.calls.filter((c) => c.method === "POST" && c.path === "/api/admin/ai/test/studio")).toHaveLength(1);
    expect(server.calls.some((c) => c.path === "/api/admin/ai/test/gemini")).toBe(false);
  });

  it("AC-16.1, AC-16.3: the Gemini box has its own button, works with the switch off, and refreshes today's tokens", async () => {
    let reads = 0;
    const server = fakeServer(asAdmin("admin", {
      "GET /api/admin/ai": () => {
        reads += 1;
        return { json: adminAi(reads > 1 ? { today: { ...adminAi().today, input_tokens: 1014 } } : {}) };
      },
      "POST /api/admin/ai/test/gemini": () => ({ json: result({}) }),
    }));
    seed({ topics });
    renderApp("#/admin/ai");
    expect(await screen.findByRole("switch", { name: /Use Gemini/ })).not.toBeChecked();
    expect(screen.getByText(/Tests the saved model, gemini-3.5-flash-lite/)).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Test connection: Backup AI (Google Gemini)" }));
    expect(await screen.findByTestId("test-gemini")).toHaveTextContent("OK: gemini-3.5-flash-lite answered in 0.8 s.");
    await waitFor(() => expect(screen.getByTestId("today")).toHaveTextContent("1,014 in"));
    expect(screen.getByTestId("today")).toHaveTextContent("3 of 200");
    expect(server.calls.filter((c) => c.path === "/api/admin/ai/test/gemini")).toHaveLength(1);
  });

  it("AC-16.2, AC-16.4: a failure says why in plain words, such as an unknown model name", async () => {
    const msg = "Model name not found: Google doesn't know \"gemini-9\". Check the model code in Google's docs (https://ai.google.dev/gemini-api/docs/models), then save it here.";
    fakeServer(asAdmin("admin", { "POST /api/admin/ai/test/gemini": () => ({ json: result({ ok: false, reason: "model_not_found", message: msg }) }) }));
    seed({ topics });
    renderApp("#/admin/ai");
    await userEvent.click(await screen.findByRole("button", { name: /Test connection: Backup AI/ }));
    const line = await screen.findByTestId("test-gemini");
    expect(line).toHaveTextContent(/Check the model code in Google's docs/);
    expect(line).toHaveClass("bad");
  });

  it("AC-16.3: a test keeps an unsaved model name or limit in the form", async () => {
    fakeServer(asAdmin("admin", { "POST /api/admin/ai/test/gemini": () => ({ json: result({}) }) }));
    seed({ topics });
    renderApp("#/admin/ai");
    const model = await screen.findByLabelText("Gemini model");
    await userEvent.clear(model);
    await userEvent.type(model, "gemini-3.6-flash");
    await userEvent.click(screen.getByRole("button", { name: /Test connection: Backup AI/ }));
    await screen.findByTestId("test-gemini");
    await new Promise((r) => setTimeout(r, 30));
    expect(screen.getByLabelText("Gemini model")).toHaveValue("gemini-3.6-flash");
  });

  it("AC-16.5: after a test the button waits 10 seconds; a refusal from the server shows its wait", async () => {
    fakeServer(asAdmin("admin", {
      "POST /api/admin/ai/test/studio": () => ({ json: result({ target: "studio" }) }),
      "POST /api/admin/ai/test/gemini": () => ({ status: 429, json: { error: { code: "too_soon", message: "One test every 10 seconds. Try again in 7 s.", retry_after: 7 } } }),
    }));
    seed({ topics });
    renderApp("#/admin/ai");
    await userEvent.click(await screen.findByRole("button", { name: "Test connection: Studio AI" }));
    expect(await screen.findByRole("button", { name: /Test again in 10 s: Studio AI/ })).toBeDisabled();
    await userEvent.click(screen.getByRole("button", { name: /Test connection: Backup AI/ }));
    expect(await screen.findByTestId("test-gemini")).toHaveTextContent("One test every 10 seconds. Try again in 7 s.");
    expect(screen.getByRole("button", { name: /Test again in 7 s: Backup AI/ })).toBeDisabled();
  });

  it("AC-16.6: people who aren't the admin see no test buttons", async () => {
    const server = fakeServer(asAdmin("user"));
    seed({ topics });
    renderApp("#/admin/ai");
    expect(await screen.findByText(/This screen is for the Distill admin/)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /Test connection/ })).toBeNull();
    expect(server.calls.some((c) => c.path.startsWith("/api/admin/ai/test"))).toBe(false);
  });
});
