import { LOBBY_HTML } from "./lobby-html.mjs";
// TribeGameStudios circle multiplayer API at the Cloudflare edge: https://12sgi.com/games/api/<game>/...
// Contract: game_studio/circle_core.js. Matches live in D1. Game state is an opaque string; rules stay in the client.
// Only the six routes below are answered here; every other path goes to the site's own server unchanged.

const SEATS = { konane: 2, weiqi: 2, sage: 4, mahjong: 2 };   // how many may join
// Game modes (Clash-style queues). Solo modes never create matches — the
// client opens the game directly. Multiplayer modes are separate queues.
const MODES = {
  konane: ["classic", "quick"],
  weiqi: ["w9", "w13", "w19"],
  mahjong: ["match"],
  sage: ["coop"],
};
const DEFAULT_MODE = { konane: "classic", weiqi: "w9", mahjong: "match", sage: "coop" };
const validMode = (game, m) => (MODES[game] || []).includes(m) ? m : DEFAULT_MODE[game];
const NEEDS = { konane: 2, weiqi: 2, sage: 1, mahjong: 2 };   // how many must be present before a turn counts
// Exact origins only (owner 2026-11-29). The first one is where this Facebook Instant Game is served from.
const ORIGINS = [
  "https://apps-4410639039148905.apps.fbsbx.com",   // Konane
  "https://apps-1659992322447645.apps.fbsbx.com",   // Weiqi
  "https://apps-29793816056972490.apps.fbsbx.com",  // SAGE Mahjong
  "https://apps-2351124301958814.apps.fbsbx.com",   // SAGE
  "https://apps-1161248940167894.apps.fbsbx.com",   // 54 Nodes (entitlement calls)
  "https://facebook.com", "https://www.facebook.com", "https://apps.facebook.com", "https://12sgi.com", "https://www.12sgi.com",
  "https://elementlotus.com", "https://www.elementlotus.com",
];
const ROUTE = /^\/games\/api\/(konane|sage|weiqi|mahjong)\/(me|lobby|rating|points|points\/report|match|match\/new|match\/join|match\/turn|match\/finish)$/;
const METHOD = { me: "GET", lobby: "GET", match: "GET", rating: "GET", points: "GET", "points/report": "POST", "match/new": "POST", "match/join": "POST", "match/turn": "POST", "match/finish": "POST" };
const POINTS_PER_EARNED = 1;        // 1 point per unit earned in SAGE
const MAX_POINTS_PER_REPORT = 500;  // anti-farm cap per reported session
const START_TROPHIES = 1000, WIN_TROPHIES = 25, LOSS_TROPHIES = 15;
const ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789";
const FB_GUEST = /^fb:[A-Za-z0-9_-]{1,64}$/;
const FB_SIGNED = /^fbsig:([A-Za-z0-9_-]{16,128}={0,2})\.([A-Za-z0-9_-]{16,1800}={0,2})$/;
const SIGNED_FOR_SECONDS = 24 * 3600;     // how old a Facebook signature may be
const CLOCK_SLACK_SECONDS = 300;
const MAX_STATE_BYTES = 256 * 1024;
const MAX_BODY_BYTES = 600 * 1024;
const LOBBY_SECONDS = 24 * 3600;
const KEEP_SECONDS = 7 * 24 * 3600;
const MAX_NEW_PER_DAY = 40;
const KING_TENANT = "tribegamestudios";

function corsHeaders(request) {
  const origin = request.headers.get("Origin");
  const headers = {
    "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
    "Access-Control-Allow-Headers": "Authorization, Content-Type",
    Vary: "Origin",
  };
  if (origin && ORIGINS.includes(origin)) headers["Access-Control-Allow-Origin"] = origin;
  return headers;
}

const reply = (status, body) =>
  new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff" },
  });
const fail = (status, error) => reply(status, { ok: false, error });

