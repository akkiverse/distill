import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { dayText, valueNote } from "../screens/Portfolio";
import type { AdminAi, PortfolioView } from "../types";
import { H, deviceOnly, fakeServer, iso, renderApp, seed } from "./helpers";

const topics = { sections: ["finance"], keywords: [], updated_at: iso(H) };

function pv(over: Partial<PortfolioView> = {}): PortfolioView {
  return {
    has_data: true, statement_date: "2026-11-30", statement_kind: "CDSL", uploaded_at: "2026-12-01T04:00:00Z", changes: [],
    totals: { value: 343100, invested: 85000, invested_value: 107500, gain: 22500, gain_pct: 26.5, with_cost: 2, lines: 7 },
    by_asset: [{ name: "Equity", value: 253000, pct: 73.7 }, { name: "Debt", value: 30100, pct: 8.8 }, { name: "Retirement", value: 60000, pct: 17.5 }],
    by_source: [{ name: "Zerodha", value: 126000, pct: 36.7 }, { name: "Groww", value: 52500, pct: 15.3 }],
    groups: [
      { id: "shares", name: "Shares", value: 84000, lines: [
        { id: "a", name: "Sample Shares Ltd", kind: "share", asset: "equity", source: "Zerodha", units: 20, cost: null, value: 84000, value_date: "2026-11-25",
          value_from: "market", old: false, gain: null, category: "", plan: "", manual: false },
      ] },
      { id: "funds", name: "Mutual funds", value: 52500, lines: [
        { id: "b", name: "Sample Flexi Cap Fund - Direct", kind: "fund", asset: "equity", source: "Groww", units: 25, cost: 40000, value: 52500,
          value_date: "2026-11-10", value_from: "nav", old: true, gain: 12500, category: "Flexi Cap Fund", plan: "direct", manual: false },
      ] },
    ],
    manual: [],
    facts: {
      top: [{ name: "Sample Shares Ltd", value: 84000, pct: 24.5 }], top_pct: 24.5, big_stocks: [{ name: "Sample Shares Ltd", value: 84000, pct: 24.5 }],
      largest_stock_pct: 24.5, plans: { direct_count: 2, direct_value: 82600, regular_count: 1, regular_value: 55000, regular_pct_of_funds: 40 },
      categories: [{ category: "Flexi Cap Fund", count: 2, value: 107500 }],
      emergency: { months: 3, money: 60100, monthly_expenses: 20000, note: "3 months of expenses in cash, FDs and liquid funds." }, counts: { share: 1 },
    },
    goals: { age: null, years_to_goal: null, risk: null, monthly_expenses: 20000 },
    checkup: null, checkup_stale: false,
    checkup_state: { ready: true, reason: "", message: "", label: "AI check-up for education, not investment advice." },
    notes: [], saved_in_database: true, ...over,
  };
}

const CHECKUP = {
  at: "2026-12-07T06:00:00Z", model: "gemini-3.5-flash-lite", dropped: 1, statement_date: "2026-11-30",
  right: [{ text: "Equity is 73.7%, which suits your goal.", number: "73.7", about: "mix_by_asset_pct" }],
  attention: [{ text: "One stock is 24.5% of everything.", number: "24.5", about: "largest_single_stock_pct" }],
  suggestions: [{ text: "Regular plans are 40% of fund value; direct plans cost less.", number: "40", about: "mutual_fund_plans" }],
};

const as = (role: string | null, over: Record<string, any> = {}) => ({
  ...deviceOnly,
  "GET /auth/me": () => ({ json: role ? { signed_in: true, user: { name: "Akki", role } } : { signed_in: false } }),
  "PUT /api/me/state": (b: any) => ({ json: { state: b, synced_at: "now" } }),
  "GET /api/sources": () => ({ json: { sources: [] } }),
  "GET /api/admin/portfolio": () => ({ json: pv() }),
  ...over,
});

