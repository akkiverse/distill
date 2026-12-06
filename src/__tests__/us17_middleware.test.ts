// @vitest-environment node
import { exportJWK, generateKeyPair, SignJWT } from "jose";
import { afterEach, beforeAll, describe, expect, it, vi } from "vitest";
import middleware, { _useKeysForTests, HUB_KEYS, verifySession } from "../../middleware.js";

const HUB = "https://idea-studio-akkiverse.vercel.app";
const APP_URL = "https://distill-akkiverse.vercel.app";
type Key = Awaited<ReturnType<typeof generateKeyPair>>["privateKey"];
let key: Key;
let otherKey: Key;
let remote: ReturnType<typeof vi.fn>;

async function token(over: { kid?: string; exp?: number; signWith?: Key } = {}) {
  const now = Math.floor(Date.now() / 1000);
  return new SignJWT({ name: "Akki", email: "a@example.com", role: "admin" })
    .setProtectedHeader({ alg: "EdDSA", kid: over.kid ?? "test-key" })
    .setIssuer(HUB).setAudience("distill").setSubject("u_1").setIssuedAt(now - 60)
    .setExpirationTime(over.exp ?? now + 3600)
    .sign(over.signWith ?? key);
}

const req = (path: string, session?: string) =>
  new Request(APP_URL + path, { headers: session ? { cookie: `studio_session=${encodeURIComponent(session)}` } : {} });
const passes = (r: Response) => r.headers.get("x-middleware-next") === "1";

/** The hub: counts every call; answers sign-in "on". */
function hub(answer: () => Response | Promise<Response> = () => Response.json({ signin_required: true })) {
  const calls: string[] = [];
  vi.stubGlobal("fetch", vi.fn(async (input: RequestInfo | URL) => {
    calls.push(String(input));
    return answer();
  }));
  return calls;
}

beforeAll(async () => {
  const pair = await generateKeyPair("EdDSA", { crv: "Ed25519" });
  key = pair.privateKey;
  otherKey = (await generateKeyPair("EdDSA", { crv: "Ed25519" })).privateKey;
  const jwk = { ...(await exportJWK(pair.publicKey)), kid: "test-key", alg: "EdDSA", use: "sig" };
  remote = vi.fn(async () => {
    throw new Error("the hub's key list isn't reachable");
  });
  _useKeysForTests({ keys: [jwk] }, remote);
});

afterEach(() => {
  vi.unstubAllGlobals();
  remote.mockClear();
});

describe("US-17: sign-in checks that don't wait on the hub (CR-0015)", () => {
  it("AC-17.1: a signed-in request goes straight through, with no call to the hub at all", async () => {
    const calls = hub();
    const r = await middleware(req("/", await token()));
    expect(passes(r)).toBe(true);
    expect(calls).toEqual([]);
    expect(remote).not.toHaveBeenCalled();
  });

  it("AC-17.1: the app's own files (/assets/) load without any sign-in check", async () => {
    const calls = hub();
    for (const path of ["/assets/index-abc123.js", "/assets/index-abc123.css", "/assets/sora-latin-600-normal.woff2", "/apple-touch-icon-precomposed.png"]) {
      expect(passes(await middleware(req(path)))).toBe(true);
    }
    expect(calls).toEqual([]);
  });

  it("AC-17.2: a valid session is accepted even when the hub can't be reached", async () => {
    hub(() => {
      throw new Error("hub down");
    });
    expect(passes(await middleware(req("/api/me/state", await token())))).toBe(true);
    const me = await (await middleware(req("/auth/me", await token()))).json();
    expect(me).toEqual({ signed_in: true, user: { id: "u_1", name: "Akki", email: "a@example.com", role: "admin" } });
  });

  it("AC-17.1: without a valid session, the sign-in switch is asked and the person is sent to sign in, as before", async () => {
    const calls = hub();
    const expired = await token({ exp: Math.floor(Date.now() / 1000) - 10 });
    const page = await middleware(req("/", expired));
    expect(page.status).toBe(302);
    expect(page.headers.get("location")).toMatch(new RegExp("^" + HUB + "/auth/login\\?app=distill"));
    const api = await middleware(req("/api/feed/refresh"));
    expect(api.status).toBe(401);
    expect((await api.json()).error.code).toBe("signin_required");
    expect(calls.some((c) => c.endsWith("/api/auth/apps/distill"))).toBe(true);
  });

  it("AC-17.2: a forged or other-app token is refused; a key the app doesn't know is looked up on the hub", async () => {
    hub();
    expect(await verifySession(await token({ signWith: otherKey }))).toBeNull(); // right key id, wrong signature
    expect(remote).not.toHaveBeenCalled();
    expect(await verifySession(await token({ kid: "rotated-key" }))).toBeNull(); // unknown id: the hub's list (down here)
    expect(remote).toHaveBeenCalled();
    expect(await verifySession("not-a-token")).toBeNull();
  });

  it("AC-17.2: the built-in key is the hub's current public signing key, the same in the API", () => {
    expect(HUB_KEYS.keys).toHaveLength(1);
    expect(HUB_KEYS.keys[0]).toMatchObject({ kty: "OKP", crv: "Ed25519", alg: "EdDSA", kid: "k21f9d48d5bed" });
    expect(HUB_KEYS.keys[0]).not.toHaveProperty("d"); // public part only
  });
});