async function sha256Hex(text) {
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
  return [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

// A King session is checked by its issuer. The token is sent only there; it is never stored or logged here.
async function kingPlayer(token, env, fetcher) {
  if (!env.KING_INTROSPECT_URL || !env.KING_SERVICE_TOKEN) return null;
  const res = await fetcher(env.KING_INTROSPECT_URL, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Service-Token": env.KING_SERVICE_TOKEN },
    body: JSON.stringify({ token }),
    signal: AbortSignal.timeout(4000),
  });
  if (!res.ok) throw new Error("sign-in service unavailable");
  const data = await res.json();
  const claims = data && data.active ? data.claims || {} : null;
  if (!claims || !claims.sub) return null;
  const member = claims.role === "RegisteredUser" && claims.tenant_id === KING_TENANT;
  if (claims.role !== "Owner" && !member) return null;
  return "king:" + (await sha256Hex(String(claims.sub))).slice(0, 20);   // never an email address
}

const fromBase64Url = (text) =>
  Uint8Array.from(atob(text.replace(/-/g, "+").replace(/_/g, "/")), (c) => c.charCodeAt(0));

// Per-app secrets (v2): each Instant Game app has its own secret. The game in the route
// selects FB_APP_SECRET_<GAME> (e.g. FB_APP_SECRET_WEIQI); FB_APP_SECRET remains the
// fallback (Konane's secret lives there today), so existing deployments keep working.
const APP_SECRET_ENV = { konane: "FB_APP_SECRET_KONANE", weiqi: "FB_APP_SECRET_WEIQI", mahjong: "FB_APP_SECRET_MAHJONG", sage: "FB_APP_SECRET_SAGE", nodes: "FB_APP_SECRET_NODES" };
function appSecret(env, game) {
  const named = game && APP_SECRET_ENV[game] ? env[APP_SECRET_ENV[game]] : null;
  return named || env.FB_APP_SECRET || null;
}
// Web-lobby Facebook Login uses a separate Meta app (ElementLotus Lobby);
// its signed requests verify against FB_APP_SECRET_WEBLOGIN. Try the
// per-game secret first, then the web-login secret.
function appSecrets(env, game) {
  const list = [];
  const primary = appSecret(env, game);
  if (primary) list.push(primary);
  if (env.FB_APP_SECRET_WEBLOGIN && env.FB_APP_SECRET_WEBLOGIN !== primary) list.push(env.FB_APP_SECRET_WEBLOGIN);
  return list;
}

// Proof from Facebook: "fbsig:<signature>.<payload>", the string from FBInstant getSignedPlayerInfoAsync().
// The signature is HMAC-SHA256 of the payload text with the app secret (a Worker secret, never in this file).
async function signedPlayer(token, env, now, game) {
  const parts = FB_SIGNED.exec(token);
  const secrets = appSecrets(env, game);
  if (!parts || !secrets.length) return null;
  let claims;
  try {
    claims = JSON.parse(new TextDecoder().decode(fromBase64Url(parts[2])));
  } catch {
    return null;                                            // not base64 or not JSON
  }
  let genuine = false;
  for (const secret of secrets) {
    try {
      const key = await crypto.subtle.importKey("raw", new TextEncoder().encode(secret),
        { name: "HMAC", hash: "SHA-256" }, false, ["verify"]);
      if (await crypto.subtle.verify("HMAC", key, fromBase64Url(parts[1]), new TextEncoder().encode(parts[2]))) { genuine = true; break; }
    } catch { /* try next secret */ }
  }
  if (!genuine) return null;
  if (!claims || claims.algorithm !== "HMAC-SHA256" || !Number.isFinite(claims.issued_at)) return null;
  if (claims.issued_at < now - SIGNED_FOR_SECONDS || claims.issued_at > now + CLOCK_SLACK_SECONDS) return null;
  // Instant Games signed requests carry player_id; Facebook Login signed
  // requests carry user_id (Meta signed-request docs). Accept either.
  const rawId = claims.player_id != null ? claims.player_id : claims.user_id;
  const player = "fb:" + String(rawId);
  return (typeof rawId === "string" || typeof rawId === "number") && FB_GUEST.test(player) ? player : null;
}

// "fb:<playerId>" is a guest name, not proof. It stops working for a player who has once signed in with proof,
// and for everyone when FB_UNVERIFIED_GUESTS is "off".
async function identify(request, env, fetcher, now, game, allowGuest = true) {
  const found = /^Bearer\s+(\S+)$/i.exec(request.headers.get("Authorization") || "");
  if (!found) return null;
  const token = found[1];
  if (token.startsWith("fbsig:")) {
    const player = await signedPlayer(token, env, now, game);
    if (player) {
      await env.DB.prepare("INSERT OR IGNORE INTO verified_players (id, first_verified) VALUES (?, ?)").bind(player, now).run();
    }
    return player;
  }
  if (token.startsWith("fb:")) {
    if (!allowGuest || !FB_GUEST.test(token) || env.FB_UNVERIFIED_GUESTS === "off") return null;
    const proven = await env.DB.prepare("SELECT id FROM verified_players WHERE id = ?").bind(token).first();
    return proven ? null : token;
  }
  if (token.startsWith("igsession:")) return igSessionPlayer(token, env, now);
  if (token.startsWith("googlesession:") || token.startsWith("applesession:")) return providerSessionPlayer(token, env, now);
  return kingPlayer(token, env, fetcher);
}

function view(row, me) {
  const players = JSON.parse(row.players);
  const seat = players.indexOf(me);
  return {
    ok: true, id: row.id, code: row.code, players, seat, rev: row.rev, state: row.state ?? null,
    your_turn: seat === row.turn_seat, turn_of: players[row.turn_seat] ?? null,
  };
}

const byId = (db, game, id, since) =>
  db.prepare("SELECT * FROM matches WHERE id = ? AND game = ? AND updated >= ?").bind(id, game, since).first();
const byCode = (db, game, code, since) =>
  db.prepare("SELECT * FROM matches WHERE game = ? AND code = ? AND updated >= ?").bind(game, code, since).first();

async function trophiesOf(db, game, player, mode) {
  const m = mode || DEFAULT_MODE[game];
  const row = await db.prepare("SELECT trophies FROM player_ratings_mode WHERE player = ? AND game = ? AND mode = ?").bind(player, game, m).first();
  if (row) return row.trophies;
  if (m === DEFAULT_MODE[game]) { // legacy per-game rating seeds the default mode
    const legacy = await db.prepare("SELECT trophies FROM player_ratings WHERE player = ? AND game = ?").bind(player, game).first();
    if (legacy) return legacy.trophies;
  }
  return START_TROPHIES;
}

async function lobby(db, game, me, now, mode) {
  const { results } = await db
    .prepare("SELECT code, players, mode FROM matches WHERE game = ? AND mode = ? AND player_count < 2 AND created >= ? ORDER BY created DESC LIMIT 60")
    .bind(game, mode, now - LOBBY_SECONDS).all();
  const matches = [];
  for (const row of results) {
    const players = JSON.parse(row.players);
    if (!players.includes(me)) matches.push({ code: row.code, players: players.length, mode: row.mode, trophies: await trophiesOf(db, game, players[0], mode) });
  }
  return reply(200, { ok: true, mode, matches: matches.slice(0, 25), my_trophies: await trophiesOf(db, game, me, mode) });
}

async function rating(db, game, me, mode) {
  const row = await db.prepare("SELECT trophies, wins, losses FROM player_ratings_mode WHERE player = ? AND game = ? AND mode = ?").bind(me, game, mode).first();
  if (row) return reply(200, { ok: true, mode, trophies: row.trophies, wins: row.wins, losses: row.losses });
  if (mode === DEFAULT_MODE[game]) {
    const legacy = await db.prepare("SELECT trophies, wins, losses FROM player_ratings WHERE player = ? AND game = ?").bind(me, game).first();
    if (legacy) return reply(200, { ok: true, mode, trophies: legacy.trophies, wins: legacy.wins, losses: legacy.losses });
  }
  return reply(200, { ok: true, mode, trophies: START_TROPHIES, wins: 0, losses: 0 });
}

// Points: one stewardship currency across all games. SAGE score() converts
// at score/1000 (legacy {earned}); other games report unit counts converted
// by POINT_RATES. Every report is weighted by tonight's kaulana mahina
// multiplier — SAGE's own moonWindow curve — computed server-side from the
// lunar age so clients never self-report the multiplier. Capped per
// session; idempotent per sessionRef.
const POINT_RATES = {
  konane: { captures: 5, win: 50 },
  weiqi: { win: 50, margin: 1 },
  mahjong: { pairs: 10, win: 50 },
  sage: { moons: 10 },
  nodes: { mastered: 10, all54: 250 },
  hina: { journal: 20 },
};
const SYNODIC = 29.530588853;
const NEW_MOON_EPOCH = Date.UTC(2000, 0, 6, 18, 14) / 1000; // known new moon
function moonInfo(nowSec) {
  const age = ((nowSec - NEW_MOON_EPOCH) % (SYNODIC * 86400)) / 86400;
  const po = Math.min(30, Math.floor(age) + 1);              // tonight's pō 1..30
  const sageMoon = Math.max(1, Math.min(13, Math.ceil(po / 30 * 13)));
  const multiplier = Math.round((1.0 + 0.10 * (1 - Math.abs((sageMoon - 7) / 7.0))) * 1000) / 1000;
  const anahulu = po <= 10 ? "Hoʻonui" : po <= 20 ? "Poepoe" : "ʻEmi";
  return { po, sageMoon, multiplier, anahulu };
}

async function pointsGet(db, me) {
  const row = await db.prepare("SELECT points, earned_total FROM player_points WHERE player = ?").bind(me).first();
  return reply(200, { ok: true, points: row ? row.points : 0, earned_total: row ? row.earned_total : 0 });
}

async function pointsReport(db, me, body, now) {
  const sessionRef = String(body.sessionRef || "").slice(0, 80);
  if (!sessionRef) return fail(400, "bad_request");
  // Base points: legacy SAGE {earned} = score()/1000 (POINTS_PER_EARNED),
  // or {game, units:{...}} converted by POINT_RATES.
  let base = 0, earnedRaw = 0;
  if (body.units && typeof body.units === "object") {
    const rates = POINT_RATES[String(body.game || "")];
    if (!rates) return fail(400, "bad_request");
    for (const [k, rate] of Object.entries(rates)) {
      const n = Math.floor(Number(body.units[k]));
      if (Number.isFinite(n) && n > 0) { base += n * rate; earnedRaw += n; }
    }
    if (body.game === "weiqi" && base > 100) base = 100; // win 50 + margin cap 50
  } else {
    earnedRaw = Math.floor(Number(body.earned));
    if (!Number.isFinite(earnedRaw) || earnedRaw < 0) return fail(400, "bad_request");
    base = earnedRaw * POINTS_PER_EARNED;
  }
  const moon = moonInfo(now);
  const pts = Math.min(Math.round(base * moon.multiplier), MAX_POINTS_PER_REPORT);
  const ins = await db.prepare("INSERT OR IGNORE INTO points_reports (session_ref, player, earned, points, created) VALUES (?, ?, ?, ?, ?)")
    .bind(sessionRef, me, earnedRaw, pts, now).run();
  if (ins.meta.changes !== 1) {
    const row = await db.prepare("SELECT points FROM player_points WHERE player = ?").bind(me).first();
    return reply(200, { ok: true, duplicate: true, points: row ? row.points : 0, moon });
  }
  await db.prepare(
    "INSERT INTO player_points (player, points, earned_total, updated) VALUES (?, ?, ?, ?) " +
    "ON CONFLICT(player) DO UPDATE SET points = points + ?, earned_total = earned_total + ?, updated = ?")
    .bind(me, pts, earnedRaw, now, pts, earnedRaw, now).run();
  const row = await db.prepare("SELECT points, earned_total FROM player_points WHERE player = ?").bind(me).first();
  return reply(200, { ok: true, added: pts, base, points: row.points, earned_total: row.earned_total, moon });
}

// Report a finished match. Either seated player may report; the first
// report settles it (state JSON gains {finished:true, winner:<player>}).
// Winner +25 trophies, other seated players -15 (floor 0).
async function finish(db, game, me, body, now) {
  const row = await byId(db, game, String(body.id || ""), now - KEEP_SECONDS);
  const players = row ? JSON.parse(row.players) : [];
  if (!row || !players.includes(me)) return fail(404, "match not found");
  let st = {};
  try { st = row.state ? JSON.parse(row.state) : {}; } catch { st = {}; }
  if (st && st.finished) return reply(200, { ok: true, finished: true, winner: st.winner, my_trophies: await trophiesOf(db, game, me, row.mode || DEFAULT_MODE[game]) });
  const winner = players[Number(body.winnerSeat)];
  if (!winner) return fail(400, "bad winnerSeat");
  st = { ...(typeof st === "object" ? st : {}), finished: true, winner };
  const done = await db.prepare("UPDATE matches SET state = ?, updated = ? WHERE id = ? AND rev = ?")
    .bind(JSON.stringify(st), now, row.id, row.rev).run();
  if (done.meta.changes !== 1) return fail(409, "stale — refresh");
  for (const p of players) {
    const delta = p === winner ? WIN_TROPHIES : -LOSS_TROPHIES;
    await db.prepare(
      "INSERT INTO player_ratings_mode (player, game, mode, trophies, wins, losses, updated) VALUES (?, ?, ?, ?, ?, ?, ?) " +
      "ON CONFLICT(player, game, mode) DO UPDATE SET trophies = MAX(0, trophies + ?), wins = wins + ?, losses = losses + ?, updated = ?")
      .bind(p, game, row.mode || DEFAULT_MODE[game], START_TROPHIES + delta, p === winner ? 1 : 0, p === winner ? 0 : 1, now, delta, p === winner ? 1 : 0, p === winner ? 0 : 1, now).run();
  }
  // Daily moon chest: winner's first win of the Hawaiʻi day earns +50 points.
  let chest = 0;
  const day = new Date((now - 10 * 3600) * 1000).toISOString().slice(0, 10); // HST = UTC-10
  const claimed = await db.prepare("INSERT OR IGNORE INTO daily_chests (player, day, created) VALUES (?, ?, ?)").bind(winner, day, now).run();
  if (claimed.meta.changes === 1) {
    chest = 50;
    await db.prepare(
      "INSERT INTO player_points (player, points, earned_total, updated) VALUES (?, ?, 0, ?) " +
      "ON CONFLICT(player) DO UPDATE SET points = points + ?, updated = ?")
      .bind(winner, chest, now, chest, now).run();
  }
  return reply(200, { ok: true, finished: true, winner, chest, my_trophies: await trophiesOf(db, game, me, row.mode || DEFAULT_MODE[game]) });
}

async function create(db, game, me, now, mode) {
  await db.prepare("DELETE FROM matches WHERE updated < ?").bind(now - KEEP_SECONDS).run();
  const made = await db.prepare("SELECT COUNT(*) AS n FROM matches WHERE creator = ? AND created >= ?")
    .bind(me, now - LOBBY_SECONDS).first();
  if (made.n >= MAX_NEW_PER_DAY) return fail(429, "too many circles today");
  for (let attempt = 0; attempt < 5; attempt++) {
    const bytes = crypto.getRandomValues(new Uint8Array(6));
    const code = [...bytes].map((b) => ALPHABET[b % ALPHABET.length]).join("");
    const id = crypto.randomUUID().replaceAll("-", "").slice(0, 24);
    const done = await db.prepare(
      "INSERT OR IGNORE INTO matches (id, game, code, creator, players, player_count, turn_seat, rev, state, created, updated, mode) " +
      "VALUES (?, ?, ?, ?, ?, 1, 0, 0, NULL, ?, ?, ?)").bind(id, game, code, me, JSON.stringify([me]), now, now, mode).run();
    if (done.meta.changes === 1) return reply(200, view(await byId(db, game, id, 0), me));
  }
  return fail(503, "could not open a circle, try again");
}

async function join(db, game, me, body, now) {
  const code = String(body.code || "").trim().toUpperCase();
  for (let attempt = 0; attempt < 3; attempt++) {
    const row = await byCode(db, game, code, now - KEEP_SECONDS);
    if (!row) return fail(404, "match not found");
    const players = JSON.parse(row.players);
    if (players.includes(me)) return reply(200, view(row, me));
    if (players.length >= SEATS[game]) break;
    players.push(me);
    const done = await db.prepare("UPDATE matches SET players = ?, player_count = ?, updated = ? WHERE id = ? AND player_count = ?")
      .bind(JSON.stringify(players), players.length, now, row.id, players.length - 1).run();
    if (done.meta.changes === 1) return reply(200, view(await byId(db, game, row.id, 0), me));
  }
  return fail(409, "that circle has filled");
}

async function turn(db, game, me, body, now) {
  if (typeof body.state !== "string") return fail(400, "state must be a string");
  if (new TextEncoder().encode(body.state).length > MAX_STATE_BYTES) return fail(413, "state too large");
  const row = await byId(db, game, String(body.id || ""), now - KEEP_SECONDS);
  const players = row ? JSON.parse(row.players) : [];
  if (!row || !players.includes(me)) return fail(404, "match not found");
  const stale = () => fail(409, "stale turn — refresh");
  if (body.rev !== row.rev) return stale();
  if (players.length < NEEDS[game]) return fail(409, "waiting for a friend to join");
  if (players[row.turn_seat] !== me) return fail(409, "not your turn — the circle waits");
  const done = await db.prepare("UPDATE matches SET state = ?, rev = rev + 1, turn_seat = ?, updated = ? WHERE id = ? AND rev = ?")
    .bind(body.state, (row.turn_seat + 1) % players.length, now, row.id, row.rev).run();
  if (done.meta.changes !== 1) return stale();
  return reply(200, view(await byId(db, game, row.id, 0), me));
}

async function api(request, env, game, action, url, fetcher, now) {
  if (request.method !== METHOD[action]) return fail(405, "method not allowed");
  let me = null;
  try {
    me = await identify(request, env, fetcher, now, game);
  } catch {
    if (action !== "me") return fail(503, "sign-in service unavailable");
  }
  if (action === "me") return reply(200, { ok: true, logged_in: !!me, who: me });
  if (!me) return fail(401, "sign in required");
  if (action === "points") return pointsGet(env.DB, me);
  if (action === "rating") return rating(env.DB, game, me, validMode(game, url.searchParams.get("mode") || ""));
  if (action === "lobby") return lobby(env.DB, game, me, now, validMode(game, url.searchParams.get("mode") || ""));
  if (action === "match") {
    const row = await byId(env.DB, game, url.searchParams.get("id") || "", now - KEEP_SECONDS);
    if (!row || !JSON.parse(row.players).includes(me)) return fail(404, "match not found");
    return reply(200, view(row, me));
  }
  if (action === "match/new") return create(env.DB, game, me, now, validMode(game, url.searchParams.get("mode") || ""));
  if (Number(request.headers.get("Content-Length") || 0) > MAX_BODY_BYTES) return fail(413, "request too large");
  let body;
  try {
    body = await request.json();
  } catch {
    return fail(400, "invalid request");
  }
  if (!body || typeof body !== "object") return fail(400, "invalid request");
  if (action === "points/report") return pointsReport(env.DB, me, body, now);
  if (action === "match/finish") return finish(env.DB, game, me, body, now);
  return action === "match/join" ? join(env.DB, game, me, body, now) : turn(env.DB, game, me, body, now);
}

// ---- Entitlement (spec: studio-tier-backend-spec.md §2/§3/§6) ----
// Pass codes are stored only as SHA-256 hashes. Plaintext is returned once by
// issue and never logged. Tiers: P=PACK, K=KAHU, S=STUDIO. Passes are
// time-boxed, never auto-bill; expiry is the end of the paid period.
const TIERS = { P: "PACK", K: "KAHU", S: "STUDIO", N: "NOADS" };
const TIER_RANK = { FREE: 0, NOADS: 1, KAHU: 2, PACK: 3, STUDIO: 4 };
// Every paid pass is ad-free (owner 2026-12-10: "no ads for them" -- Kahu Supporters and up).
const AD_FREE = new Set(["N", "K", "P", "S"]);
const ENT_ROUTE = /^\/games\/api\/entitlement\/(validate|me|issue|revoke)$/;
const CIRCLE_ROUTE = /^\/games\/api\/circles\/(create|join|me)$/;
const IG_ROUTE = /^\/games\/api\/auth\/instagram\/(start|callback)$/;
const PROVIDER_ROUTE = /^\/games\/api\/auth\/(google|apple)\/(start|callback)$/;
const PROVIDERS_ROUTE = /^\/games\/api\/auth\/providers$/;
const IG_REDIRECT = "https://12sgi.com/games/api/auth/instagram/callback";
// Apple's stable user id ("sub") is dotted, like 001234.<32 hex>.0123, so provider ids allow dots.
// The session token is parsed from the right (signature, then a digits-only expiry), so a dotted id is unambiguous.
const PROVIDER_ID = /^[A-Za-z0-9._-]{1,128}$/;
const SESSION_EXP = /^\d{1,12}$/;

// Instagram session tokens: igsession:<igId>.<exp>.<hmac> signed with a key
// derived from SERVICE_SECRET. Identity is "ig:<id>" everywhere else.
async function igKey(env) {
  const raw = await crypto.subtle.digest("SHA-256", new TextEncoder().encode("ig-session:" + (env.SERVICE_SECRET || "")));
  return crypto.subtle.importKey("raw", raw, { name: "HMAC", hash: "SHA-256" }, false, ["sign", "verify"]);
}
const b64u = (buf) => btoa(String.fromCharCode(...new Uint8Array(buf))).replaceAll("+", "-").replaceAll("/", "_").replaceAll("=", "");
async function mintIgSession(env, igId, now) {
  const exp = now + 30 * 24 * 3600;
  const payload = igId + "." + exp;
  const sig = await crypto.subtle.sign("HMAC", await igKey(env), new TextEncoder().encode(payload));
  return "igsession:" + payload + "." + b64u(sig);
}
async function igSessionPlayer(token, env, now = Math.floor(Date.now() / 1000)) {
  if (!env.SERVICE_SECRET) return null;
  const parts = token.slice("igsession:".length).split(".");
  if (parts.length !== 3) return null;
  const [igId, exp, sig] = parts;
  if (!/^\d{1,32}$/.test(igId) || !SESSION_EXP.test(exp) || Number(exp) < now) return null;
  try {
    const ok = await crypto.subtle.verify("HMAC", await igKey(env), fromBase64Url(sig), new TextEncoder().encode(igId + "." + exp));
    return ok ? "ig:" + igId : null;
  } catch { return null; }
}

async function instagramAuth(request, env, action, fetcher, now) {
  if (!env.IG_APP_ID || !env.IG_APP_SECRET) return fail(503, "instagram login not configured");
  const url = new URL(request.url);
  if (action === "start") {
    const auth = "https://www.instagram.com/oauth/authorize?client_id=" + encodeURIComponent(env.IG_APP_ID) +
      "&redirect_uri=" + encodeURIComponent(IG_REDIRECT) + "&scope=instagram_business_basic&response_type=code";
    return new Response(null, { status: 302, headers: { Location: auth } });
  }
  const code = url.searchParams.get("code") || "";
  if (!code) return fail(400, "missing code");
  const form = new URLSearchParams({ client_id: env.IG_APP_ID, client_secret: env.IG_APP_SECRET, grant_type: "authorization_code", redirect_uri: IG_REDIRECT, code });
  const tokRes = await fetcher("https://api.instagram.com/oauth/access_token", { method: "POST", body: form });
  if (!tokRes.ok) return fail(502, "instagram token exchange failed");
  const tok = await tokRes.json();
  const meRes = await fetcher("https://graph.instagram.com/me?fields=id,username&access_token=" + encodeURIComponent(tok.access_token || ""));
  if (!meRes.ok) return fail(502, "instagram profile failed");
  const prof = await meRes.json();
  if (!prof.id) return fail(502, "instagram profile missing id");
  const session = await mintIgSession(env, String(prof.id), now);
  const back = "https://12sgi.com/games/lobby.html#igsession=" + encodeURIComponent(session) + "&iguser=" + encodeURIComponent(prof.username || "");
  return new Response(null, { status: 302, headers: { Location: back } });
}

// Google / Apple login callbacks. Configure Worker variables/secrets:
// GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET
// APPLE_CLIENT_ID (Services ID), APPLE_TEAM_ID, APPLE_KEY_ID, APPLE_PRIVATE_KEY
const b64uText = (text) => b64u(new TextEncoder().encode(text));
const fromB64uText = (text) => new TextDecoder().decode(fromBase64Url(text));
async function providerKey(env, provider) {
  const raw = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(provider + "-session:" + (env.SERVICE_SECRET || "")));
  return crypto.subtle.importKey("raw", raw, { name: "HMAC", hash: "SHA-256" }, false, ["sign", "verify"]);
}
async function mintProviderSession(env, provider, id, now) {
  const exp = now + 30 * 24 * 3600;
  const payload = id + "." + exp;
  const sig = await crypto.subtle.sign("HMAC", await providerKey(env, provider), new TextEncoder().encode(payload));
  return provider + "session:" + payload + "." + b64u(sig);
}
async function providerSessionPlayer(token, env, now = Math.floor(Date.now() / 1000)) {
  if (!env.SERVICE_SECRET) return null;
  const provider = token.startsWith("googlesession:") ? "google" : "apple";
  const body = token.slice((provider + "session:").length);
  const sigAt = body.lastIndexOf(".");
  if (sigAt < 1) return null;
  const expAt = body.lastIndexOf(".", sigAt - 1);
  if (expAt < 1) return null;
  const id = body.slice(0, expAt), exp = body.slice(expAt + 1, sigAt), sig = body.slice(sigAt + 1);
  if (!PROVIDER_ID.test(id) || !SESSION_EXP.test(exp) || Number(exp) < now) return null;
  try {
    const ok = await crypto.subtle.verify("HMAC", await providerKey(env, provider), fromBase64Url(sig), new TextEncoder().encode(id + "." + exp));
    return ok ? provider + ":" + id : null;
  } catch { return null; }
}
async function authState(env, provider, now) {
  const payload = provider + "." + (now + 600) + "." + crypto.randomUUID();
  const sig = await crypto.subtle.sign("HMAC", await providerKey(env, provider), new TextEncoder().encode(payload));
  return b64uText(payload) + "." + b64u(sig);
}
async function validAuthState(env, provider, state, now) {
  const parts = String(state || "").split(".");
  if (parts.length !== 2 || !parts[0] || !parts[1]) return false;
  try {
    const payload = fromB64uText(parts[0]);
    const [p, exp] = payload.split(".");
    if (p !== provider || !(Number(exp) >= now)) return false;
    return await crypto.subtle.verify("HMAC", await providerKey(env, provider), fromBase64Url(parts[1]), new TextEncoder().encode(payload));
  } catch { return false; }
}
async function appleClientSecret(env, now) {
  const pem = String(env.APPLE_PRIVATE_KEY || "").replaceAll("\\n", "\n");
  const der = Uint8Array.from(atob(pem.replace(/-----BEGIN PRIVATE KEY-----|-----END PRIVATE KEY-----|\s/g, "")), c => c.charCodeAt(0));
  const key = await crypto.subtle.importKey("pkcs8", der, { name: "ECDSA", namedCurve: "P-256" }, false, ["sign"]);
  const header = b64uText(JSON.stringify({ alg: "ES256", kid: env.APPLE_KEY_ID }));
  const claims = b64uText(JSON.stringify({ iss: env.APPLE_TEAM_ID, iat: now, exp: now + 3600, aud: "https://appleid.apple.com", sub: env.APPLE_CLIENT_ID }));
  const sig = await crypto.subtle.sign({ name: "ECDSA", hash: "SHA-256" }, key, new TextEncoder().encode(header + "." + claims));
  return header + "." + claims + "." + b64u(sig);
}
async function verifyAppleIdToken(idToken, env, fetcher, now) {
  try {
    const parts = String(idToken || "").split(".");
    if (parts.length !== 3 || !parts[0] || !parts[1] || !parts[2]) return null;
    const [headerPart, claimsPart, sigPart] = parts;
    const header = JSON.parse(fromB64uText(headerPart));
    const claims = JSON.parse(fromB64uText(claimsPart));
    if (!header || !claims || header.alg !== "RS256" || claims.iss !== "https://appleid.apple.com" || claims.aud !== env.APPLE_CLIENT_ID) return null;
    if (typeof claims.exp !== "number" || !Number.isFinite(claims.exp) || claims.exp < now) return null;
    if (typeof claims.sub !== "string" || !claims.sub) return null;
    const jwksRes = await fetcher("https://appleid.apple.com/auth/keys");
    if (!jwksRes.ok) return null;
    const jwk = (await jwksRes.json()).keys?.find(k => k.kid === header.kid);
    if (!jwk) return null;
    const key = await crypto.subtle.importKey("jwk", jwk, { name: "RSASSA-PKCS1-v1_5", hash: "SHA-256" }, false, ["verify"]);
    const ok = await crypto.subtle.verify("RSASSA-PKCS1-v1_5", key, fromBase64Url(sigPart), new TextEncoder().encode(headerPart + "." + claimsPart));
    return ok ? claims : null;
  } catch { return null; }
}
const upstreamJson = async (res) => { try { return await res.json(); } catch { return null; } };
// The display name is the account owner's own text: drop control characters, angle brackets and lone surrogates, cap its length.
const cleanLabel = (value, fallback) =>
  Array.from(String(value || "")).filter((ch) => !/^[\u0000-\u001f\u007f<>\uD800-\uDFFF]$/.test(ch)).slice(0, 40).join("").trim() || fallback;
