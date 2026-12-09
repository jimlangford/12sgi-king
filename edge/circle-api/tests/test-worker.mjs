// Local tests for worker-v12.mjs with an in-memory mock D1. Run: node test-worker-v2.mjs
import vm from "node:vm";
import { handle } from "../worker.mjs";

const NOW = 1798761600; // fixed clock (2027-01-01)
let pass = 0, failCount = 0;
const check = (name, cond) => { cond ? pass++ : failCount++; console.log((cond ? "PASS " : "FAIL ") + name); };

function mockDB() {
  const matches = [], passCodes = [], rates = new Map(), verified = new Set(), ratings = new Map(), pointsMap = new Map(), reports = new Set(), chests = new Set(), circlesArr = [], members = [];
  const prep = (sql) => ({
    bind(...args) { this.args = args; return this; },
    async run() {
      const a = this.args;
      if (sql.startsWith("INSERT OR IGNORE INTO circles")) {
        if (circlesArr.some(c => c.code === a[1])) return { meta: { changes: 0 } };
        circlesArr.push({ id: a[0], code: a[1], name: a[2], owner: a[3], created: a[4] }); return { meta: { changes: 1 } };
      }
      if (sql.startsWith("INSERT OR IGNORE INTO circle_members")) {
        if (!members.some(m => m.circle_id === a[0] && m.player === a[1])) members.push({ circle_id: a[0], player: a[1], joined: a[2] });
        return { meta: { changes: 1 } };
      }
      if (sql.startsWith("INSERT OR IGNORE INTO daily_chests")) {
        const k = a[0] + "|" + a[1];
        if (chests.has(k)) return { meta: { changes: 0 } };
        chests.add(k); return { meta: { changes: 1 } };
      }
      if (sql.startsWith("INSERT OR IGNORE INTO matches")) {
        if (matches.some(m => m.code === a[2])) return { meta: { changes: 0 } };
        matches.push({ id: a[0], game: a[1], code: a[2], creator: a[3], players: a[4], player_count: 1, turn_seat: 0, rev: 0, state: null, created: a[5], updated: a[6], mode: a[7] });
        return { meta: { changes: 1 } };
      }
      if (sql.startsWith("DELETE FROM matches")) return { meta: { changes: 0 } };
      if (sql.startsWith("UPDATE matches SET players")) {
        const m = matches.find(x => x.id === a[3] && x.player_count === a[4]);
        if (!m) return { meta: { changes: 0 } };
        m.players = a[0]; m.player_count = a[1]; m.updated = a[2]; return { meta: { changes: 1 } };
      }
      if (sql.startsWith("UPDATE matches SET state")) {
        if (a.length === 4) { // finish: (state, updated, id, rev)
          const m = matches.find(x => x.id === a[2] && x.rev === a[3]);
          if (!m) return { meta: { changes: 0 } };
          m.state = a[0]; m.updated = a[1]; return { meta: { changes: 1 } };
        }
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
      if (sql.startsWith("UPDATE matches SET state") && a.length === 4) {
        const m = matches.find(x => x.id === a[2] && x.rev === a[3]);
        if (!m) return { meta: { changes: 0 } };
        m.state = a[0]; m.updated = a[1]; return { meta: { changes: 1 } };
      }
      if (sql.startsWith("INSERT OR IGNORE INTO points_reports")) {
        if (reports.has(a[0])) return { meta: { changes: 0 } };
        reports.add(a[0]); return { meta: { changes: 1 } };
      }
      if (sql.startsWith("INSERT INTO player_points")) {
        const cur = pointsMap.get(a[0]);
        if (!cur) pointsMap.set(a[0], { player: a[0], points: a[1], earned_total: a[2], updated: a[3] });
        else { cur.points += a[4]; cur.earned_total += a[5]; cur.updated = a[6]; }
        return { meta: { changes: 1 } };
      }
      if (sql.startsWith("INSERT INTO player_ratings_mode")) {
        const key = a[0] + "|" + a[1] + "|" + a[2];
        const cur = ratings.get(key);
        if (!cur) ratings.set(key, { player: a[0], game: a[1], mode: a[2], trophies: a[3], wins: a[4], losses: a[5], updated: a[6] });
        else { cur.trophies = Math.max(0, cur.trophies + a[7]); cur.wins += a[8]; cur.losses += a[9]; cur.updated = a[10]; }
        return { meta: { changes: 1 } };
      }
      if (sql.startsWith("INSERT INTO player_ratings")) {
        const key = a[0] + "|" + a[1];
        const cur = ratings.get(key);
        if (!cur) ratings.set(key, { player: a[0], game: a[1], trophies: a[2], wins: a[3], losses: a[4], updated: a[5] });
        else { cur.trophies = Math.max(0, cur.trophies + a[6]); cur.wins += a[7]; cur.losses += a[8]; cur.updated = a[9]; }
        return { meta: { changes: 1 } };
      }
      if (sql.startsWith("INSERT OR REPLACE INTO rate_limits")) { rates.set(a[0], { window_start: a[1], count: 1 }); return { meta: { changes: 1 } }; }
      if (sql.startsWith("UPDATE rate_limits")) { const r = rates.get(a[0]); if (r) r.count++; return { meta: { changes: 1 } }; }
      return { meta: { changes: 0 } };
    },
    async first() {
      const a = this.args;
      if (sql.includes("COUNT(*)") && sql.includes("circle_members")) return { n: members.filter(m => m.circle_id === a[0]).length };
      if (sql.includes("COUNT(*)")) return { n: matches.filter(m => m.creator === a[0]).length };
      if (sql.startsWith("SELECT * FROM circles WHERE code")) return circlesArr.find(c => c.code === a[0]) || null;
      if (sql.startsWith("SELECT * FROM matches WHERE id")) return matches.find(m => m.id === a[0] && m.game === a[1]) || null;
      if (sql.startsWith("SELECT * FROM matches WHERE game")) return matches.find(m => m.game === a[0] && m.code === a[1]) || null;
      if (sql.startsWith("SELECT id FROM verified_players")) return verified.has(a[0]) ? { id: a[0] } : null;
      if (sql.includes("FROM player_ratings_mode")) return ratings.get(a[0] + "|" + a[1] + "|" + a[2]) || null;
      if (sql.includes("FROM player_ratings")) return ratings.get(a[0] + "|" + a[1]) || null;
      if (sql.includes("FROM player_points")) return pointsMap.get(a[0]) || null;
      if (sql.startsWith("SELECT * FROM pass_codes WHERE code_hash")) return passCodes.find(p => p.code_hash === a[0]) || null;
      if (sql.startsWith("SELECT code_hash FROM pass_codes WHERE order_ref")) return passCodes.find(p => p.order_ref === a[0]) || null;
      if (sql.startsWith("SELECT * FROM pass_codes WHERE bound_fbid")) return passCodes.filter(p => p.bound_fbid === a[0] && !p.revoked).sort((x, y) => y.expires_at.localeCompare(x.expires_at))[0] || null;
      if (sql.startsWith("SELECT count, window_start FROM rate_limits")) return rates.get(a[0]) || null;
      return null;
    },
    async all() {
      const a = this.args || [];
      if (sql.includes("FROM pass_codes WHERE bound_fbid")) return { results: passCodes.filter(x => x.bound_fbid === a[0] && !x.revoked) };
      if (sql.includes("FROM circles c JOIN")) { const ids = members.filter(m => m.player === a[0]).map(m => m.circle_id); return { results: circlesArr.filter(c => ids.includes(c.id)) }; }
      if (sql.includes("FROM matches")) return { results: [] };
      return { results: [] };
    },
  });
  return { prepare: prep, _matches: matches };
}

// Apple sign-in fixtures are generated at run time, so no key material is stored in the repo.
const appleEc = await crypto.subtle.generateKey({ name: "ECDSA", namedCurve: "P-256" }, true, ["sign", "verify"]);
const pemLabel = ["PRIVATE", "KEY"].join(" "); // built at run time so the PEM armour is never a literal
const applePem = `-----BEGIN ${pemLabel}-----\n` + Buffer.from(await crypto.subtle.exportKey("pkcs8", appleEc.privateKey)).toString("base64").match(/.{1,64}/g).join("\n") + `\n-----END ${pemLabel}-----`;

const _db = mockDB(); const env = { DB: _db, _matches: _db._matches, FB_APP_SECRET: "konane-secret", FB_APP_SECRET_WEIQI: "weiqi-secret", FB_APP_SECRET_WEBLOGIN: "weblogin-secret", SERVICE_SECRET: "svc-test", IG_APP_ID: "igapp123", IG_APP_SECRET: "igsecret", GOOGLE_CLIENT_ID: "google-client", GOOGLE_CLIENT_SECRET: "google-secret", APPLE_CLIENT_ID: "apple.services", APPLE_TEAM_ID: "TEAM123", APPLE_KEY_ID: "KEY123", APPLE_PRIVATE_KEY: applePem };
const fetcher = async () => new Response("origin", { status: 404 });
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
r = await call("/games/api/konane/rating", { headers: bearer("fb:910001") });
check("rating default 1000", r.status === 200 && r.body.trophies === 1000);
const fin = await call("/games/api/konane/match/finish", post("fb:111", { id: id, winnerSeat: 0 }));
check("finish settles +25", fin.status === 200 && fin.body.my_trophies === 1025);
const fin2 = await call("/games/api/konane/match/finish", post("fb:222", { id: id, winnerSeat: 1 }));
check("second finish idempotent", fin2.status === 200 && fin2.body.my_trophies === 985);
r = await call("/games/api/sage/points", { headers: bearer("fb:111") });
check("points include daily chest 50", r.status === 200 && r.body.points === 50);
const pr = await call("/games/api/sage/points/report", post("fb:111", { earned: 120, sessionRef: "sess-1" }));
check("points report moon-weighted", pr.status === 200 && pr.body.added >= 120 && pr.body.added <= 132 && pr.body.moon && pr.body.moon.po >= 1);
const pr2 = await call("/games/api/sage/points/report", post("fb:111", { earned: 120, sessionRef: "sess-1" }));
check("points report idempotent", pr2.status === 200 && pr2.body.duplicate === true && pr2.body.points === pr.body.points);
const pr3 = await call("/games/api/sage/points/report", post("fb:111", { earned: 9999, sessionRef: "sess-2" }));
check("points cap 500", pr3.status === 200 && pr3.body.added === 500 && pr3.body.points === pr.body.points + 500);
const pr4 = await call("/games/api/konane/points/report", post("fb:111", { game: "konane", units: { captures: 4, win: 1 }, sessionRef: "sess-3" }));
check("konane units convert 70 base", pr4.status === 200 && pr4.body.base === 70);
// Entitlement: issue → validate binds → me → idempotent → 409 other → revoke → 410
r = await call("/games/api/entitlement/issue", post("fb:1", { tier: "S", expires: "2027-06-01T00:00:00Z", orderRef: "ord1" }, { "X-Service-Secret": "wrong" }));
check("issue wrong secret 401", r.status === 401);
r = await call("/games/api/entitlement/issue", post("fb:1", { tier: "S", expires: "2027-06-01T00:00:00Z", orderRef: "ord1" }, { "X-Service-Secret": "svc-test" }));
check("issue ok", r.status === 200 && /^ELOTUS-S/.test(r.body.code));
const dup = await call("/games/api/entitlement/issue", post("fb:1", { tier: "S", expires: "2027-06-01T00:00:00Z", orderRef: "ord1" }, { "X-Service-Secret": "svc-test" }));
check("duplicate order 409", dup.status === 409 && dup.body.error === "duplicate_order");
const passCode = r.body.code;
const entTok555 = await sign("konane-secret", { algorithm: "HMAC-SHA256", issued_at: NOW, player_id: "555" });
const entTok666 = await sign("konane-secret", { algorithm: "HMAC-SHA256", issued_at: NOW, player_id: "666" });
r = await call("/games/api/entitlement/validate", post("fb:555", { code: passCode, fbId: "555" }));
check("validate rejects plain guest/fbId identity", r.status === 401);
r = await call("/games/api/entitlement/me", { headers: bearer("fb:555") });
check("entitlement me rejects plain guest identity", r.status === 401);
r = await call("/games/api/entitlement/validate", post(entTok555, { code: passCode }));
check("validate binds STUDIO", r.status === 200 && r.body.tier === "STUDIO");
r = await call("/games/api/entitlement/validate", post(entTok555, { code: passCode }));
check("validate idempotent", r.status === 200 && r.body.tier === "STUDIO");
r = await call("/games/api/entitlement/validate", post(entTok666, { code: passCode }));
check("validate other account 409", r.status === 409);
r = await call("/games/api/entitlement/me", { headers: bearer(entTok555) });
check("me STUDIO", r.status === 200 && r.body.tier === "STUDIO");
r = await call("/games/api/entitlement/validate", post(entTok555, { code: "ELOTUS-PAAA-AAAA-A" }));
check("unknown/bad code rejected", r.status === 400 || r.status === 404);
r = await call("/games/api/entitlement/revoke", post("fb:1", { orderRef: "ord1" }, { "X-Service-Secret": "svc-test" }));
check("revoke ok", r.status === 200 && r.body.revoked === 1);
r = await call("/games/api/entitlement/me", { headers: bearer(entTok555) });
check("me FREE after revoke", r.status === 200 && r.body.tier === "FREE");
const issN = await call("/games/api/entitlement/issue", post("fb:1", { tier: "N", expires: "2027-06-01T00:00:00Z", orderRef: "ordN" }, { "X-Service-Secret": "svc-test" }));
check("issue NOADS ok", issN.status === 200 && issN.body.tier === "NOADS");
const valN = await call("/games/api/entitlement/validate", post(entTok555, { code: issN.body.code }));
check("validate NOADS no_ads true", valN.status === 200 && valN.body.no_ads === true);
r = await call("/games/api/entitlement/me", { headers: bearer(entTok555) });
check("me no_ads true", r.status === 200 && r.body.no_ads === true);
const issK = await call("/games/api/entitlement/issue", post("fb:1", { tier: "K", expires: "2027-06-01T00:00:00Z", orderRef: "ordK" }, { "X-Service-Secret": "svc-test" }));
check("issue KAHU ok", issK.status === 200 && issK.body.tier === "KAHU");
const valK = await call("/games/api/entitlement/validate", post(entTok666, { code: issK.body.code }));
check("validate KAHU is ad-free", valK.status === 200 && valK.body.tier === "KAHU" && valK.body.no_ads === true);
r = await call("/games/api/entitlement/me", { headers: bearer(entTok666) });
check("me KAHU no_ads true", r.status === 200 && r.body.tier === "KAHU" && r.body.no_ads === true);
const lobbyRes = await handle(new Request("https://12sgi.com/games/lobby.html"), env, async () => new Response("origin"));
check("lobby served by worker", lobbyRes.status === 200 && (lobbyRes.headers.get("content-type") || "").includes("text/html"));
// The lobby is one hand-escaped string, so a slip in an edit breaks the whole page without failing any API check.
const lobbyHtml = await lobbyRes.text();
const lobbyScripts = [...lobbyHtml.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m => m[1]);
check("lobby: every inline script compiles", lobbyScripts.length > 0 && lobbyScripts.every(src => { try { new vm.Script(src); return true; } catch { return false; } }));
check("lobby: Google and Apple buttons ask /auth/providers before leaving the page", lobbyHtml.includes("/auth/providers") && lobbyHtml.includes("sign-in is coming later"));
check("lobby: guest copy no longer says no account is needed", !lobbyHtml.includes("no account needed") && !lobbyHtml.includes("Playing as web guest"));
const nm = await call("/games/api/weiqi/match/new?mode=w19", post("fb:1", {}));
check("create with mode w19", nm.status === 200 && env._matches.some(m => m.mode === "w19"));
const nm2 = await call("/games/api/weiqi/match/new?mode=bogus", post("fb:1", {}));
check("bogus mode falls back to w9", nm2.status === 200 && env._matches.some(m => m.mode === "w9"));
const cc = await call("/games/api/circles/create", post("fb:1", { name: "Test Circle" }));
check("circle create", cc.status === 200 && !!cc.body.circle.code);
const cj = await call("/games/api/circles/join", post("fb:2", { code: cc.body.circle.code }));
check("circle join members 2", cj.status === 200 && cj.body.circle.members === 2);
const cm = await call("/games/api/circles/me", { headers: bearer("fb:2") });
check("circle me lists it", cm.status === 200 && cm.body.circles.length === 1);
const igStart = await handle(new Request("https://12sgi.com/games/api/auth/instagram/start"), env, async () => new Response("origin"));
check("ig start redirects to instagram", igStart.status === 302 && (igStart.headers.get("location") || "").includes("instagram.com/oauth/authorize"));
const igFetcher = async (u) => String(u).includes("access_token") && String(u).includes("api.instagram.com")
  ? new Response(JSON.stringify({ access_token: "tok", user_id: 42 }), { status: 200, headers: { "Content-Type": "application/json" } })
  : new Response(JSON.stringify({ id: "987654321", username: "testuser" }), { status: 200, headers: { "Content-Type": "application/json" } });
const igCb = await handle(new Request("https://12sgi.com/games/api/auth/instagram/callback?code=abc"), env, igFetcher);
const igLoc = igCb.headers.get("location") || "";
check("ig callback redirects with session", igCb.status === 302 && igLoc.includes("igsession=igsession%3A987654321."));
const igTok = decodeURIComponent(igLoc.split("igsession=")[1].split("&")[0]);
const igMe = await call("/games/api/konane/me", { headers: bearer(igTok) });
check("ig session identifies as ig:", igMe.status === 200 && igMe.body.who === "ig:987654321");
const googleStart = await handle(new Request("https://12sgi.com/games/api/auth/google/start"), env, async () => new Response("origin"), NOW);
const googleLoc = googleStart.headers.get("location") || "";
check("google start redirects with callback", googleStart.status === 302 && googleLoc.includes("accounts.google.com") && decodeURIComponent(googleLoc).includes("/auth/google/callback"));
const googleState = new URL(googleLoc).searchParams.get("state");
const googleFetcher = async (u) => String(u).includes("oauth2.googleapis.com")
  ? new Response(JSON.stringify({ access_token: "google-token" }), { status: 200, headers: { "Content-Type": "application/json" } })
  : new Response(JSON.stringify({ sub: "google-user-1", name: "Google Tester" }), { status: 200, headers: { "Content-Type": "application/json" } });
const googleCb = await handle(new Request("https://12sgi.com/games/api/auth/google/callback?code=abc&state=" + encodeURIComponent(googleState)), env, googleFetcher, NOW);
const googleBack = googleCb.headers.get("location") || "";
check("google callback redirects with session", googleCb.status === 302 && googleBack.includes("session=googlesession%3Agoogle-user-1."));
const googleTok = decodeURIComponent(new URL(googleBack.replace("#", "?")).searchParams.get("session"));
const googleMe = await call("/games/api/konane/me", { headers: bearer(googleTok) });
check("google session identifies", googleMe.status === 200 && googleMe.body.who === "google:google-user-1");
const appleStart = await handle(new Request("https://12sgi.com/games/api/auth/apple/start"), env, async () => new Response("origin"), NOW);
const appleLoc = appleStart.headers.get("location") || "";
check("apple start redirects with form callback", appleStart.status === 302 && appleLoc.includes("appleid.apple.com") && decodeURIComponent(appleLoc).includes("/auth/apple/callback") && appleLoc.includes("response_mode=form_post"));
// Expired code
r = await call("/games/api/entitlement/issue", post("fb:1", { tier: "P", expires: "2026-01-01T00:00:00Z", orderRef: "ord2" }, { "X-Service-Secret": "svc-test" }));
const expCode = r.body.code;
r = await call("/games/api/entitlement/validate", post(entTok555, { code: expCode }));
check("expired 410", r.status === 410);
// Rate limit: 11th validate from one IP
let last;
for (let i = 0; i < 11; i++) last = await call("/games/api/entitlement/validate", { method: "POST", headers: { "Content-Type": "application/json", "CF-Connecting-IP": "1.2.3.4" }, body: JSON.stringify({ code: "garbage", fbId: "555" }) });
check("rate limit 429 on 11th", last.status === 429);
// CORS preflight for 54 Nodes origin
const pre = await handle(req("/games/api/entitlement/me", { method: "OPTIONS", headers: { Origin: "https://apps-1161248940167894.apps.fbsbx.com" } }), env, fetcher, NOW);
check("54 Nodes CORS", pre.headers.get("Access-Control-Allow-Origin") === "https://apps-1161248940167894.apps.fbsbx.com");

// ---- Google and Apple sign-in: callbacks, state, Apple id_token, sessions, guests, readiness ----
// RSA keys stand in for Apple's signing keys. Like the ES256 key above, they are made at run time.
const enc = (value) => Buffer.from(typeof value === "string" ? value : JSON.stringify(value)).toString("base64url");
const rsaPair = () => crypto.subtle.generateKey({ name: "RSASSA-PKCS1-v1_5", modulusLength: 2048, publicExponent: new Uint8Array([1, 0, 1]), hash: "SHA-256" }, true, ["sign", "verify"]);
const appleRsa = await rsaPair(), otherRsa = await rsaPair();
const appleJwk = await (async () => { const { n, e } = await crypto.subtle.exportKey("jwk", appleRsa.publicKey); return { kty: "RSA", kid: "apple-kid-1", use: "sig", alg: "RS256", n, e }; })();
const signIdToken = async (privateKey, header, claims) => {
  const signed = enc(header) + "." + enc(claims);
  return signed + "." + Buffer.from(await crypto.subtle.sign("RSASSA-PKCS1-v1_5", privateKey, new TextEncoder().encode(signed))).toString("base64url");
};
const APPLE_SUB = "001234.0a1b2c3d4e5f60718293a4b5c6d7e8f9.0123"; // Apple's real subjects contain dots
const appleHeader = { alg: "RS256", kid: "apple-kid-1" };
const appleClaims = (over = {}) => ({ iss: "https://appleid.apple.com", aud: "apple.services", iat: NOW, exp: NOW + 600, sub: APPLE_SUB, ...over });
const goodIdToken = await signIdToken(appleRsa.privateKey, appleHeader, appleClaims());

// A recording stand-in for Google and Apple. Every outbound call is kept so a test can read it back.
const makeUpstream = (o = {}) => {
  const calls = [];
  const answer = (status, body) => new Response(typeof body === "string" ? body : JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });
  const fn = async (url, init = {}) => {
    const u = String(url);
    calls.push({ url: u, init });
    if (o.throwOn && u.includes(o.throwOn)) throw new Error("upstream unreachable: secret-detail");
    if (u === "https://oauth2.googleapis.com/token") return answer(o.googleTokenStatus ?? 200, o.googleToken ?? { access_token: "google-token" });
    if (u === "https://openidconnect.googleapis.com/v1/userinfo") return answer(o.googleProfileStatus ?? 200, o.googleProfile ?? { sub: "google-user-1", name: "Google Tester" });
    if (u === "https://appleid.apple.com/auth/token") return answer(o.appleTokenStatus ?? 200, o.appleToken ?? { id_token: o.appleIdToken });
    if (u === "https://appleid.apple.com/auth/keys") return answer(o.jwksStatus ?? 200, o.jwks ?? { keys: [appleJwk] });
    return new Response("origin", { status: 404 });
  };
  fn.calls = calls;
  return fn;
};
const hit = async (path, init, upstream, { e = env, now = NOW } = {}) => {
  const res = await handle(req(path, init), e, upstream, now);
  return { status: res.status, loc: res.headers.get("location") || "", body: await res.json().catch(() => null), headers: res.headers };
};
const stateOf = async (provider) => new URL((await hit("/games/api/auth/" + provider + "/start", {}, fetcher)).loc).searchParams.get("state");
const fragOf = (loc) => new URLSearchParams(loc.slice(loc.indexOf("#") + 1));
const GOOGLE_CB = "/games/api/auth/google/callback", APPLE_CB = "/games/api/auth/apple/callback";
const googleQuery = (fields) => GOOGLE_CB + "?" + new URLSearchParams(fields);
const formPost = (fields, headers = {}) => ({ method: "POST", headers: { "Content-Type": "application/x-www-form-urlencoded", ...headers }, body: new URLSearchParams(fields).toString() });
const refusedBeforeUpstream = async (label, path, init, ctx) => {
  const up = makeUpstream({ appleIdToken: goodIdToken });
  const res = await hit(path, init, up, ctx);
  check(label + " is a 400 with no upstream call and no redirect", res.status === 400 && !res.loc && up.calls.length === 0 && res.body.error === "invalid login callback");
};

