import { useCallback, useEffect, useState, type FormEvent } from "react";
import { api, ApiError } from "../api";
import { IconAlert, IconCheck } from "../components/Icons";
import { useMe } from "../me";
import type { AdminAi } from "../types";

/** Times on this screen are the founder's (Indian time). */
const when = (iso: string) =>
  new Date(iso).toLocaleString("en-IN", { day: "numeric", month: "short", hour: "numeric", minute: "2-digit", timeZone: "Asia/Kolkata" });

const n = (v: number) => v.toLocaleString("en-IN");

/** AC-15.10: the key is never shown; only whether it is set and its last four characters. */
export function keyLine(v: Pick<AdminAi, "key_set" | "key_hint">): string {
  if (!v.key_set) return "Not set: add GEMINI_API_KEY in Vercel";
  return v.key_hint ? `Set in Vercel, ends in …${v.key_hint}` : "Set in Vercel";
}

/** AC-15.11: one plain line saying whether Gemini can stand in right now, and if not, why. */
export function readyLine(v: AdminAi): string {
  if (v.ready) return "Ready: Gemini takes over whenever Studio AI doesn't answer.";
  switch (v.not_ready_reason) {
    case "no_key":
      return "Not ready: the Gemini key isn't set.";
    case "switched_off":
      return "Off: when Studio AI doesn't answer, readers get headline-only cards.";
    case "paused":
      return `Paused until ${v.paused_until ? when(v.paused_until) : "later"}: ${v.pause_reason || "Gemini refused more requests."}`;
    case "daily_limit":
      return `Today's limit of ${n(v.daily_limit)} requests is used up. Gemini is back tomorrow (Indian time).`;
    case "settings_unreadable":
      return "Not used right now: the settings can't be read, so the daily limit couldn't be kept.";
    default:
      return "Not ready.";
  }
}

function studioLine(v: AdminAi): string {
  if (!v.studio.configured) return "Not set up for Distill (no AI_ENDPOINTS).";
  if (v.studio.skipped_until) return `Not answering. Distill tries it again after ${when(v.studio.skipped_until)}.`;
  return v.studio.online ? "Answering now. It makes every card while it answers." : "Not answering right now.";
}

/** AC-16.5: one test every 10 seconds per button. */
export const TEST_COOLDOWN_SECONDS = 10;

/** US-16 (added CR-0014): a "Test connection" button and its result (OK and how long, or why not). */
function TestConnection({ target, name, hint, onTested }: { target: "studio" | "gemini"; name: string; hint?: string; onTested?: () => void }) {
  const [running, setRunning] = useState(false);
  const [result, setResult] = useState<{ ok: boolean; text: string } | null>(null);
  const [wait, setWait] = useState(0);

  useEffect(() => {
    if (wait <= 0) return;
    const t = setTimeout(() => setWait((w) => w - 1), 1000);
    return () => clearTimeout(t);
  }, [wait]);

  const run = async () => {
    setRunning(true);
    setResult(null);
    try {
      const r = await api.testAi(target);
      setResult({ ok: r.ok, text: r.message });
      setWait(TEST_COOLDOWN_SECONDS);
      onTested?.();
    } catch (e) {
      const err = e as ApiError;
      setResult({ ok: false, text: err.message || "The test couldn't run right now. Try again in a moment." });
      if (err.status === 429) setWait(Number(/in (\d+) s/.exec(err.message)?.[1] ?? TEST_COOLDOWN_SECONDS));
    } finally {
      setRunning(false);
    }
  };

  const label = running ? "Testing…" : wait > 0 ? `Test again in ${wait} s` : "Test connection";
  return (
    <>
      <div className="ai-test">
        <button type="button" className="btn" disabled={running || wait > 0} aria-label={`${label}: ${name}`} onClick={() => void run()}>
          {label}
        </button>
        {hint && <span className="small muted">{hint}</span>}
      </div>
      {result && (
        <p className={`ai-test-result ${result.ok ? "ok" : "bad"}`} role="status" data-testid={`test-${target}`}>
          {result.ok ? <IconCheck width={16} height={16} aria-hidden="true" /> : <IconAlert width={16} height={16} aria-hidden="true" />}
          <span>{result.text}</span>
        </p>
      )}
    </>
  );
}