async function providerAuth(request, env, provider, action, fetcher, now) {
  const configured = provider === "google"
    ? env.GOOGLE_CLIENT_ID && env.GOOGLE_CLIENT_SECRET
    : env.APPLE_CLIENT_ID && env.APPLE_TEAM_ID && env.APPLE_KEY_ID && env.APPLE_PRIVATE_KEY;
  if (!configured || !env.SERVICE_SECRET) return fail(503, provider + " login not configured");
  const redirect = "https://12sgi.com/games/api/auth/" + provider + "/callback";
  if (action === "start") {
    // A bad Apple key is found here, before the player is sent away to sign in.
    if (provider === "apple") { try { await appleClientSecret(env, now); } catch { return fail(503, "apple login misconfigured"); } }
    const state = await authState(env, provider, now);
    const auth = provider === "google"
      ? "https://accounts.google.com/o/oauth2/v2/auth?" + new URLSearchParams({ client_id: env.GOOGLE_CLIENT_ID, redirect_uri: redirect, response_type: "code", scope: "openid profile", state })
      : "https://appleid.apple.com/auth/authorize?" + new URLSearchParams({ client_id: env.APPLE_CLIENT_ID, redirect_uri: redirect, response_type: "code", response_mode: "form_post", scope: "name", state });
    return new Response(null, { status: 302, headers: { Location: auth } });
  }
  let code = "", state = "";
  if (request.method === "POST") {
    try {
      const form = await request.formData();
      code = String(form.get("code") || ""); state = String(form.get("state") || "");
    } catch { return fail(400, "invalid login callback"); }
  } else {
    const url = new URL(request.url);
    code = url.searchParams.get("code") || ""; state = url.searchParams.get("state") || "";
  }
  if (!code || !(await validAuthState(env, provider, state, now))) return fail(400, "invalid login callback");
  let id = "", label = "";
  if (provider === "google") {
    const tokRes = await fetcher("https://oauth2.googleapis.com/token", { method: "POST", body: new URLSearchParams({ client_id: env.GOOGLE_CLIENT_ID, client_secret: env.GOOGLE_CLIENT_SECRET, grant_type: "authorization_code", redirect_uri: redirect, code }) });
    if (!tokRes.ok) return fail(502, "google token exchange failed");
    const tok = await upstreamJson(tokRes);
    if (!tok || typeof tok.access_token !== "string" || !tok.access_token) return fail(502, "google token exchange failed");
    const meRes = await fetcher("https://openidconnect.googleapis.com/v1/userinfo", { headers: { Authorization: "Bearer " + tok.access_token } });
    if (!meRes.ok) return fail(502, "google profile failed");
    const prof = await upstreamJson(meRes);
    if (!prof) return fail(502, "google profile failed");
    // "sub" must arrive as a string: a JSON number would already have lost digits.
    id = typeof prof.sub === "string" ? prof.sub : ""; label = cleanLabel(prof.name, "Google player");
  } else {
    let clientSecret;
    try { clientSecret = await appleClientSecret(env, now); } catch { return fail(503, "apple login misconfigured"); }
    const tokRes = await fetcher("https://appleid.apple.com/auth/token", { method: "POST", body: new URLSearchParams({ client_id: env.APPLE_CLIENT_ID, client_secret: clientSecret, grant_type: "authorization_code", redirect_uri: redirect, code }) });
    if (!tokRes.ok) return fail(502, "apple token exchange failed");
    const tok = await upstreamJson(tokRes);
    const claims = tok && await verifyAppleIdToken(tok.id_token, env, fetcher, now);
    if (!claims) return fail(502, "apple identity verification failed");
    id = claims.sub; label = "Apple player";
  }
  if (!PROVIDER_ID.test(id)) return fail(502, provider + " profile missing id");
  const session = await mintProviderSession(env, provider, id, now);
  const back = "https://12sgi.com/games/lobby.html#session=" + encodeURIComponent(session) + "&provider=" + provider + "&user=" + encodeURIComponent(label);
  return new Response(null, { status: 302, headers: { Location: back } });
}

