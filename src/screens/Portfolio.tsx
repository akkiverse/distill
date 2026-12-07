import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";
import { api, ApiError } from "../api";
import { IconAlert, IconCheck } from "../components/Icons";
import { useMe } from "../me";
import type { CheckPoint, Goals, ManualEntry, ManualKind, PortfolioLine, PortfolioShare, PortfolioView } from "../types";

/** US-18 (added CR-0016): My Portfolio, for the Distill admin only. Nothing on this screen is kept on the device. */

const inr0 = new Intl.NumberFormat("en-IN", { maximumFractionDigits: 0 });
export const rupees = (v: number) => `₹${inr0.format(Math.round(v))}`;
const signed = (v: number) => `${v >= 0 ? "+" : "−"}${rupees(Math.abs(v))}`;
const pctText = (v: number | null | undefined) => (v === null || v === undefined ? "–" : `${v.toLocaleString("en-IN", { maximumFractionDigits: 1 })}%`);
const units = (v: number | null) => (v === null ? "" : v.toLocaleString("en-IN", { maximumFractionDigits: 3 }));

/** Dates on this page: "24 Nov 2026" (Indian style). */
export function dayText(d: string | null): string {
  if (!d) return "date unknown";
  const dt = new Date(`${d.slice(0, 10)}T00:00:00Z`);
  if (Number.isNaN(dt.getTime())) return d;
  return dt.toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });
}
const whenText = (iso: string) =>
  new Date(iso).toLocaleString("en-IN", { day: "numeric", month: "short", year: "numeric", hour: "numeric", minute: "2-digit", timeZone: "Asia/Kolkata" });

/** AC-18.10: every value says where it comes from and its date; old ones say so. */
export function valueNote(x: Pick<PortfolioLine, "value_from" | "value_date" | "old">): string {
  const from = { market: "Market price", nav: "Fund NAV (AMFI)", statement: "Statement value", manual: "As entered" }[x.value_from];
  return `${from}, ${dayText(x.value_date)}${x.old ? " · old" : ""}`;
}

const MANUAL_KINDS: { kind: ManualKind; name: string }[] = [
  { kind: "epf", name: "EPF" },
  { kind: "nps", name: "NPS (not in my statement)" },
  { kind: "fd", name: "Fixed deposit" },
  { kind: "ppf", name: "PPF" },
  { kind: "gold", name: "Gold" },
  { kind: "cash", name: "Cash or savings account" },
];
const KIND_NAME = Object.fromEntries(MANUAL_KINDS.map((k) => [k.kind, k.name])) as Record<ManualKind, string>;
const MIX_COLORS = ["var(--teal)", "var(--cyan)", "var(--gold)", "var(--up)", "var(--amber)", "var(--muted)"];