// Start
const gUrl = new URL(googleLoc), aUrl = new URL(appleLoc);
check("google start: authorize URL, client, callback, scope and state", gUrl.origin + gUrl.pathname === "https://accounts.google.com/o/oauth2/v2/auth" && gUrl.searchParams.get("client_id") === "google-client" && gUrl.searchParams.get("redirect_uri") === "https://12sgi.com/games/api/auth/google/callback" && gUrl.searchParams.get("response_type") === "code" && gUrl.searchParams.get("scope") === "openid profile" && !!gUrl.searchParams.get("state"));
check("apple start: authorize URL, Services ID, callback, form_post and state", aUrl.origin + aUrl.pathname === "https://appleid.apple.com/auth/authorize" && aUrl.searchParams.get("client_id") === "apple.services" && aUrl.searchParams.get("redirect_uri") === "https://12sgi.com/games/api/auth/apple/callback" && aUrl.searchParams.get("response_type") === "code" && aUrl.searchParams.get("response_mode") === "form_post" && aUrl.searchParams.get("scope") === "name" && !!aUrl.searchParams.get("state"));
let startRes = await hit("/games/api/auth/apple/start", {}, fetcher, { e: { ...env, APPLE_PRIVATE_KEY: "not a key" } });
check("apple start with an unreadable private key is a clean 503", startRes.status === 503 && !startRes.loc && startRes.body.error === "apple login misconfigured");
startRes = await hit("/games/api/auth/google/start", {}, fetcher, { e: { ...env, SERVICE_SECRET: "" } });
check("google start without SERVICE_SECRET is a 503, not a redirect", startRes.status === 503 && !startRes.loc);
startRes = await hit("/games/api/auth/apple/start", {}, fetcher, { e: { DB: env.DB, SERVICE_SECRET: "svc-test" } });
check("apple start with nothing configured is a 503", startRes.status === 503 && !startRes.loc && startRes.body.error === "apple login not configured");