// Owner-facing readiness check: booleans only, never a value. Apple also proves the private key parses.
async function providerStatus(request, env, now) {
  if (request.method !== "GET" && request.method !== "HEAD") return fail(405, "method not allowed");
  const signed = Boolean(env.SERVICE_SECRET);
  let apple = Boolean(signed && env.APPLE_CLIENT_ID && env.APPLE_TEAM_ID && env.APPLE_KEY_ID && env.APPLE_PRIVATE_KEY);
  if (apple) { try { await appleClientSecret(env, now); } catch { apple = false; } }
  return reply(200, {
    ok: true,
    providers: {
      google: Boolean(signed && env.GOOGLE_CLIENT_ID && env.GOOGLE_CLIENT_SECRET),
      apple,
      instagram: Boolean(signed && env.IG_APP_ID && env.IG_APP_SECRET),
    },
    guests: env.FB_UNVERIFIED_GUESTS !== "off",
  });
}

// Circles (clans): private groups with a join code. Members see each other
// and can rally around tables; gameplay itself stays in the game queues.
async function circles(request, env, action, fetcher, now) {
  let me = null;
  try { me = await identify(request, env, fetcher, now, null); } catch { return fail(503, "sign-in service unavailable"); }
  if (!me) return fail(401, "sign in required");
  const db = env.DB;
  if (action === "me") {
    const { results } = await db.prepare(
      "SELECT c.id, c.code, c.name, c.owner FROM circles c JOIN circle_members m ON m.circle_id = c.id WHERE m.player = ? ORDER BY c.created DESC").bind(me).all();
    const out = [];
    for (const c of results || []) {
      const cnt = await db.prepare("SELECT COUNT(*) AS n FROM circle_members WHERE circle_id = ?").bind(c.id).first();
      out.push({ id: c.id, code: c.code, name: c.name, owner: c.owner, members: cnt ? cnt.n : 0, mine: c.owner === me });
    }
    return reply(200, { ok: true, circles: out });
  }
  if (Number(request.headers.get("Content-Length") || 0) > MAX_BODY_BYTES) return fail(413, "request too large");
  let body;
  try { body = await request.json(); } catch { return fail(400, "invalid request"); }
  if (action === "create") {
    const name = String(body.name || "").trim().slice(0, 40);
    if (!name) return fail(400, "name required");
    for (let attempt = 0; attempt < 5; attempt++) {
      const bytes = crypto.getRandomValues(new Uint8Array(6));
      const code = [...bytes].map((b) => ALPHABET[b % ALPHABET.length]).join("");
      const id = crypto.randomUUID().replaceAll("-", "").slice(0, 24);
      const done = await db.prepare("INSERT OR IGNORE INTO circles (id, code, name, owner, created) VALUES (?, ?, ?, ?, ?)").bind(id, code, name, me, now).run();
      if (done.meta.changes === 1) {
        await db.prepare("INSERT OR IGNORE INTO circle_members (circle_id, player, joined) VALUES (?, ?, ?)").bind(id, me, now).run();
        return reply(200, { ok: true, circle: { id, code, name, owner: me, members: 1, mine: true } });
      }
    }
    return fail(503, "could not create circle, try again");
  }
  // join
  const code = String(body.code || "").trim().toUpperCase();
  if (!/^[A-HJKMNPQRSTUVWXYZ2-9]{6}$/.test(code)) return fail(400, "bad code");
  const c = await db.prepare("SELECT * FROM circles WHERE code = ?").bind(code).first();
  if (!c) return fail(404, "circle not found");
  await db.prepare("INSERT OR IGNORE INTO circle_members (circle_id, player, joined) VALUES (?, ?, ?)").bind(c.id, me, now).run();
  const cnt = await db.prepare("SELECT COUNT(*) AS n FROM circle_members WHERE circle_id = ?").bind(c.id).first();
  return reply(200, { ok: true, circle: { id: c.id, code: c.code, name: c.name, owner: c.owner, members: cnt ? cnt.n : 0, mine: c.owner === me } });
}
const CODE_RE = /^ELOTUS-([PKSN][A-Z2-9]{3})-([A-Z2-9]{4})-([A-Z2-9])$/;
const VALIDATE_PER_IP_HOUR = 10;
const VALIDATE_FAIL_PER_PREFIX_HOUR = 5;