function Mix({ title, items, testId }: { title: string; items: PortfolioShare[]; testId: string }) {
  if (!items.length) return null;
  return (
    <div className="pf-mix" data-testid={testId}>
      <h3 className="pf-h3">{title}</h3>
      <div className="pf-bar" role="img" aria-label={`${title}: ${items.map((s) => `${s.name} ${pctText(s.pct)}`).join(", ")}`}>
        {items.map((s, i) => (
          <span key={s.name} style={{ width: `${Math.max(s.pct, 0.5)}%`, background: MIX_COLORS[i % MIX_COLORS.length] }} />
        ))}
      </div>
      <ul className="pf-legend">
        {items.map((s, i) => (
          <li key={s.name}>
            <i style={{ background: MIX_COLORS[i % MIX_COLORS.length] }} aria-hidden="true" />
            <span>{s.name}</span>
            <b>{pctText(s.pct)}</b>
            <span className="muted small">{rupees(s.value)}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

function Points({ title, items, testId }: { title: string; items: CheckPoint[]; testId: string }) {
  return (
    <div className="pf-points" data-testid={testId}>
      <h3 className="pf-h3">{title}</h3>
      {items.length === 0 ? (
        <p className="small muted">Nothing here this time.</p>
      ) : (
        <ul>
          {items.map((p, i) => (
            <li key={i}>
              {p.text} <span className="small muted">(based on {p.number})</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

const emptyManual = (): Omit<ManualEntry, "id"> => ({
  kind: "epf", label: "", value: 0, as_of: new Date().toISOString().slice(0, 10), invested: null, my_monthly: null, employer_monthly: null,
});
const numOrNull = (s: string) => (s.trim() === "" ? null : Number(s));

function ManualForm({ start, onSave, onCancel, busy }: {
  start: Omit<ManualEntry, "id">; onSave: (e: Omit<ManualEntry, "id">) => void; onCancel?: () => void; busy: boolean;
}) {
  const [d, setD] = useState({
    kind: start.kind, label: start.label, value: start.value ? String(start.value) : "", as_of: start.as_of,
    invested: start.invested === null ? "" : String(start.invested), my: start.my_monthly === null ? "" : String(start.my_monthly),
    employer: start.employer_monthly === null ? "" : String(start.employer_monthly),
  });
  const [err, setErr] = useState<string | null>(null);
  const id = useRef(`m${Math.random().toString(36).slice(2, 8)}`).current;
  const submit = (e: FormEvent) => {
    e.preventDefault();
    const value = Number(d.value);
    if (d.value.trim() === "" || !Number.isFinite(value) || value < 0) return setErr("Enter the value in rupees (0 or more).");
    if (!/^\d{4}-\d{2}-\d{2}$/.test(d.as_of)) return setErr("Enter the date the value is from.");
    const nums = [numOrNull(d.invested), numOrNull(d.my), numOrNull(d.employer)];
    if (nums.some((n) => n !== null && (!Number.isFinite(n) || n < 0))) return setErr("Amounts are rupees, 0 or more.");
    setErr(null);
    onSave({
      kind: d.kind, label: d.label.trim(), value, as_of: d.as_of, invested: nums[0],
      my_monthly: d.kind === "epf" ? nums[1] : null, employer_monthly: d.kind === "epf" ? nums[2] : null,
    });
  };
  return (
    <form className="pf-form" onSubmit={submit} noValidate aria-label={onCancel ? "Edit entry" : "Add an entry"}>
      <div className="pf-grid">
        <div className="field">
          <label htmlFor={`${id}-kind`}>What</label>
          <select id={`${id}-kind`} value={d.kind} onChange={(e) => setD({ ...d, kind: e.target.value as ManualKind })}>
            {MANUAL_KINDS.map((k) => <option key={k.kind} value={k.kind}>{k.name}</option>)}
          </select>
        </div>
        <div className="field">
          <label htmlFor={`${id}-label`}>Name (optional)</label>
          <input id={`${id}-label`} type="text" maxLength={60} value={d.label} onChange={(e) => setD({ ...d, label: e.target.value })} />
        </div>
        <div className="field">
          <label htmlFor={`${id}-value`}>{d.kind === "epf" ? "Balance (₹)" : "Value today (₹)"}</label>
          <input id={`${id}-value`} type="number" inputMode="decimal" min={0} value={d.value} onChange={(e) => setD({ ...d, value: e.target.value })} />
        </div>
        <div className="field">
          <label htmlFor={`${id}-date`}>As of</label>
          <input id={`${id}-date`} type="date" value={d.as_of} onChange={(e) => setD({ ...d, as_of: e.target.value })} />
        </div>
        {d.kind === "epf" ? (
          <>
            <div className="field">
              <label htmlFor={`${id}-my`}>My monthly contribution (₹)</label>
              <input id={`${id}-my`} type="number" inputMode="decimal" min={0} value={d.my} onChange={(e) => setD({ ...d, my: e.target.value })} />
            </div>
            <div className="field">
              <label htmlFor={`${id}-emp`}>Employer's monthly contribution (₹)</label>
              <input id={`${id}-emp`} type="number" inputMode="decimal" min={0} value={d.employer} onChange={(e) => setD({ ...d, employer: e.target.value })} />
            </div>
          </>
        ) : (
          <div className="field">
            <label htmlFor={`${id}-inv`}>Amount put in (₹, optional)</label>
            <input id={`${id}-inv`} type="number" inputMode="decimal" min={0} value={d.invested} onChange={(e) => setD({ ...d, invested: e.target.value })} />
          </div>
        )}
      </div>
      {err && <p className="note error" role="alert">{err}</p>}
      <div className="pf-actions">
        <button type="submit" className="btn primary" disabled={busy}>{onCancel ? "Save" : "Add"}</button>
        {onCancel && <button type="button" className="btn" onClick={onCancel}>Cancel</button>}
      </div>
    </form>
  );
}

function GoalsForm({ goals, onSave, busy }: { goals: Goals; onSave: (g: Goals) => void; busy: boolean }) {
  const [d, setD] = useState({
    age: goals.age === null ? "" : String(goals.age), years: goals.years_to_goal === null ? "" : String(goals.years_to_goal),
    risk: goals.risk ?? "", exp: goals.monthly_expenses === null ? "" : String(goals.monthly_expenses),
  });
  const [err, setErr] = useState<string | null>(null);
  const submit = (e: FormEvent) => {
    e.preventDefault();
    const age = numOrNull(d.age);
    const years = numOrNull(d.years);
    const exp = numOrNull(d.exp);
    if (age !== null && (!Number.isInteger(age) || age < 18 || age > 100)) return setErr("Age is a whole number from 18 to 100.");
    if (years !== null && (!Number.isInteger(years) || years < 0 || years > 60)) return setErr("Years to goal is a whole number from 0 to 60.");
    if (exp !== null && (!Number.isFinite(exp) || exp < 0)) return setErr("Monthly expenses are rupees, 0 or more.");
    setErr(null);
    onSave({ age, years_to_goal: years, risk: (d.risk || null) as Goals["risk"], monthly_expenses: exp });
  };
  return (
    <form className="pf-form" onSubmit={submit} noValidate aria-label="Goal settings">
      <div className="pf-grid">
        <div className="field">
          <label htmlFor="g-age">Age</label>
          <input id="g-age" type="number" inputMode="numeric" min={18} max={100} value={d.age} onChange={(e) => setD({ ...d, age: e.target.value })} />
        </div>
        <div className="field">
          <label htmlFor="g-years">Years to goal</label>
          <input id="g-years" type="number" inputMode="numeric" min={0} max={60} value={d.years} onChange={(e) => setD({ ...d, years: e.target.value })} />
        </div>
        <div className="field">
          <label htmlFor="g-risk">Risk comfort</label>
          <select id="g-risk" value={d.risk} onChange={(e) => setD({ ...d, risk: e.target.value })}>
            <option value="">Not set</option>
            <option value="low">Low</option>
            <option value="medium">Medium</option>
            <option value="high">High</option>
          </select>
        </div>
        <div className="field">
          <label htmlFor="g-exp">Monthly expenses (₹)</label>
          <input id="g-exp" type="number" inputMode="decimal" min={0} value={d.exp} onChange={(e) => setD({ ...d, exp: e.target.value })} />
        </div>
      </div>
      {err && <p className="note error" role="alert">{err}</p>}
      <button type="submit" className="btn primary" disabled={busy}>Save goal settings</button>
    </form>
  );
}

export function Portfolio() {
  const me = useMe();
  const [v, setV] = useState<PortfolioView | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [denied, setDenied] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [uploadErr, setUploadErr] = useState<string | null>(null);
  const [password, setPassword] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [editing, setEditing] = useState<string | null>(null);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [checkErr, setCheckErr] = useState<string | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);

  const fail = (e: unknown, fallback: string, set: (s: string) => void = setError) => {
    const err = e as ApiError;
    if (err.status === 401 || err.status === 403) setDenied(err.message);
    else set(err.message || fallback);
  };

  const load = useCallback(async () => {
    setError(null);
    try {
      setV(await api.portfolio());
    } catch (e) {
      fail(e, "Your portfolio can't be loaded right now. Try again in a moment.");
    }
  }, []);

  useEffect(() => {
    if (me?.signedIn && me.role === "admin") void load();
  }, [me, load]);

  const act = async (what: string, run: () => Promise<PortfolioView>, done?: string) => {
    setBusy(what);
    setNotice(null);
    setError(null);
    try {
      const next = await run();
      setV(next);
      if (done) setNotice(done);
      return next;
    } catch (e) {
      fail(e, "That didn't work right now. Nothing was changed; try again.");
      return null;
    } finally {
      setBusy(null);
    }
  };

  const runCheck = async () => {
    setCheckErr(null);
    setBusy("check");
    try {
      const next = await api.checkPortfolio();
      setV(next);
      // Not ready: the page's own note says why. Ready but no new check-up: say why here.
      if (next.checkup_state.ready && next.checkup_state.reason) setCheckErr(next.checkup_state.message);
    } catch (e) {
      fail(e, "The check-up couldn't run right now. Try again in a minute.", setCheckErr);
    } finally {
      setBusy(null);
    }
  };

  const upload = async (e: FormEvent) => {
    e.preventDefault();
    setUploadErr(null);
    if (!file) return setUploadErr("Choose the statement PDF first.");
    if (file.size > 4 * 1024 * 1024) return setUploadErr("The file is larger than 4 MB. Upload the statement PDF as it came.");
    setBusy("upload");
    setNotice(null);
    try {
      const next = await api.uploadStatement(file, password);
      setV(next);
      setPassword(""); // AC-18.2: the password isn't kept anywhere, not even in the form
      setFile(null);
      if (fileRef.current) fileRef.current.value = "";
      setNotice(`Statement of ${dayText(next.statement_date)} read.`);
      // AC-18.15: a new statement gets a new check-up when the AI can run
      if (next.checkup_state.ready) await runCheck();
    } catch (e2) {
      setPassword("");
      fail(e2, "The statement couldn't be read. Nothing was changed.", setUploadErr);
    } finally {
      setBusy((b) => (b === "upload" ? null : b));
    }
  };

  const deleteAll = async () => {
    setBusy("delete");
    try {
      await api.deletePortfolio();
      setConfirmDelete(false);
      setNotice("All your portfolio data was deleted.");
      await load();
    } catch (e) {
      fail(e, "It couldn't be deleted right now. Try again.");
    } finally {
      setBusy(null);
    }
  };

  if (me === null) return <p className="muted" role="status">Loading…</p>;
  if (!me.signedIn || me.role !== "admin" || denied) {
    return (
      <section aria-labelledby="pf-title">
        <h1 id="pf-title" className="screen-title">My Portfolio</h1>
        <p className="note">{denied ?? "This page is only for the Distill admin."}</p>
      </section>
    );
  }

  const t = v?.totals;
  return (
    <section aria-labelledby="pf-title" className="portfolio">
      <h1 id="pf-title" className="screen-title">My Portfolio</h1>
      <p className="muted lede">Your shares, funds, NPS, EPF and savings on one private page. Only you can see it.</p>
      {error && <p className="note error" role="alert">{error} <button type="button" className="btn small-btn" onClick={() => void load()}>Try again</button></p>}
      {!v && !error && <p className="muted" role="status">Loading your portfolio…</p>}
      {notice && <p className="note" role="status"><IconCheck width={16} height={16} />{notice}</p>}
      {v && (
        <>
          {!v.saved_in_database && (
            <p className="note warn"><IconAlert width={16} height={16} />No account database here: what you add lasts only until this server restarts.</p>
          )}
          {v.notes.map((n) => <p key={n} className="note amber" role="status"><IconAlert width={16} height={16} />{n}</p>)}

          {!v.has_data ? (
            <div className="ai-panel pf-empty">
              <h2 className="settings-h">Start with your statement</h2>
              <p>Upload the Consolidated Account Statement (CAS) PDF that NSDL or CDSL emails you each month. It lists your shares from every broker, your mutual funds and, once you've given consent at your CRA, your NPS. Then add EPF and anything else by hand.</p>
            </div>
          ) : (
            t && (
              <div className="ai-panel pf-summary" data-testid="pf-summary">
                <p className="pf-total-label muted small">Total value</p>
                <p className="pf-total">{rupees(t.value)}</p>
                {t.with_cost > 0 ? (
                  <p className="pf-gain">
                    Invested {rupees(t.invested)} → today {rupees(t.invested_value)}{" "}
                    <b className={t.gain !== null && t.gain < 0 ? "down" : "up"}>{t.gain !== null ? signed(t.gain) : "–"} ({pctText(t.gain_pct)})</b>
                    <span className="small muted"> · cost known for {t.with_cost} of {t.lines} holdings</span>
                  </p>
                ) : (
                  <p className="small muted">The statement gives no costs for these holdings, so gain can't be worked out.</p>
                )}
                {v.statement_date && <p className="small muted">Statement ({v.statement_kind || "CAS"}) of {dayText(v.statement_date)}</p>}
              </div>
            )
          )}

          {v.has_data && (
            <div className="ai-panel">
              <h2 className="settings-h">Mix</h2>
              <Mix title="By asset" items={v.by_asset} testId="mix-asset" />
              <Mix title="By source" items={v.by_source} testId="mix-source" />
            </div>
          )}

          {v.has_data && (
            <div className="ai-panel" data-testid="pf-facts">
              <h2 className="settings-h">Facts</h2>
              <p className="small muted">Worked out by Distill from your numbers, not by AI.</p>
              <dl className="ai-facts">
                <dt>Top {v.facts.top.length} holdings</dt>
                <dd>{pctText(v.facts.top_pct)} of everything</dd>
                <dt>Single stocks above 10%</dt>
                <dd>{v.facts.big_stocks.length ? v.facts.big_stocks.map((s) => `${s.name} (${pctText(s.pct)})`).join(", ") : "None"}</dd>
                <dt>Fund plans</dt>
                <dd>
                  {v.facts.plans.direct_count} direct · {v.facts.plans.regular_count} regular
                  {v.facts.plans.regular_count > 0 && <> ({rupees(v.facts.plans.regular_value)}, {pctText(v.facts.plans.regular_pct_of_funds)} of fund value)</>}
                </dd>
                <dt>Funds per category</dt>
                <dd>{v.facts.categories.length ? v.facts.categories.map((c) => `${c.category} ${c.count}`).join(" · ") : "No funds"}</dd>
                <dt>Emergency fund</dt>
                <dd data-testid="pf-emergency">{v.facts.emergency.months !== null ? `${v.facts.emergency.months.toLocaleString("en-IN")} months` : "–"} <span className="small muted">{v.facts.emergency.note}</span></dd>
              </dl>
              <details className="pf-top">
                <summary>Top {v.facts.top.length} holdings</summary>
                <ol>
                  {v.facts.top.map((s) => <li key={s.name}>{s.name} <span className="muted small">{rupees(s.value)} · {pctText(s.pct)}</span></li>)}
                </ol>
              </details>
            </div>
          )}

          <div className="ai-panel pf-check" data-testid="pf-check">
            <h2 className="settings-h">AI check-up</h2>
            <p><span className="small pf-label">{v.checkup_state.label}</span></p>
            {v.checkup_stale && v.checkup && <p className="note amber" role="status"><IconAlert width={16} height={16} />This check-up is from before your latest statement.</p>}
            {!v.checkup_state.ready && v.checkup_state.reason !== "no_data" && (
              <p className="note" role="status" data-testid="pf-check-why"><IconAlert width={16} height={16} />{v.checkup_state.message} The facts above are still up to date.</p>
            )}
            {checkErr && v.checkup_state.ready && <p className="note error" role="alert">{checkErr}</p>}
            <button type="button" className="btn primary" disabled={!v.checkup_state.ready || busy !== null} onClick={() => void runCheck()}>
              {busy === "check" ? "Checking…" : "Check my portfolio"}
            </button>
            {v.checkup && (
              <div className="pf-checkup">
                <p className="small muted">Checked {whenText(v.checkup.at)}{v.checkup.model ? ` with ${v.checkup.model}` : ""}. Only your numbers and goal settings were sent, never names or account details.</p>
                <Points title="What looks right" items={v.checkup.right} testId="pf-right" />
                <Points title="What needs attention" items={v.checkup.attention} testId="pf-attention" />
                <Points title="Suggestions to consider" items={v.checkup.suggestions} testId="pf-suggestions" />
              </div>
            )}
          </div>

          {v.groups.map((g) => (
            <div className="ai-panel pf-group" key={g.id} data-testid={`pf-group-${g.id}`}>
              <h2 className="settings-h">{g.name} <span className="muted small">{rupees(g.value)}</span></h2>
              <ul className="pf-lines">
                {g.lines.map((x) => (
                  <li key={x.id}>
                    <div className="pf-line-main">
                      <span className="pf-name">{x.name}</span>
                      <b>{rupees(x.value)}</b>
                    </div>
                    <div className="pf-line-sub small muted">
                      <span>{x.source}{x.units ? ` · ${units(x.units)} units` : ""}{x.plan ? ` · ${x.plan}` : ""}{x.category ? ` · ${x.category}` : ""}</span>
                      <span className={x.old ? "pf-old" : ""}>{valueNote(x)}</span>
                    </div>
                  </li>
                ))}
              </ul>
            </div>
          ))}

          <div className="ai-panel">
            <h2 className="settings-h">Statement (CAS)</h2>
            {v.statement_date ? (
              <p className="small">Kept: {v.statement_kind || "CAS"} statement of {dayText(v.statement_date)}{v.uploaded_at ? `, uploaded ${whenText(v.uploaded_at)}` : ""}. A newer one replaces it.</p>
            ) : (
              <p className="small muted">No statement yet.</p>
            )}
            <form className="pf-form" onSubmit={upload} noValidate aria-label="Upload a statement">
              <div className="pf-grid">
                <div className="field">
                  <label htmlFor="cas-file">Statement PDF (up to 4 MB)</label>
                  <input id="cas-file" ref={fileRef} type="file" accept="application/pdf,.pdf" onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
                </div>
                <div className="field">
                  <label htmlFor="cas-pw">Its password</label>
                  <input id="cas-pw" type="password" autoComplete="off" value={password} onChange={(e) => setPassword(e.target.value)} />
                  <p className="small muted">Read once to open the PDF, then forgotten. Neither the PDF nor the password is kept.</p>
                </div>
              </div>
              {uploadErr && <p className="note error" role="alert">{uploadErr}</p>}
              <button type="submit" className="btn primary" disabled={busy !== null}>{busy === "upload" ? "Reading…" : "Upload statement"}</button>
            </form>
            {v.changes.length > 0 && (
              <div className="pf-changes" data-testid="pf-changes">
                <h3 className="pf-h3">What changed since the last statement</h3>
                <ul>
                  {v.changes.map((c, i) => (
                    <li key={i}>
                      {c.change === "added" ? "Added" : c.change === "removed" ? "Removed" : "Units changed"}: {c.name}
                      {c.change === "units_changed" && <span className="muted"> ({units(c.units_before)} → {units(c.units_after)})</span>}
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>

          <div className="ai-panel">
            <h2 className="settings-h">Added by hand</h2>
            <p className="small muted">EPF, NPS that isn't in your statement, FDs, PPF, gold and cash.</p>
            {v.manual.length > 0 && (
              <ul className="pf-lines" data-testid="pf-manual">
                {v.manual.map((m) => (
                  <li key={m.id}>
                    {editing === m.id ? (
                      <ManualForm start={m} busy={busy !== null} onCancel={() => setEditing(null)}
                        onSave={(e) => void act("manual", () => api.editManual(m.id, e), "Saved.").then((r) => r && setEditing(null))} />
                    ) : (
                      <>
                        <div className="pf-line-main">
                          <span className="pf-name">{m.label || KIND_NAME[m.kind]}</span>
                          <b>{rupees(m.value)}</b>
                        </div>
                        <div className="pf-line-sub small muted">
                          <span>As of {dayText(m.as_of)}{m.kind === "epf" && (m.my_monthly || m.employer_monthly) ? ` · monthly: you ${rupees(m.my_monthly ?? 0)}, employer ${rupees(m.employer_monthly ?? 0)}` : ""}</span>
                          <span className="pf-actions">
                            <button type="button" className="btn small-btn" onClick={() => setEditing(m.id)} aria-label={`Edit ${m.label || KIND_NAME[m.kind]}`}>Edit</button>
                            <button type="button" className="btn small-btn" disabled={busy !== null} onClick={() => void act("manual", () => api.deleteManual(m.id), "Deleted.")}
                              aria-label={`Delete ${m.label || KIND_NAME[m.kind]}`}>Delete</button>
                          </span>
                        </div>
                      </>
                    )}
                  </li>
                ))}
              </ul>
            )}
            <ManualForm key={v.manual.length} start={emptyManual()} busy={busy !== null} onSave={(e) => void act("manual", () => api.addManual(e), "Added.")} />
          </div>

          <div className="ai-panel">
            <h2 className="settings-h">Goal settings</h2>
            <p className="small muted">Used for the emergency fund and sent with the numbers to the AI check-up.</p>
            <GoalsForm key={JSON.stringify(v.goals)} goals={v.goals} busy={busy !== null} onSave={(g) => void act("goals", () => api.setGoals(g), "Goal settings saved.")} />
          </div>

          <div className="ai-panel">
            <h2 className="settings-h">Delete</h2>
            {!confirmDelete ? (
              <button type="button" className="btn" onClick={() => setConfirmDelete(true)}>Delete all my portfolio data</button>
            ) : (
              <div className="confirm" role="alertdialog" aria-labelledby="pf-del-q">
                <p id="pf-del-q">Delete every holding, entry, goal setting and check-up? This can't be undone.</p>
                <div className="pf-actions">
                  <button type="button" className="btn danger" disabled={busy !== null} onClick={() => void deleteAll()}>Yes, delete everything</button>
                  <button type="button" className="btn" onClick={() => setConfirmDelete(false)}>Cancel</button>
                </div>
              </div>
            )}
          </div>
        </>
      )}
    </section>
  );
}