// Google callback
const gGood = await stateOf("google"), aGood = await stateOf("apple");
const gUp = makeUpstream();
const gRes = await hit(googleQuery({ code: "gcode-QX9", state: gGood }), {}, gUp);
const gFrag = fragOf(gRes.loc), gSession = gFrag.get("session") || "";
check("google callback: 302 to the lobby with a googlesession", gRes.status === 302 && gRes.loc.startsWith("https://12sgi.com/games/lobby.html#session=googlesession%3Agoogle-user-1.") && gFrag.get("provider") === "google" && gFrag.get("user") === "Google Tester");
const [gTokCall, gInfoCall] = gUp.calls;
check("google callback: token exchange sends the code, client, secret and callback", gUp.calls.length === 2 && gTokCall.url === "https://oauth2.googleapis.com/token" && gTokCall.init.method === "POST" && gTokCall.init.body.get("client_id") === "google-client" && gTokCall.init.body.get("client_secret") === "google-secret" && gTokCall.init.body.get("grant_type") === "authorization_code" && gTokCall.init.body.get("redirect_uri") === "https://12sgi.com/games/api/auth/google/callback" && gTokCall.init.body.get("code") === "gcode-QX9");
check("google callback: userinfo is read with the access token as bearer", gInfoCall.url === "https://openidconnect.googleapis.com/v1/userinfo" && gInfoCall.init.headers.Authorization === "Bearer google-token");
check("google callback: no secret, token or code reaches the lobby redirect", !/google-secret|google-token|gcode-QX9|svc-test/.test(gRes.loc));
const gLater = await hit(googleQuery({ code: "gcode-QX9", state: gGood }), {}, makeUpstream(), { now: NOW + 300 });
check("google callback: a state is still good five minutes later", gLater.status === 302);
const gSlash = gGood.lastIndexOf(".");
await refusedBeforeUpstream("google: no state", googleQuery({ code: "gcode-QX9" }), {});
await refusedBeforeUpstream("google: garbage state", googleQuery({ code: "gcode-QX9", state: "not-a-state" }), {});
await refusedBeforeUpstream("google: state without a signature", googleQuery({ code: "gcode-QX9", state: enc("google.9999999999.x") }), {});
await refusedBeforeUpstream("google: state with a forged signature", googleQuery({ code: "gcode-QX9", state: gGood.slice(0, gSlash + 1) + "A".repeat(43) }), {});
await refusedBeforeUpstream("google: state minted for apple", googleQuery({ code: "gcode-QX9", state: aGood }), {});
await refusedBeforeUpstream("google: expired state", googleQuery({ code: "gcode-QX9", state: gGood }), {}, { now: NOW + 601 });
await refusedBeforeUpstream("google: no code", googleQuery({ state: gGood }), {});
await refusedBeforeUpstream("google: access denied by the player", googleQuery({ error: "access_denied", state: gGood }), {});
for (const [name, opts, error] of [
  ["a token endpoint error", { googleTokenStatus: 400 }, "google token exchange failed"],
  ["a token reply without access_token", { googleToken: { token_type: "Bearer" } }, "google token exchange failed"],
  ["a token reply with a non-string access_token", { googleToken: { access_token: 12345 } }, "google token exchange failed"],
  ["a token reply that is not JSON", { googleToken: "<html>bad gateway</html>" }, "google token exchange failed"],
  ["a userinfo error", { googleProfileStatus: 401 }, "google profile failed"],
  ["a userinfo reply that is not JSON", { googleProfile: "<html>oops</html>" }, "google profile failed"],
  ["a userinfo reply without sub", { googleProfile: { name: "No Sub" } }, "google profile missing id"],
  ["a userinfo reply with a numeric sub", { googleProfile: { sub: 1234567890123456789012 } }, "google profile missing id"],
  ["a userinfo sub that is not an id", { googleProfile: { sub: "a b/c" } }, "google profile missing id"],
  ["a userinfo sub that is too long", { googleProfile: { sub: "9".repeat(129) } }, "google profile missing id"],
]) {
  const res = await hit(googleQuery({ code: "gcode-QX9", state: gGood }), {}, makeUpstream(opts));
  check("google: " + name + " is a 502 with no session", res.status === 502 && !res.loc && res.body.error === error);
}
for (const [name, display, ok] of [
  ["markup and control characters are removed", "<b>Ana</b>\u0000\u001f\n\u007f", (u) => !/[<>\u0000-\u001f\u007f]/.test(u) && u.includes("Ana")],
  ["a name of only junk falls back", "<>\u0000", (u) => u === "Google player"],
  ["a long name is capped at 40 characters", "N".repeat(100), (u) => u === "N".repeat(40)],
  ["a lone surrogate is dropped and an emoji is kept", "\uD800Ana \uD83C\uDF3A", (u) => u === "Ana \uD83C\uDF3A"],
]) {
  const res = await hit(googleQuery({ code: "gcode-QX9", state: gGood }), {}, makeUpstream({ googleProfile: { sub: "google-user-1", name: display } }));
  check("google: display name " + name, res.status === 302 && ok(fragOf(res.loc).get("user")));
}