const normalizeCode = (code) => String(code || "").trim().toUpperCase().replace(/\s+/g, "");
function codeChecksum(body) {   // body = the 8 chars between ELOTUS- and the final dash
  let sum = 0;
  for (const ch of body) sum += ALPHABET.indexOf(ch);
  return ALPHABET[sum % ALPHABET.length];
}
function codeWellFormed(code) {
  const m = CODE_RE.exec(code);
  return !!m && codeChecksum(m[1] + m[2]) === m[3];
}
function mintCode(tierChar) {
  const pick = () => ALPHABET[crypto.getRandomValues(new Uint8Array(1))[0] % ALPHABET.length];
  const body = tierChar + pick() + pick() + pick() + pick() + pick() + pick() + pick();
  return `ELOTUS-${body.slice(0, 4)}-${body.slice(4)}-${codeChecksum(body)}`;
}

async function rateHit(db, key, limit, now) {
  const windowStart = now - (now % 3600);
  const row = await db.prepare("SELECT count, window_start FROM rate_limits WHERE key = ?").bind(key).first();
  if (!row || row.window_start !== windowStart) {
    await db.prepare("INSERT OR REPLACE INTO rate_limits (key, window_start, count) VALUES (?, ?, 1)").bind(key, windowStart).run();
    return false;
  }
  if (row.count >= limit) return true;
  await db.prepare("UPDATE rate_limits SET count = count + 1 WHERE key = ?").bind(key).run();
  return false;
}