describe("US-18: My Portfolio (CR-0016)", () => {
  it("AC-18.1: only the admin sees the Portfolio link (top bar and Settings) and the page", async () => {
    fakeServer(as("user"));
    seed({ topics });
    renderApp("#/settings");
    await screen.findByText(/Choose which news sources/);
    await waitFor(() => expect(screen.queryByRole("link", { name: /Portfolio/ })).toBeNull());
    window.location.hash = "#/portfolio";
    expect(await screen.findByText("This page is only for the Distill admin.")).toBeInTheDocument();
  });

  it("AC-18.1: a non-admin's page never asks the server for portfolio data", async () => {
    const server = fakeServer(as("user"));
    seed({ topics });
    renderApp("#/portfolio");
    expect(await screen.findByText("This page is only for the Distill admin.")).toBeInTheDocument();
    expect(server.calls.some((c) => c.path.startsWith("/api/admin/portfolio"))).toBe(false);
  });

  it("AC-18.1: the admin sees the links", async () => {
    fakeServer(as("admin"));
    seed({ topics });
    renderApp("#/settings");
    expect(await screen.findByRole("link", { name: "My Portfolio (admin)" })).toHaveAttribute("href", "#/portfolio");
    // AC-18.20 (CR-0017): Portfolio is in both menu bars now (top on wide screens, bottom on phones).
    const menu = await screen.findAllByRole("link", { name: "Portfolio" });
    expect(menu).toHaveLength(2);
    for (const a of menu) expect(a).toHaveAttribute("href", "#/portfolio");
  });

  it("AC-18.8, AC-18.9: total, invested vs today with gain, and both mixes", async () => {
    fakeServer(as("admin"));
    seed({ topics });
    renderApp("#/portfolio");
    const sum = await screen.findByTestId("pf-summary");
    expect(sum).toHaveTextContent("₹3,43,100");
    expect(sum).toHaveTextContent("Invested ₹85,000 → today ₹1,07,500 +₹22,500 (26.5%)");
    expect(sum).toHaveTextContent("cost known for 2 of 7 holdings");
    expect(screen.getByTestId("mix-asset")).toHaveTextContent("Equity73.7%");
    expect(within(screen.getByTestId("mix-asset")).getByRole("img")).toHaveAccessibleName(/Equity 73.7%, Debt 8.8%, Retirement 17.5%/);
    expect(screen.getByTestId("mix-source")).toHaveTextContent("Zerodha36.7%");
  });

  it("AC-18.10: every value shows where it comes from and its date; old ones say so", async () => {
    fakeServer(as("admin"));
    seed({ topics });
    renderApp("#/portfolio");
    const shares = await screen.findByTestId("pf-group-shares");
    expect(shares).toHaveTextContent("Market price, 25 Nov 2026");
    expect(screen.getByTestId("pf-group-funds")).toHaveTextContent("Fund NAV (AMFI), 10 Nov 2026 · old");
    expect(valueNote({ value_from: "statement", value_date: "2026-11-30", old: false })).toBe("Statement value, 30 Nov 2026");
    expect(dayText(null)).toBe("date unknown");
  });

  it("AC-18.11: the facts worked out by the app", async () => {
    fakeServer(as("admin"));
    seed({ topics });
    renderApp("#/portfolio");
    const facts = await screen.findByTestId("pf-facts");
    expect(facts).toHaveTextContent("Sample Shares Ltd (24.5%)");
    expect(facts).toHaveTextContent("2 direct · 1 regular (₹55,000, 40% of fund value)");
    expect(facts).toHaveTextContent("Flexi Cap Fund 2");
    expect(screen.getByTestId("pf-emergency")).toHaveTextContent("3 months");
  });

  it("AC-18.2, AC-18.15: upload sends the password and the PDF in one body, clears the password, then runs the check-up", async () => {
    const server = fakeServer(as("admin", {
      "POST /api/admin/portfolio/statement": () => ({ json: pv({ statement_date: "2026-12-31", checkup_stale: false }) }),
      "POST /api/admin/portfolio/checkup": () => ({ json: pv({ statement_date: "2026-12-31", checkup: CHECKUP }) }),
    }));
    seed({ topics });
    renderApp("#/portfolio");
    const file = new File(["%PDF-1.7 made up"], "cas.pdf", { type: "application/pdf" });
    await userEvent.upload(await screen.findByLabelText("Statement PDF (up to 4 MB)"), file);
    await userEvent.type(screen.getByLabelText("Its password"), "ABC DE/1");
    await userEvent.click(screen.getByRole("button", { name: "Upload statement" }));
    expect(await screen.findByTestId("pf-right")).toHaveTextContent("Equity is 73.7%, which suits your goal. (based on 73.7)");
    const call = server.calls.find((c) => c.path === "/api/admin/portfolio/statement")!;
    expect(call.body).toBeInstanceOf(Blob);
    const text = await new Promise<string>((done) => {
      const r = new FileReader();
      r.onload = () => done(String(r.result));
      r.readAsText(call.body as Blob);
    });
    expect(text.slice(0, 40)).toBe("ABC%20DE%2F1\n%PDF-1.7 made up");
    expect(screen.getByLabelText("Its password")).toHaveValue("");
    expect(localStorage.getItem("distill.v1")).not.toContain("Sample");
    expect(server.calls.filter((c) => c.path === "/api/admin/portfolio/checkup")).toHaveLength(1);
  });

  it("AC-18.4: an unreadable statement shows the server's plain reason", async () => {
    fakeServer(as("admin", {
      "POST /api/admin/portfolio/statement": () => ({ status: 422, json: { error: { code: "wrong_password", message: "The password didn't open this statement." } } }),
    }));
    seed({ topics });
    renderApp("#/portfolio");
    await userEvent.upload(await screen.findByLabelText("Statement PDF (up to 4 MB)"), new File(["%PDF"], "cas.pdf", { type: "application/pdf" }));
    await userEvent.click(screen.getByRole("button", { name: "Upload statement" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("The password didn't open this statement.");
  });

  it("AC-18.5: what changed since the last statement", async () => {
    fakeServer(as("admin", {
      "GET /api/admin/portfolio": () => ({ json: pv({ changes: [
        { change: "added", name: "New Fund", units_before: null, units_after: 10 },
        { change: "units_changed", name: "Sample Shares Ltd", units_before: 20, units_after: 25 },
      ] }) }),
    }));
    seed({ topics });
    renderApp("#/portfolio");
    const ch = await screen.findByTestId("pf-changes");
    expect(ch).toHaveTextContent("Added: New Fund");
    expect(ch).toHaveTextContent("Units changed: Sample Shares Ltd (20 → 25)");
  });

  it("AC-18.6: add an EPF entry with both monthly contributions", async () => {
    const server = fakeServer(as("admin", {
      "POST /api/admin/portfolio/manual": (b: any) => ({ status: 201, json: pv({ manual: [{ id: "epf-1", ...b }] }) }),
    }));
    seed({ topics });
    renderApp("#/portfolio");
    const form = await screen.findByRole("form", { name: "Add an entry" });
    await userEvent.type(within(form).getByLabelText("Balance (₹)"), "500000");
    await userEvent.clear(within(form).getByLabelText("As of"));
    await userEvent.type(within(form).getByLabelText("As of"), "2026-10-31");
    await userEvent.type(within(form).getByLabelText("My monthly contribution (₹)"), "1800");
    await userEvent.type(within(form).getByLabelText("Employer's monthly contribution (₹)"), "1800");
    await userEvent.click(within(form).getByRole("button", { name: "Add" }));
    expect(await screen.findByTestId("pf-manual")).toHaveTextContent("monthly: you ₹1,800, employer ₹1,800");
    expect(server.calls.find((c) => c.path === "/api/admin/portfolio/manual")!.body).toEqual({
      kind: "epf", label: "", value: 500000, as_of: "2026-10-31", invested: null, my_monthly: 1800, employer_monthly: 1800,
    });
  });

  it("AC-18.7: delete all asks first", async () => {
    const server = fakeServer(as("admin", { "DELETE /api/admin/portfolio": () => ({ json: { deleted: true } }) }));
    seed({ topics });
    renderApp("#/portfolio");
    await userEvent.click(await screen.findByRole("button", { name: "Delete all my portfolio data" }));
    expect(server.calls.some((c) => c.method === "DELETE")).toBe(false);
    await userEvent.click(screen.getByRole("button", { name: "Yes, delete everything" }));
    await waitFor(() => expect(server.calls.some((c) => c.method === "DELETE" && c.path === "/api/admin/portfolio")).toBe(true));
    expect(await screen.findByText("All your portfolio data was deleted.")).toBeInTheDocument();
  });

  it("AC-18.12: goal settings are sent as numbers", async () => {
    const server = fakeServer(as("admin", { "PUT /api/admin/portfolio/goals": (b: any) => ({ json: pv({ goals: b }) }) }));
    seed({ topics });
    renderApp("#/portfolio");
    await userEvent.type(await screen.findByLabelText("Age"), "38");
    await userEvent.type(screen.getByLabelText("Years to goal"), "15");
    await userEvent.selectOptions(screen.getByLabelText("Risk comfort"), "medium");
    await userEvent.click(screen.getByRole("button", { name: "Save goal settings" }));
    await waitFor(() => expect(server.calls.find((c) => c.path === "/api/admin/portfolio/goals")?.body).toEqual({ age: 38, years_to_goal: 15, risk: "medium", monthly_expenses: 20000 }));
  });

  it("AC-18.14: the check-up's three parts, each point with its number, and the label", async () => {
    fakeServer(as("admin", { "GET /api/admin/portfolio": () => ({ json: pv({ checkup: CHECKUP }) }) }));
    seed({ topics });
    renderApp("#/portfolio");
    expect(await screen.findByTestId("pf-attention")).toHaveTextContent("One stock is 24.5% of everything. (based on 24.5)");
    expect(screen.getByTestId("pf-suggestions")).toHaveTextContent("(based on 40)");
    expect(screen.getByTestId("pf-check")).toHaveTextContent("AI check-up for education, not investment advice.");
  });

  it("AC-18.15: a check-up from before the latest statement says so", async () => {
    fakeServer(as("admin", { "GET /api/admin/portfolio": () => ({ json: pv({ checkup: CHECKUP, checkup_stale: true }) }) }));
    seed({ topics });
    renderApp("#/portfolio");
    expect(await screen.findByText("This check-up is from before your latest statement.")).toBeInTheDocument();
  });

  it("AC-18.17: when the AI can't run, the facts still show and the page says why", async () => {
    fakeServer(as("admin", { "GET /api/admin/portfolio": () => ({ json: pv({ checkup_state: { ready: false, reason: "paused", label: "AI check-up for education, not investment advice.",
      message: "Gemini is paused for 15 minutes because Google said the spend cap or quota is used up." } }) }) }));
    seed({ topics });
    renderApp("#/portfolio");
    expect(await screen.findByTestId("pf-check-why")).toHaveTextContent("Gemini is paused for 15 minutes");
    expect(screen.getByRole("button", { name: "Check my portfolio" })).toBeDisabled();
    expect(screen.getByTestId("pf-facts")).toBeInTheDocument();
  });

  it("AC-18.16: the Portfolio model box on the AI settings screen saves the model with the other settings", async () => {
    const ai: AdminAi = {
      backup_on: true, model: "gemini-3.5-flash-lite", daily_limit: 200, updated_at: null, key_set: true, key_hint: "a1B2", ready: true,
      not_ready_reason: "", paused_until: null, pause_reason: "", last_error: "", last_error_at: null, last_ok_at: null,
      today: { day: "2026-12-07", requests: 0, daily_limit: 200, input_tokens: 0, output_tokens: 0, thinking_tokens: 0, stories: 0 },
      studio: { configured: true, online: true, skipped_until: null }, saved_in_database: true, portfolio_on: true,
      portfolio_model: "gemini-3.5-flash-lite", portfolio_ready: true, portfolio_not_ready_reason: "",
    };
    const server = fakeServer(as("admin", {
      "GET /api/admin/ai": () => ({ json: ai }),
      "PUT /api/admin/ai": (b: any) => ({ json: { ...ai, ...b } }),
    }));
    seed({ topics });
    renderApp("#/admin/ai");
    const input = await screen.findByLabelText("Portfolio model");
    await userEvent.clear(input);
    await userEvent.type(input, "gemini-3.5-flash");
    await userEvent.click(screen.getByRole("button", { name: "Save portfolio model" }));
    await waitFor(() => expect(server.calls.find((c) => c.method === "PUT" && c.path === "/api/admin/ai")?.body).toEqual({
      backup_on: true, model: "gemini-3.5-flash-lite", daily_limit: 200, portfolio_on: true, portfolio_model: "gemini-3.5-flash",
    }));
  });

  it("AC-18.18: nothing of the portfolio is written to the device copy", async () => {
    fakeServer(as("admin"));
    seed({ topics });
    renderApp("#/portfolio");
    await screen.findByTestId("pf-summary");
    const stored = Object.keys(localStorage).map((k) => localStorage.getItem(k) ?? "").join("\n");
    expect(stored).not.toContain("Sample Shares Ltd");
    expect(stored).not.toContain("343100");
  });
});