// Apple callback
const aUp = makeUpstream({ appleIdToken: goodIdToken });
const aRes = await hit(APPLE_CB, formPost({ code: "acode-Zq7", state: aGood }), aUp);
const aFrag = fragOf(aRes.loc), aSession = aFrag.get("session") || "";
check("apple callback: form_post gets a 302 to the lobby with an applesession", aRes.status === 302 && aRes.loc.startsWith("https://12sgi.com/games/lobby.html#session=applesession%3A001234.") && aFrag.get("provider") === "apple" && aFrag.get("user") === "Apple player");
const [aTokCall, aKeysCall] = aUp.calls;
const [secretHead, secretClaimsPart, secretSig] = aTokCall.init.body.get("client_secret").split(".");
const secretHeader = JSON.parse(Buffer.from(secretHead, "base64url").toString()), secretClaims = JSON.parse(Buffer.from(secretClaimsPart, "base64url").toString());
const secretVerifies = await crypto.subtle.verify({ name: "ECDSA", hash: "SHA-256" }, appleEc.publicKey, Buffer.from(secretSig, "base64url"), new TextEncoder().encode(secretHead + "." + secretClaimsPart));
check("apple callback: client secret is an ES256 JWT for this team, key and Services ID", secretHeader.alg === "ES256" && secretHeader.kid === "KEY123" && secretClaims.iss === "TEAM123" && secretClaims.sub === "apple.services" && secretClaims.aud === "https://appleid.apple.com" && secretClaims.iat === NOW && secretClaims.exp - secretClaims.iat <= 15777000 && secretVerifies);
check("apple callback: token exchange sends the code, client and callback", aUp.calls.length === 2 && aTokCall.url === "https://appleid.apple.com/auth/token" && aTokCall.init.method === "POST" && aTokCall.init.body.get("client_id") === "apple.services" && aTokCall.init.body.get("grant_type") === "authorization_code" && aTokCall.init.body.get("redirect_uri") === "https://12sgi.com/games/api/auth/apple/callback" && aTokCall.init.body.get("code") === "acode-Zq7");
check("apple callback: signing keys come from Apple", aKeysCall.url === "https://appleid.apple.com/auth/keys");
check("apple callback: no secret, token or code reaches the lobby redirect", !/acode-Zq7|TEAM123|KEY123|svc-test/.test(aRes.loc) && !aRes.loc.includes(goodIdToken) && !aRes.loc.includes(aTokCall.init.body.get("client_secret")));
check("apple callback: the session carries the dotted subject", aSession.startsWith("applesession:" + APPLE_SUB + "."));
const crossSite = await hit(APPLE_CB, formPost({ code: "acode-Zq7", state: aGood }, { Origin: "https://appleid.apple.com" }), makeUpstream({ appleIdToken: goodIdToken }));
check("apple callback: Apple's cross-site form_post is accepted", crossSite.status === 302 && crossSite.loc.includes("applesession"));
const aLater = await hit(APPLE_CB, formPost({ code: "acode-Zq7", state: aGood }), makeUpstream({ appleIdToken: goodIdToken }), { now: NOW + 300 });
check("apple callback: a state is still good five minutes later", aLater.status === 302);
const aSlash = aGood.lastIndexOf(".");
await refusedBeforeUpstream("apple: no state", APPLE_CB, formPost({ code: "acode-Zq7" }));
await refusedBeforeUpstream("apple: garbage state", APPLE_CB, formPost({ code: "acode-Zq7", state: "not-a-state" }));
await refusedBeforeUpstream("apple: state without a signature", APPLE_CB, formPost({ code: "acode-Zq7", state: enc("apple.9999999999.x") }));
await refusedBeforeUpstream("apple: state with a forged signature", APPLE_CB, formPost({ code: "acode-Zq7", state: aGood.slice(0, aSlash + 1) + "A".repeat(43) }));
await refusedBeforeUpstream("apple: state minted for google", APPLE_CB, formPost({ code: "acode-Zq7", state: gGood }));
await refusedBeforeUpstream("apple: expired state", APPLE_CB, formPost({ code: "acode-Zq7", state: aGood }), { now: NOW + 601 });
await refusedBeforeUpstream("apple: no code", APPLE_CB, formPost({ state: aGood }));
await refusedBeforeUpstream("apple: player cancelled", APPLE_CB, formPost({ error: "user_cancelled_authorize", state: aGood }));
await refusedBeforeUpstream("apple: a body that is not a form", APPLE_CB, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ code: "x", state: aGood }) });
const aMis = makeUpstream({ appleIdToken: goodIdToken });
const aMisRes = await hit(APPLE_CB, formPost({ code: "acode-Zq7", state: aGood }), aMis, { e: { ...env, APPLE_PRIVATE_KEY: "not a key" } });
check("apple callback with an unreadable private key is a clean 503 before any upstream call", aMisRes.status === 503 && !aMisRes.loc && aMis.calls.length === 0 && aMisRes.body.error === "apple login misconfigured");