async function entitlementIdentity(request, env, fetcher, body, now) {
  // Paid entitlements require verified identity. A bare fbId or plain
  // fb:<id> guest token is only a claimed name and must never bind/read one.
  const signed = body && typeof body.signedRequest === "string" ? body.signedRequest : null;
  if (signed) {
    const token = signed.startsWith("fbsig:") ? signed : "fbsig:" + signed;
    const player = await signedPlayer(token, env, now, "nodes") || await signedPlayer(token, env, now, null);
    if (player) {
      await env.DB.prepare("INSERT OR IGNORE INTO verified_players (id, first_verified) VALUES (?, ?)").bind(player, now).run();
      return { id: player, verified: true };
    }
    return null;
  }
  const player = await identify(request, env, fetcher, now, null, false);
  return player ? { id: player, verified: true } : null;
}

async function entValidate(request, env, fetcher, body, now) {
  const ip = request.headers.get("CF-Connecting-IP") || "unknown";
  if (await rateHit(env.DB, "val:ip:" + ip, VALIDATE_PER_IP_HOUR, now)) return fail(429, "rate_limited");
  const code = normalizeCode(body && body.code);
  if (!codeWellFormed(code)) return fail(400, "bad_format");
  const hash = await sha256Hex(code);
  const who = await entitlementIdentity(request, env, fetcher, body, now);
  if (!who) return fail(401, "sign in required");
  const row = await env.DB.prepare("SELECT * FROM pass_codes WHERE code_hash = ?").bind(hash).first();
  if (!row) {
    if (await rateHit(env.DB, "val:fail:" + hash.slice(0, 8), VALIDATE_FAIL_PER_PREFIX_HOUR, now)) return fail(429, "rate_limited");
    return fail(404, "unknown_code");
  }
  if (row.revoked || Date.parse(row.expires_at) <= now * 1000) return fail(410, "code_expired");
  if (row.bound_fbid && row.bound_fbid !== who.id) return fail(409, "code_bound_to_other_account");
  if (!row.bound_fbid) {
    const bound = await env.DB.prepare("UPDATE pass_codes SET bound_fbid = ?, bound_at = ? WHERE code_hash = ? AND bound_fbid IS NULL")
      .bind(who.id, new Date(now * 1000).toISOString(), hash).run();
    if (bound.meta.changes !== 1) return fail(409, "code_bound_to_other_account");
  }
  const res = reply(200, { ok: true, tier: TIERS[row.tier] || "FREE", no_ads: AD_FREE.has(row.tier), expires: row.expires_at });
  res.headers.set("X-Entitlement-Identity", who.verified ? "verified" : "unverified");
  return res;
}

