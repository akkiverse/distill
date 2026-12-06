/**
 * AC-17.3 (CR-0015): when the Studio Accounts session runs out while Distill is open, take the reader to sign-in once,
 * quietly, and bring them back to the screen they were on. Nothing on the device is lost: the device copy keeps any
 * change that hadn't synced yet, and it syncs after sign-in.
 */
const BACK_KEY = "distill.back";
const GUARD_KEY = "distill.signin.at";
/** Never send the reader to sign-in twice within this long (no loops if something else is wrong). */
export const SIGNIN_GUARD_MS = 60_000;

let signedInThisVisit = false;
let leaving = false;

/** /auth/me said this person is signed in: a later "sign in" answer means their session ran out. */
export function noteSignedIn(signedIn: boolean): void {
  if (signedIn) signedInThisVisit = true;
}

/** Tests only. */
export function resetSessionForTests(): void {
  signedInThisVisit = false;
  leaving = false;
}

function storage(): Storage | null {
  try {
    return window.sessionStorage;
  } catch {
    return null;
  }
}

/**
 * Called when an API answer says "signin_required". Only someone who was signed in earlier in this visit is sent to
 * sign-in (so an app with sign-in switched off never loops), only once a minute, and only when /auth/me confirms it.
 * Returns true when the page is on its way to sign-in.
 */
export async function sessionEnded(reload: () => void = () => window.location.reload()): Promise<boolean> {
  if (!signedInThisVisit || leaving) return false;
  try {
    const r = await fetch("/auth/me", { credentials: "same-origin", cache: "no-store" });
    const j = await r.json();
    if (j?.signed_in) return false;
  } catch {
    return false; // offline: say nothing, the next request tries again
  }
  const s = storage();
  const last = Number(s?.getItem(GUARD_KEY) ?? 0);
  if (Date.now() - last < SIGNIN_GUARD_MS) return false;
  s?.setItem(GUARD_KEY, String(Date.now()));
  if (window.location.hash) s?.setItem(BACK_KEY, window.location.hash);
  leaving = true;
  reload(); // the page request goes through sign-in and comes back to Distill's address
  return true;
}

/** After sign-in Distill opens at its address; put the reader back on the screen they were on. */
export function restoreAfterSignIn(): void {
  const s = storage();
  const back = s?.getItem(BACK_KEY);
  if (!back) return;
  s?.removeItem(BACK_KEY);
  if (!window.location.hash || window.location.hash === "#/") window.location.hash = back;
}