const badTokens = [
  ["a signature from another key", await signIdToken(otherRsa.privateKey, appleHeader, appleClaims())],
  ["the wrong audience", await signIdToken(appleRsa.privateKey, appleHeader, appleClaims({ aud: "someone.else" }))],
  ["the wrong issuer", await signIdToken(appleRsa.privateKey, appleHeader, appleClaims({ iss: "https://accounts.google.com" }))],
  ["an expired token", await signIdToken(appleRsa.privateKey, appleHeader, appleClaims({ exp: NOW - 1 }))],
  ["no expiry", await signIdToken(appleRsa.privateKey, appleHeader, appleClaims({ exp: undefined }))],
  ["a string expiry", await signIdToken(appleRsa.privateKey, appleHeader, appleClaims({ exp: String(NOW + 600) }))],
  ["no subject", await signIdToken(appleRsa.privateKey, appleHeader, appleClaims({ sub: undefined }))],
  ["an empty subject", await signIdToken(appleRsa.privateKey, appleHeader, appleClaims({ sub: "" }))],
  ["a numeric subject", await signIdToken(appleRsa.privateKey, appleHeader, appleClaims({ sub: 12345 }))],
  ["alg HS256", await signIdToken(appleRsa.privateKey, { ...appleHeader, alg: "HS256" }, appleClaims())],
  ["alg none that is signed anyway", await signIdToken(appleRsa.privateKey, { ...appleHeader, alg: "none" }, appleClaims())],
  ["alg none with no signature", enc({ alg: "none", kid: "apple-kid-1" }) + "." + enc(appleClaims()) + "."],
  ["an unknown key id", await signIdToken(appleRsa.privateKey, { ...appleHeader, kid: "unknown" }, appleClaims())],
  ["no key id", await signIdToken(appleRsa.privateKey, { alg: "RS256" }, appleClaims())],
  ["a fourth segment", goodIdToken + ".extra"],
  ["a token that is not a JWT", "not-a-jwt"],
  ["segments that are not base64url JSON", "@@@.@@@.@@@"],
];
for (const [name, token] of badTokens) {
  const res = await hit(APPLE_CB, formPost({ code: "acode-Zq7", state: aGood }), makeUpstream({ appleIdToken: token }));
  check("apple: " + name + " is a 502 with no session", res.status === 502 && !res.loc && res.body.error === "apple identity verification failed");
}
for (const [name, opts, error] of [
  ["a token endpoint error", { appleTokenStatus: 400, appleIdToken: goodIdToken }, "apple token exchange failed"],
  ["a token reply that is not JSON", { appleToken: "<html>oops</html>" }, "apple identity verification failed"],
  ["a token reply without an id_token", { appleToken: {} }, "apple identity verification failed"],
  ["a key endpoint error", { appleIdToken: goodIdToken, jwksStatus: 500 }, "apple identity verification failed"],
  ["a key reply that is not JSON", { appleIdToken: goodIdToken, jwks: "<html>oops</html>" }, "apple identity verification failed"],
  ["a key reply without the signing key", { appleIdToken: goodIdToken, jwks: { keys: [{ ...appleJwk, kid: "someone-else" }] } }, "apple identity verification failed"],
  ["a key reply with no keys at all", { appleIdToken: goodIdToken, jwks: {} }, "apple identity verification failed"],
  ["an unreachable key endpoint", { appleIdToken: goodIdToken, throwOn: "/auth/keys" }, "apple identity verification failed"],
]) {
  const res = await hit(APPLE_CB, formPost({ code: "acode-Zq7", state: aGood }), makeUpstream(opts));
  check("apple: " + name + " is a 502 with no session", res.status === 502 && !res.loc && res.body.error === error);
}
for (const [name, path, init] of [
  ["google", googleQuery({ code: "gcode-QX9", state: gGood }), {}],
  ["apple", APPLE_CB, formPost({ code: "acode-Zq7", state: aGood })],
]) {
  const res = await hit(path, init, makeUpstream({ throwOn: name === "google" ? "oauth2.googleapis.com" : "/auth/token" }));
  check(name + ": an unreachable token endpoint is a generic error with no session and no detail", res.status >= 500 && !res.loc && !JSON.stringify(res.body).includes("secret-detail"));
}

