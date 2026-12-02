// Local Worker tests with an in-memory mock D1.
// Run from the repository root: node edge/circle-api/tests/test-worker.mjs
import { handle } from "../worker.mjs";

const NOW = 1798761600; // fixed clock (2027-01-01)
let pass = 0, failCount = 0;
const check = (name, cond) => { cond ? pass++ : failCount++; console.log((cond ? "PASS " : "FAIL ") + name); };

function mockDB() {
  const matches = [], passCodes = [], rates = new Map(), verified = new Set();
  const prep = (sql) => ({
    bind(...args) { this.args = args; return this; },
    async run() {
      const a = this.args;
      if (sql.startsWith("INSERT OR IGNORE INTO matches")) {
        if (matches.some(m => m.code === a[2])) return { meta: { changes: 0 } };
        matches.push({ id: a[0], game: a[1], code: a[2], creator: a[3], players: a[4], player_count: 1, turn_seat: 0, rev: 0, state: null, created: a[5], updated: a[6] });
        return { meta: { changes: 1 } };
      }
      if (sql.startsWith("DELETE FROM matches")) return { meta: { changes: 0 } };
      if (sql.startsWith("UPDATE matches SET players")) {
        const m = matches.find(x => x.id === a[3] && x.player_count === a[4]);
        if (!m) return { meta: { changes: 0 } };
        m.players = a[0]; m.player_count = a[1]; m.updated = a[2]; return { meta: { changes: 1 } };
      }
      if (sql.startsWith("UPDATE matches SET state")) {
        const m = matches.find(x => x.id === a[3] && x.rev === a[4]);
        if (!m) return { meta: { changes: 0 } };
        m.state = a[0]; m.rev++; m.turn_seat = a[1]; m.updated = a[2]; return { meta: { changes: 1 } };
      }
      if (sql.startsWith("INSERT OR IGNORE INTO verified_players")) { verified.add(a[0]); return { meta: { changes: 1 } }; }
      if (sql.startsWith("INSERT OR IGNORE INTO pass_codes")) {
        if (passCodes.some(p => p.code_hash === a[0])) return { meta: { changes: 0 } };
        passCodes.push({ code_hash: a[0], tier: a[1], expires_at: a[2], order_ref: a[3], bound_fbid: null, bound_at: null, revoked: 0, created_at: a[4] });
        return { meta: { changes: 1 } };
      }
      if (sql.startsWith("UPDATE pass_codes SET bound_fbid")) {
        const p = passCodes.find(x => x.code_hash === a[2] && !x.bound_fbid);
        if (!p) return { meta: { changes: 0 } };
        p.bound_fbid = a[0]; p.bound_at = a[1]; return { meta: { changes: 1 } };
      }
      if (sql.startsWith("UPDATE pass_codes SET revoked")) {
        let n = 0;
        for (const p of passCodes) if ((sql.includes("order_ref") && p.order_ref === a[0]) || (sql.includes("code_hash") && p.code_hash === a[0])) { p.revoked = 1; n++; }
        return { meta: { changes: n } };
      }
      if (sql.startsWith("INSERT OR REPLACE INTO rate_limits")) { rates.set(a[0], { window_start: a[1], count: 1 }); return { meta: { changes: 1 } }; }
      if (sql.startsWith("UPDATE rate_limits")) { const r = rates.get(a[0]); if (r) r.count++; return { meta: { changes: 1 } }; }
      return { meta: { changes: 0 } };
    },
    async first() {
      const a = this.args;
      if (sql.includes("COUNT(*)")) return { n: matches.filter(m => m.creator === a[0]).length };
      if (sql.startsWith("SELECT * FROM matches WHERE id")) return matches.find(m => m.id === a[0] && m.game === a[1]) || null;
      if (sql.startsWith("SELECT * FROM matches WHERE game")) return matches.find(m => m.game === a[0] && m.code === a[1]) || null;
      if (sql.startsWith("SELECT id FROM verified_players")) return verified.has(a[0]) ? { id: a[0] } : null;
      if (sql.startsWith("SELECT * FROM pass_codes WHERE code_hash")) return passCodes.find(p => p.code_hash === a[0]) || null;
      if (sql.startsWith("SELECT code_hash FROM pass_codes WHERE order_ref")) return passCodes.find(p => p.order_ref === a[0]) || null;
      if (sql.startsWith("SELECT * FROM pass_codes WHERE bound_fbid")) return passCodes.filter(p => p.bound_fbid === a[0] && !p.revoked).sort((x, y) => y.expires_at.localeCompare(x.expires_at))[0] || null;
      if (sql.startsWith("SELECT count, window_start FROM rate_limits")) return rates.get(a[0]) || null;
      return null;
    },
    async all() { return { results: [] }; },
  });
  return { prepare: prep };
}