async function entMe(request, env, fetcher, now) {
  let me = null;
  try { me = await identify(request, env, fetcher, now, null, false); } catch { return fail(503, "sign-in service unavailable"); }
  if (!me) return fail(401, "sign in required");
  const { results } = await env.DB.prepare(
    "SELECT * FROM pass_codes WHERE bound_fbid = ? AND revoked = 0 ORDER BY expires_at DESC").bind(me).all();
  const active = (results || []).filter((r) => Date.parse(r.expires_at) > now * 1000);
  if (!active.length) return reply(200, { ok: true, tier: "FREE", no_ads: false, expires: null });
  // Highest curriculum tier wins; no_ads is true if ANY active paid pass is bound.
  let best = active[0];
  for (const r of active) if ((TIER_RANK[TIERS[r.tier]] || 0) > (TIER_RANK[TIERS[best.tier]] || 0)) best = r;
  return reply(200, { ok: true, tier: TIERS[best.tier] || "FREE", no_ads: active.some((r) => AD_FREE.has(r.tier)), expires: best.expires_at });
}

async function serviceOk(request, env) {
  if (!env.SERVICE_SECRET) return false;
  const given = request.headers.get("X-Service-Secret") || "";
  return (await sha256Hex(given)) === (await sha256Hex(env.SERVICE_SECRET));
}

