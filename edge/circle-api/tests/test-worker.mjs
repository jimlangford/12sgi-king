// Local tests for worker-v12.mjs with an in-memory mock D1. Run: node test-worker-v2.mjs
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

const _db = mockDB(); const env = { DB: _db, _matches: _db._matches, FB_APP_SECRET: "konane-secret", FB_APP_SECRET_WEIQI: "weiqi-secret", FB_APP_SECRET_WEBLOGIN: "weblogin-secret", SERVICE_SECRET: "svc-test", IG_APP_ID: "igapp123", IG_APP_SECRET: "igsecret", GOOGLE_CLIENT_ID: "google-client", GOOGLE_CLIENT_SECRET: "google-secret", APPLE_CLIENT_ID: "apple.services", APPLE_TEAM_ID: "TEAM123", APPLE_KEY_ID: "KEY123", APPLE_PRIVATE_KEY: "test-key" };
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

console.log(`\n${pass} passed, ${failCount} failed`);
process.exit(failCount ? 1 : 0);