const env = {
  DB: mockDB(), FB_APP_SECRET: "konane-secret", FB_APP_SECRET_WEIQI: "weiqi-secret",
  FB_APP_SECRET_NODES: "nodes-secret", FB_APP_SECRET_WEBLOGIN: "weblogin-secret",
  SERVICE_SECRET: "svc-test", KING_INTROSPECT_URL: "https://king.test/introspect", KING_SERVICE_TOKEN: "king-service-test",
};
const fetcher = async (input, init = {}) => {
  if (String(input) === env.KING_INTROSPECT_URL) {
    const body = JSON.parse(init.body || "{}");
    if (body.token === "king-session") {
      return Response.json({ active: true, claims: { sub: "owner@example.test", role: "Owner" } });
    }
    return Response.json({ active: false }, { status: 401 });
  }
  return new Response("origin", { status: 404 });
};
const req = (path, opts = {}) => new Request("https://12sgi.com" + path, opts);
const call = async (path, opts) => { const r = await handle(req(path, opts), env, fetcher, NOW); return { status: r.status, body: await r.json().catch(() => null), headers: r.headers }; };
const bearer = (t) => ({ Authorization: "Bearer " + t });
const post = (t, body, extra = {}) => ({ method: "POST", headers: { "Content-Type": "application/json", ...bearer(t), ...extra }, body: JSON.stringify(body) });

// Circle regression
let r = await call("/games/api/konane/me", { headers: bearer("fb:111") });
check("konane me guest", r.status === 200 && r.body.who === "fb:111");
r = await call("/games/api/konane/match/new", post("fb:111", {}));
check("konane new", r.status === 200 && r.body.code);
const code = r.body.code, id = r.body.id;
r = await call("/games/api/konane/match/join", post("fb:222", { code }));
check("konane join", r.status === 200 && r.body.seat === 1);
r = await call("/games/api/konane/match/turn", post("fb:111", { id, rev: 0, state: "s1" }));
check("konane turn rev1", r.status === 200 && r.body.rev === 1);