// Sessions from the callbacks work on the Circle API, and nothing weaker does
const gCircle = await call("/games/api/circles/create", post(gSession, { name: "Google Circle" }));
check("google session creates a circle owned by google:<sub>", gCircle.status === 200 && gCircle.body.circle.owner === "google:google-user-1" && gCircle.body.circle.mine === true);
const aJoin = await call("/games/api/circles/join", post(aSession, { code: gCircle.body.circle.code }));
check("apple session with a dotted subject joins it", aJoin.status === 200 && aJoin.body.circle.members === 2 && aJoin.body.circle.mine === false);
const aList = await call("/games/api/circles/me", { headers: bearer(aSession) });
check("apple session lists the circle it joined", aList.status === 200 && aList.body.circles.length === 1 && aList.body.circles[0].code === gCircle.body.circle.code);
const aOwn = await call("/games/api/circles/create", post(aSession, { name: "Apple Circle" }));
check("apple session creates a circle owned by apple:<sub>", aOwn.status === 200 && aOwn.body.circle.owner === "apple:" + APPLE_SUB);
const aMe = await call("/games/api/konane/me", { headers: bearer(aSession) });
check("apple session identifies as apple:<sub> on a game route", aMe.status === 200 && aMe.body.logged_in === true && aMe.body.who === "apple:" + APPLE_SUB);
const gWeek = await handle(req("/games/api/circles/me", { headers: bearer(gSession) }), env, fetcher, NOW + 29 * 24 * 3600);
check("google session still works 29 days later", gWeek.status === 200);
const refusedSession = async (label, token, { e = env, now = NOW } = {}) => {
  const res = await handle(req("/games/api/circles/me", { headers: bearer(token) }), e, fetcher, now);
  check(label + " is refused with 401", res.status === 401);
};
const tamperSig = (token) => { const at = token.lastIndexOf(".") + 1; return token.slice(0, at) + (token[at] === "A" ? "B" : "A") + token.slice(at + 1); };
await refusedSession("google session with a tampered signature", tamperSig(gSession));
await refusedSession("apple session with a tampered signature", tamperSig(aSession));
await refusedSession("google session with a swapped identity", gSession.replace("google-user-1", "google-user-2"));
await refusedSession("apple session with a swapped identity", aSession.replace(APPLE_SUB, "001234.ffffffffffffffffffffffffffffffff.0123"));
await refusedSession("google session presented as an apple session", "applesession:" + gSession.slice("googlesession:".length));
await refusedSession("apple session presented as a google session", "googlesession:" + aSession.slice("applesession:".length));
await refusedSession("google session after it expired", gSession, { now: NOW + 31 * 24 * 3600 });
await refusedSession("apple session after it expired", aSession, { now: NOW + 31 * 24 * 3600 });
await refusedSession("google session under a different service secret", gSession, { e: { ...env, SERVICE_SECRET: "svc-other" } });
await refusedSession("google session when SERVICE_SECRET is unset", gSession, { e: { ...env, SERVICE_SECRET: "" } });
for (const junk of ["googlesession:", "googlesession:..", "googlesession:a.b", "googlesession:a.99999999999999.AAAA", "applesession:x.y.z", "applesession:....", "googlesession:" + "a".repeat(200) + ".9999999999.AAAA", "igsession:", "igsession:1.9999999999.%%%", "igsession:1.abc.AAAA"]) {
  await refusedSession("malformed token " + JSON.stringify(junk.slice(0, 40)), junk);
}
for (const raw of ["google:google-user-1", "apple:" + APPLE_SUB, "ig:987654321", "king:abcdef0123456789abcd"]) {
  await refusedSession("identity string " + raw.slice(0, 20) + " used as a token", raw);
}