async function entIssue(request, env, body, now) {
  if (!(await serviceOk(request, env))) return fail(401, "service secret required");
  const tierChar = String((body && body.tier) || "").toUpperCase();
  const expires = String((body && body.expires) || "");
  if (!TIERS[tierChar] || !Number.isFinite(Date.parse(expires))) return fail(400, "bad_request");
  // Idempotency: one order mints at most one code. A retried purchase
  // webhook gets 409 duplicate_order instead of a second code.
  if (body.orderRef) {
    const existing = await env.DB.prepare("SELECT code_hash FROM pass_codes WHERE order_ref = ?").bind(String(body.orderRef)).first();
    if (existing) return fail(409, "duplicate_order");
  }
  for (let attempt = 0; attempt < 5; attempt++) {
    const code = mintCode(tierChar);
    const done = await env.DB.prepare(
      "INSERT OR IGNORE INTO pass_codes (code_hash, tier, expires_at, order_ref, revoked, created_at) VALUES (?, ?, ?, ?, 0, ?)")
      .bind(await sha256Hex(code), tierChar, new Date(Date.parse(expires)).toISOString(),
        body.orderRef ? String(body.orderRef) : null, new Date(now * 1000).toISOString()).run();
    if (done.meta.changes === 1) return reply(200, { ok: true, code, tier: TIERS[tierChar], expires: new Date(Date.parse(expires)).toISOString() });
  }
  return fail(503, "could not mint a code, try again");
}

async function entRevoke(request, env, body) {
  if (!(await serviceOk(request, env))) return fail(401, "service secret required");
  let done;
  if (body && body.orderRef) {
    done = await env.DB.prepare("UPDATE pass_codes SET revoked = 1 WHERE order_ref = ?").bind(String(body.orderRef)).run();
  } else if (body && body.code) {
    done = await env.DB.prepare("UPDATE pass_codes SET revoked = 1 WHERE code_hash = ?").bind(await sha256Hex(normalizeCode(body.code))).run();
  } else return fail(400, "bad_request");
  return reply(200, { ok: true, revoked: done.meta.changes });
}

async function entitlement(request, env, action, fetcher, now) {
  if (action === "me") {
    if (request.method !== "GET") return fail(405, "method not allowed");
    return entMe(request, env, fetcher, now);
  }
  if (request.method !== "POST") return fail(405, "method not allowed");
  if (Number(request.headers.get("Content-Length") || 0) > MAX_BODY_BYTES) return fail(413, "request too large");
  let body;
  try { body = await request.json(); } catch { return fail(400, "invalid request"); }
  if (!body || typeof body !== "object") return fail(400, "invalid request");
  if (action === "validate") return entValidate(request, env, fetcher, body, now);
  if (action === "issue") return entIssue(request, env, body, now);
  return entRevoke(request, env, body);
}

export async function handle(request, env, fetcher = fetch, now = Math.floor(Date.now() / 1000)) {
  const url = new URL(request.url);
  // Option A (Jim, Dec. 2, 2026): the Worker serves the lobby page itself, so
  // lobby changes deploy with the API pipeline (merge -> tests -> live).
  if (url.pathname === "/games/lobby.html" && request.method === "GET") {
    return new Response(LOBBY_HTML, { status: 200, headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-cache" } });
  }
  if (!url.pathname.startsWith("/games/api/")) return fetcher(request);
  const cors = corsHeaders(request);
  if (request.method === "OPTIONS") {
    return new Response(null, { status: 204, headers: { ...cors, "Access-Control-Max-Age": "600" } });
  }
  const found = ROUTE.exec(url.pathname);
  const ent = ENT_ROUTE.exec(url.pathname);
  const circ = CIRCLE_ROUTE.exec(url.pathname);
  const ig = IG_ROUTE.exec(url.pathname);
  const provider = PROVIDER_ROUTE.exec(url.pathname);
  const providers = PROVIDERS_ROUTE.test(url.pathname);
  let response;
  if (providers) {
    try {
      response = await providerStatus(request, env, now);
    } catch {
      response = fail(500, "server error");
    }
  } else if (provider) {
    try {
      response = await providerAuth(request, env, provider[1], provider[2], fetcher, now);
    } catch {
      response = fail(500, "server error");
    }
  } else if (ig) {
    try {
      response = await instagramAuth(request, env, ig[1], fetcher, now);
    } catch {
      response = fail(500, "server error");
    }
  } else if (circ) {
    try {
      response = await circles(request, env, circ[1], fetcher, now);
    } catch {
      response = fail(500, "server error");
    }
  } else if (ent) {
    try {
      response = await entitlement(request, env, ent[1], fetcher, now);
    } catch {
      response = fail(500, "server error");
    }
  } else if (!found) {
    response = await fetcher(request);          // stays behind the site's own private-surface answer
  } else {
    try {
      response = await api(request, env, found[1], found[2], url, fetcher, now);
    } catch {
      response = fail(500, "server error");     // no details, nothing logged with a token
    }
  }
  const out = new Response(response.body, response);
  for (const [name, value] of Object.entries(cors)) out.headers.set(name, value);
  return out;
}

export default { fetch: (request, env) => handle(request, env) };