// Per-app secret: sign a payload with weiqi secret, verify on weiqi route; konane secret must fail there
async function sign(secret, payloadObj) {
  const payload = Buffer.from(JSON.stringify(payloadObj)).toString("base64url");
  const key = await crypto.subtle.importKey("raw", new TextEncoder().encode(secret), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const sig = await crypto.subtle.sign("HMAC", key, new TextEncoder().encode(payload));
  return "fbsig:" + Buffer.from(sig).toString("base64url") + "." + payload;
}
const weiqiTok = await sign("weiqi-secret", { algorithm: "HMAC-SHA256", issued_at: NOW, player_id: "999" });
r = await call("/games/api/weiqi/me", { headers: bearer(weiqiTok) });
check("weiqi signed with weiqi secret", r.status === 200 && r.body.who === "fb:999");
const konaneTok = await sign("konane-secret", { algorithm: "HMAC-SHA256", issued_at: NOW, player_id: "999" });
r = await call("/games/api/weiqi/me", { headers: bearer(konaneTok) });
check("konane secret rejected on weiqi", r.status === 200 && r.body.logged_in === false);
r = await call("/games/api/konane/me", { headers: bearer(konaneTok) });
check("konane secret ok on konane (fallback)", r.status === 200 && r.body.who === "fb:999");

const webTok = await sign("weblogin-secret", { algorithm: "HMAC-SHA256", issued_at: NOW, player_id: "777" });
r = await call("/games/api/konane/me", { headers: bearer(webTok) });
check("web-login secret accepted on konane", r.status === 200 && r.body.who === "fb:777");
const loginTok = await sign("weblogin-secret", { algorithm: "HMAC-SHA256", issued_at: NOW, user_id: 888 });
r = await call("/games/api/konane/me", { headers: bearer(loginTok) });
check("FB Login user_id payload accepted", r.status === 200 && r.body.who === "fb:888" && r.body.logged_in === true);
const nodesTok = await sign("nodes-secret", { algorithm: "HMAC-SHA256", issued_at: NOW, player_id: "555" });
const nodesOtherTok = await sign("nodes-secret", { algorithm: "HMAC-SHA256", issued_at: NOW, player_id: "666" });
const genericGameTok = await sign("konane-secret", { algorithm: "HMAC-SHA256", issued_at: NOW, player_id: "555" });
// Entitlement: issue → validate binds → me → idempotent → 409 other → revoke → 410
r = await call("/games/api/entitlement/issue", post("fb:1", { tier: "S", expires: "2027-06-01T00:00:00Z", orderRef: "ord1" }, { "X-Service-Secret": "wrong" }));
check("issue wrong secret 401", r.status === 401);
r = await call("/games/api/entitlement/issue", post("fb:1", { tier: "S", expires: "2027-06-01T00:00:00Z", orderRef: "ord1" }, { "X-Service-Secret": "svc-test" }));
check("issue ok", r.status === 200 && /^ELOTUS-S/.test(r.body.code));
const dup = await call("/games/api/entitlement/issue", post("fb:1", { tier: "S", expires: "2027-06-01T00:00:00Z", orderRef: "ord1" }, { "X-Service-Secret": "svc-test" }));
check("duplicate order 409", dup.status === 409 && dup.body.error === "duplicate_order");
const passCode = r.body.code;
// An unsigned fbId, with or without a forgeable guest bearer, cannot claim a paid code.
r = await call("/games/api/entitlement/validate", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ code: passCode, fbId: "555" }) });
check("unsigned fbId rejected", r.status === 401);
r = await call("/games/api/entitlement/validate", post("fb:1", { code: passCode, fbId: "555" }));
check("guest bearer cannot bind entitlement", r.status === 401);
r = await call("/games/api/entitlement/validate", post("fb:1", { code: passCode, signedRequest: nodesTok.slice(6) }));
check("signed request binds STUDIO", r.status === 200 && r.body.tier === "STUDIO" && r.headers.get("X-Entitlement-Identity") === "verified");
r = await call("/games/api/entitlement/validate", post(nodesTok, { code: passCode }));
check("signed bearer validate is idempotent", r.status === 200 && r.body.tier === "STUDIO");
r = await call("/games/api/entitlement/validate", post(nodesOtherTok, { code: passCode }));
check("validate other account 409", r.status === 409);
r = await call("/games/api/entitlement/me", { headers: bearer("fb:555") });
check("forged guest bearer cannot read paid tier", r.status === 401);
r = await call("/games/api/entitlement/me", { headers: bearer(nodesTok) });
check("me STUDIO", r.status === 200 && r.body.tier === "STUDIO");
r = await call("/games/api/entitlement/me", { headers: bearer(genericGameTok) });
check("generic game signature still reads STUDIO", r.status === 200 && r.body.tier === "STUDIO");
r = await call("/games/api/entitlement/validate", post(nodesTok, { code: "ELOTUS-PAAA-AAAA-A" }));
check("unknown/bad code rejected", r.status === 400 || r.status === 404);
r = await call("/games/api/entitlement/revoke", post("fb:1", { orderRef: "ord1" }, { "X-Service-Secret": "svc-test" }));
check("revoke ok", r.status === 200 && r.body.revoked === 1);
r = await call("/games/api/entitlement/me", { headers: bearer(nodesTok) });
check("me FREE after revoke", r.status === 200 && r.body.tier === "FREE");
// Expired code
r = await call("/games/api/entitlement/issue", post("fb:1", { tier: "P", expires: "2026-01-01T00:00:00Z", orderRef: "ord2" }, { "X-Service-Secret": "svc-test" }));
const expCode = r.body.code;
r = await call("/games/api/entitlement/validate", post(nodesTok, { code: expCode }));
check("expired 410", r.status === 410);
// Entitlements are Facebook-exclusive even when a King session is otherwise valid.
r = await call("/games/api/entitlement/issue", post("fb:1", { tier: "P", expires: "2027-06-01T00:00:00Z", orderRef: "ord3" }, { "X-Service-Secret": "svc-test" }));
const kingCode = r.body.code;
r = await call("/games/api/entitlement/validate", post("king-session", { code: kingCode }));
check("authenticated King subject cannot bind Facebook entitlement", r.status === 401);
r = await call("/games/api/entitlement/me", { headers: bearer("king-session") });
check("authenticated King subject cannot read Facebook entitlement", r.status === 401);
r = await call("/games/api/entitlement/validate", post(nodesTok, { code: kingCode }));
check("signed Facebook subject binds PACK", r.status === 200 && r.body.tier === "PACK");
r = await call("/games/api/entitlement/me", { headers: bearer(nodesTok) });
check("signed Facebook subject reads PACK", r.status === 200 && r.body.tier === "PACK");
// Rate limit: 11th validate from one IP
let last;
for (let i = 0; i < 11; i++) last = await call("/games/api/entitlement/validate", { method: "POST", headers: { "Content-Type": "application/json", "CF-Connecting-IP": "1.2.3.4" }, body: JSON.stringify({ code: "garbage", fbId: "555" }) });
check("rate limit 429 on 11th", last.status === 429);
// CORS preflight for 54 Nodes origin
const pre = await handle(req("/games/api/entitlement/me", { method: "OPTIONS", headers: { Origin: "https://apps-1161248940167894.apps.fbsbx.com" } }), env, fetcher, NOW);
check("54 Nodes CORS", pre.headers.get("Access-Control-Allow-Origin") === "https://apps-1161248940167894.apps.fbsbx.com");

console.log(`\n${pass} passed, ${failCount} failed`);
process.exit(failCount ? 1 : 0);