// Guests: refused when the owner sets FB_UNVERIFIED_GUESTS=off, while signed-in players are unaffected
const guestOn = await call("/games/api/konane/me", { headers: bearer("fb:111") });
check("guests on (the default): the guest name is accepted", guestOn.status === 200 && guestOn.body.logged_in === true && guestOn.body.who === "fb:111");
const strictEnv = { ...env, FB_UNVERIFIED_GUESTS: "off" };
const strict = async (path, init) => { const res = await handle(req(path, init), strictEnv, fetcher, NOW); return { status: res.status, body: await res.json().catch(() => null) }; };
let stRes = await strict("/games/api/konane/me", { headers: bearer("fb:111") });
check("guests off: a guest name is not logged in", stRes.status === 200 && stRes.body.logged_in === false);
stRes = await strict("/games/api/konane/match/new", post("fb:111", {}));
check("guests off: a guest cannot start a table", stRes.status === 401);
stRes = await strict("/games/api/circles/create", post("fb:111", { name: "Guest Circle" }));
check("guests off: a guest cannot create a circle", stRes.status === 401);
stRes = await strict("/games/api/circles/me", { headers: bearer("fb:111") });
check("guests off: a guest cannot list circles", stRes.status === 401);
stRes = await strict("/games/api/konane/me", { headers: bearer(konaneTok) });
check("guests off: a signed Facebook player still logs in", stRes.status === 200 && stRes.body.logged_in === true && stRes.body.who === "fb:999");
const igNowCb = await handle(new Request("https://12sgi.com/games/api/auth/instagram/callback?code=abc"), env, igFetcher, NOW);
const igNow = decodeURIComponent((igNowCb.headers.get("location") || "").split("igsession=")[1].split("&")[0]);
for (const [label, token, who] of [["google", gSession, "google:google-user-1"], ["apple", aSession, "apple:" + APPLE_SUB], ["instagram", igNow, "ig:987654321"]]) {
  stRes = await strict("/games/api/konane/me", { headers: bearer(token) });
  check("guests off: a " + label + " session still logs in", stRes.status === 200 && stRes.body.logged_in === true && stRes.body.who === who);
  stRes = await strict("/games/api/circles/me", { headers: bearer(token) });
  check("guests off: a " + label + " session still reaches circles", stRes.status === 200);
}