/** US-15 (added CR-0013): the admin's AI settings, next to News sources. */
export function AdminAI() {
  const me = useMe();
  const [data, setData] = useState<AdminAi | null>(null);
  const [draft, setDraft] = useState<{ model: string; limit: string; pmodel: string } | null>(null);
  const [pError, setPError] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [formError, setFormError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [denied, setDenied] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const show = (v: AdminAi) => {
    setData(v);
    setDraft({ model: v.model, limit: String(v.daily_limit), pmodel: v.portfolio_model ?? v.model });
  };

  const load = useCallback(async () => {
    setError(null);
    try {
      show(await api.adminAi());
    } catch (e) {
      const err = e as ApiError;
      if (err.status === 401 || err.status === 403) setDenied(err.message);
      else setError(err.message || "The AI settings can't be loaded right now. Try again in a moment.");
    }
  }, []);

  useEffect(() => {
    if (me?.signedIn && me.role === "admin") void load();
  }, [me, load]);

  /** After a Gemini test: today's tokens again, keeping any unsaved model or limit in the form. */
  const refresh = useCallback(async () => {
    try {
      setData(await api.adminAi());
    } catch {
      /* keep what is shown */
    }
  }, []);

  const save = async (body: { backup_on: boolean; model: string; daily_limit: number; portfolio_on?: boolean; portfolio_model?: string }, done: string) => {
    setBusy(true);
    setFormError(null);
    setNotice(null);
    try {
      show(await api.setAdminAi(body));
      setNotice(done);
    } catch (e) {
      const err = e as ApiError;
      if (err.status === 401 || err.status === 403) setDenied(err.message);
      else setFormError(err.message || "The settings can't be saved right now. Nothing was changed; try again.");
    } finally {
      setBusy(false);
    }
  };

  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (!data || !draft) return;
    const limit = Number(draft.limit);
    if (!Number.isInteger(limit) || limit < 0 || limit > 5000) {
      setFormError("The daily limit is a whole number from 0 to 5,000 (0 keeps Gemini off).");
      return;
    }
    if (!/^[a-z0-9][a-z0-9.-]{2,63}$/.test(draft.model.trim())) {
      setFormError("Use the model's code from Google's docs, like gemini-3.5-flash-lite (letters, digits, dots and dashes).");
      return;
    }
    void save({ backup_on: data.backup_on, model: draft.model.trim(), daily_limit: limit }, "Saved. Every server uses it within half a minute.");
  };

  /** AC-18.16 (added CR-0016): the portfolio check-up's own model and switch. */
  const submitPortfolio = (e: FormEvent) => {
    e.preventDefault();
    if (!data || !draft) return;
    if (!/^[a-z0-9][a-z0-9.-]{2,63}$/.test(draft.pmodel.trim())) {
      setPError("Use the model's code from Google's docs, like gemini-3.5-flash-lite (letters, digits, dots and dashes).");
      return;
    }
    setPError(null);
    void save(
      { backup_on: data.backup_on, model: data.model, daily_limit: data.daily_limit, portfolio_on: data.portfolio_on ?? true, portfolio_model: draft.pmodel.trim() },
      "Saved. The next portfolio check-up uses it.",
    );
  };

  if (me === null) return <p className="muted" role="status">Loading…</p>;
  if (!me.signedIn || me.role !== "admin" || denied) {
    return (
      <section aria-labelledby="ai-title">
        <h1 id="ai-title" className="screen-title">AI settings</h1>
        <p className="note">{denied ?? "This screen is for the Distill admin. Sign in with the admin account to manage the AI settings."}</p>
      </section>
    );
  }

  return (
    <section aria-labelledby="ai-title" className="admin-ai">
      <h1 id="ai-title" className="screen-title">AI settings</h1>
      <p className="muted lede">
        Studio AI, your own server, always goes first. When it doesn't answer, Google Gemini can stand in so the feed keeps its summaries. Readers see no difference.
      </p>
      <p className="small"><a href="#/admin/sources">News sources</a> · <a href="#/settings">Settings</a></p>
      {error && <p className="note error" role="alert">{error} <button type="button" className="btn small-btn" onClick={() => void load()}>Try again</button></p>}
      {!data && !error && <p className="muted" role="status">Loading…</p>}
      {data && draft && (
        <>
          {!data.saved_in_database && (
            <p className="note"><IconAlert width={16} height={16} />No account database here: settings and counts last only until this server restarts.</p>
          )}
          <div className="ai-panel">
            <h2 className="settings-h">Studio AI</h2>
            <p className="small" data-testid="studio-line">{studioLine(data)}</p>
            <TestConnection target="studio" name="Studio AI" />
          </div>

          <div className="ai-panel">
            <h2 className="settings-h">Backup AI (Google Gemini)</h2>
            <label className="switch-row">
              <span className="switch-name">Use Gemini when Studio AI doesn't answer</span>
              <input
                type="checkbox" role="switch" className="switch" checked={data.backup_on} disabled={busy}
                onChange={() => void save({ backup_on: !data.backup_on, model: data.model, daily_limit: data.daily_limit }, data.backup_on ? "Backup AI switched off." : "Backup AI switched on.")}
              />
            </label>
            <p className={`small ${data.ready ? "muted" : "failing"}`} role="status" data-testid="ready-line">{readyLine(data)}</p>
            <dl className="ai-facts">
              <dt>Gemini key</dt>
              <dd data-testid="key-line">{keyLine(data)}</dd>
              {data.last_error && (
                <>
                  <dt>Last error</dt>
                  <dd className="failing">{data.last_error}{data.last_error_at && <> · {when(data.last_error_at)}</>}</dd>
                </>
              )}
              {data.last_ok_at && (
                <>
                  <dt>Last answer</dt>
                  <dd>{when(data.last_ok_at)}</dd>
                </>
              )}
            </dl>
            {!data.key_set && (
              <p className="small muted">In Vercel, open the distill project, Settings, Environment Variables, and add GEMINI_API_KEY for Production. The key is never shown here.</p>
            )}
            <TestConnection target="gemini" name="Backup AI (Google Gemini)" hint={`Tests the saved model, ${data.model}. Works even with the switch off; not counted in the daily limit.`} onTested={() => void refresh()} />
          </div>

          <form className="ai-panel ai-form" onSubmit={submit} aria-label="Gemini model and daily limit" noValidate>
            <div className="field">
              <label htmlFor="ai-model">Gemini model</label>
              <input id="ai-model" type="text" value={draft.model} maxLength={64} spellCheck={false} autoCapitalize="none"
                onChange={(e) => setDraft({ ...draft, model: e.target.value })} />
              <p className="small muted">The model's code from Google's docs. Default: gemini-3.5-flash-lite.</p>
            </div>
            <div className="field">
              <label htmlFor="ai-limit">Daily request limit</label>
              <input id="ai-limit" type="number" inputMode="numeric" min={0} max={5000} step={1} value={draft.limit}
                onChange={(e) => setDraft({ ...draft, limit: e.target.value })} />
              <p className="small muted">A refresh of up to 15 stories counts as one request. At the limit, readers get headline-only cards until tomorrow.</p>
            </div>
            {formError && <p className="note error" role="alert">{formError}</p>}
            <button type="submit" className="btn primary" disabled={busy}>{busy ? "Saving…" : "Save"}</button>
          </form>
          {notice && <p className="note" role="status">{notice}</p>}

          <form className="ai-panel ai-form" onSubmit={submitPortfolio} aria-label="Portfolio check-up" noValidate data-testid="portfolio-box">
            <h2 className="settings-h">Portfolio check-up (Google Gemini)</h2>
            <p className="small muted">My Portfolio's "Check my portfolio" button asks Gemini only (never Studio AI). It shares the key, the daily limit and the pause above.</p>
            <label className="switch-row">
              <span className="switch-name">Use Gemini for the portfolio check-up</span>
              <input
                type="checkbox" role="switch" className="switch" checked={data.portfolio_on ?? true} disabled={busy}
                onChange={() => void save({ backup_on: data.backup_on, model: data.model, daily_limit: data.daily_limit, portfolio_on: !(data.portfolio_on ?? true), portfolio_model: data.portfolio_model ?? data.model },
                  data.portfolio_on ?? true ? "Portfolio check-up switched off." : "Portfolio check-up switched on.")}
              />
            </label>
            <div className="field">
              <label htmlFor="ai-pmodel">Portfolio model</label>
              <input id="ai-pmodel" type="text" value={draft.pmodel} maxLength={64} spellCheck={false} autoCapitalize="none"
                onChange={(e) => setDraft({ ...draft, pmodel: e.target.value })} />
              <p className="small muted">The model's code from Google's docs. Default: gemini-3.5-flash-lite. A check-up is one request.</p>
            </div>
            {pError && <p className="note error" role="alert">{pError}</p>}
            <button type="submit" className="btn primary" disabled={busy}>{busy ? "Saving…" : "Save portfolio model"}</button>
          </form>

          <div className="ai-panel">
            <h2 className="settings-h">Today (Indian time)</h2>
            <dl className="ai-facts" data-testid="today">
              <dt>Gemini requests</dt>
              <dd>{n(data.today.requests)} of {n(data.today.daily_limit)}</dd>
              <dt>Stories summarised by Gemini</dt>
              <dd>{n(data.today.stories)}</dd>
              <dt>Tokens</dt>
              <dd>{n(data.today.input_tokens)} in · {n(data.today.output_tokens)} out · {n(data.today.thinking_tokens)} thinking</dd>
            </dl>
            <p className="small muted">Gemini is paused for 15 minutes if Google says the project's spend cap or quota is used up.</p>
          </div>
        </>
      )}
    </section>
  );
}