// Readiness: booleans only, so the owner can see what is set without any value being shown
const provOf = async (e, init) => { const res = await handle(req("/games/api/auth/providers", init), e, fetcher, NOW); return { status: res.status, body: await res.json().catch(() => null), headers: res.headers }; };
let pvRes = await provOf(env);
check("providers: every provider reads ready when everything is set", pvRes.status === 200 && pvRes.body.ok === true && pvRes.body.providers.google === true && pvRes.body.providers.apple === true && pvRes.body.providers.instagram === true && pvRes.body.guests === true);
check("providers: the answer is not cached", pvRes.headers.get("cache-control") === "no-store");
check("providers: no setting value appears in the answer", !/google-client|google-secret|apple\.services|TEAM123|KEY123|PRIVATE KEY|svc-test|igsecret|igapp123/.test(JSON.stringify(pvRes.body)));
pvRes = await provOf({ DB: env.DB });
check("providers: nothing set reads every provider not ready", pvRes.body.providers.google === false && pvRes.body.providers.apple === false && pvRes.body.providers.instagram === false);
pvRes = await provOf({ ...env, SERVICE_SECRET: "" });
check("providers: without SERVICE_SECRET no provider is ready", pvRes.body.providers.google === false && pvRes.body.providers.apple === false && pvRes.body.providers.instagram === false);
pvRes = await provOf({ ...env, APPLE_PRIVATE_KEY: "not a key" });
check("providers: an unreadable Apple key reads apple not ready and leaves google ready", pvRes.body.providers.apple === false && pvRes.body.providers.google === true);
pvRes = await provOf({ ...env, APPLE_KEY_ID: "" });
check("providers: a missing Apple setting reads apple not ready", pvRes.body.providers.apple === false);
pvRes = await provOf({ ...env, GOOGLE_CLIENT_SECRET: "" });
check("providers: a missing Google setting reads google not ready", pvRes.body.providers.google === false && pvRes.body.providers.apple === true);
pvRes = await provOf(strictEnv);
check("providers: guests off is reported", pvRes.body.guests === false);
pvRes = await provOf(env, { method: "POST" });
check("providers: POST is a 405", pvRes.status === 405);

console.log(`\n${pass} passed, ${failCount} failed`);
process.exit(failCount ? 1 : 0);
