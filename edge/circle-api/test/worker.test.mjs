// Run: node --experimental-sqlite --test edge/circle-api/test/worker.test.mjs
// The Worker runs against real SQLite (the engine behind D1) through a small adapter with D1's method names.
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { readFileSync } from "node:fs";
import { DatabaseSync } from "node:sqlite";
import { test } from "node:test";

import { handle } from "../worker.mjs";

const schema = readFileSync(new URL("../schema.sql", import.meta.url), "utf8");

function d1() {
  const db = new DatabaseSync(":memory:");
  db.exec(schema);
  return {
    raw: db,
    prepare: (sql) => ({
      bind: (...args) => ({
        first: async () => db.prepare(sql).get(...args) ?? null,
        all: async () => ({ results: db.prepare(sql).all(...args) }),
        run: async () => ({ meta: { changes: Number(db.prepare(sql).run(...args).changes) } }),
      }),
    }),
  };
}

const origin404 = async () => new Response("<title>Private surface</title>", { status: 404 });

function world(extra = {}, fetcher = origin404) {
  const env = { DB: d1(), ...extra };
  const call = async (path, { as, body, method, headers = {} } = {}) => {
    const h = { ...headers };
    if (as) h.Authorization = "Bearer " + as;
    if (body !== undefined) h["Content-Type"] = "application/json";
    const res = await handle(
      new Request("https://12sgi.com" + path, {
        method: method || (body === undefined ? "GET" : "POST"),
        headers: h,
        body: body === undefined ? undefined : JSON.stringify(body),
      }), env, fetcher);
    const text = await res.text();
    return { status: res.status, headers: res.headers, json: text.startsWith("{") ? JSON.parse(text) : null, text };
  };
  return { env, call };
}

const K = "/games/api/konane/";

test("me says who you are", async () => {
  const { call } = world();
  assert.deepEqual((await call(K + "me")).json, { ok: true, logged_in: false, who: null });
  assert.deepEqual((await call(K + "me", { as: "fb:12345" })).json, { ok: true, logged_in: true, who: "fb:12345" });
  for (const bad of ["fb:", "fb:a/b", "not-a-session"]) assert.equal((await call(K + "me", { as: bad })).json.logged_in, false);
});

test("every other route needs a sign-in", async () => {
  const { call } = world();
  for (const [path, body] of [["lobby"], ["match?id=x"], ["match/new", {}], ["match/join", { code: "AAAAAA" }], ["match/turn", {}]]) {
    const res = await call(K + path, { body });
    assert.equal(res.status, 401, path);
    assert.deepEqual(res.json, { ok: false, error: "sign in required" });
  }
});

test("preflight and CORS only echo the listed origins", async () => {
  const { call } = world();
  const ok = await call(K + "match/new", { method: "OPTIONS", headers: { Origin: "https://www.facebook.com" } });
  assert.equal(ok.status, 204);
  assert.equal(ok.headers.get("access-control-allow-origin"), "https://www.facebook.com");
  assert.equal(ok.headers.get("access-control-allow-methods"), "GET, POST, OPTIONS");
  assert.equal(ok.headers.get("access-control-allow-headers"), "Authorization, Content-Type");
  const no = await call(K + "me", { headers: { Origin: "https://evil.example" } });
  assert.equal(no.headers.get("access-control-allow-origin"), null);
  for (const origin of [
    "https://apps-4410639039148905.apps.fbsbx.com", "https://www.facebook.com", "https://apps.facebook.com",
    "https://12sgi.com", "https://www.12sgi.com", "https://elementlotus.com", "https://www.elementlotus.com",
  ]) {
    assert.equal((await call(K + "me", { headers: { Origin: origin } })).headers.get("access-control-allow-origin"), origin);
  }
  for (const origin of [
    "https://apps-1.apps.fbsbx.com", "https://apps-4410639039148905.fbsbx.com", "http://12sgi.com",
    "https://12sgi.com.evil.example", "https://www.facebook.com:8443", "null",
  ]) {
    assert.equal((await call(K + "me", { headers: { Origin: origin } })).headers.get("access-control-allow-origin"), null, origin);
  }
  const errors = await call(K + "lobby", { headers: { Origin: "https://12sgi.com" } });
  assert.equal(errors.headers.get("access-control-allow-origin"), "https://12sgi.com");
});

test("new, join, turn, poll", async () => {
  const { call } = world();
  const made = (await call(K + "match/new", { as: "fb:111", body: {} })).json;
  assert.match(made.code, /^[A-Z0-9]{6}$/);
  assert.deepEqual([made.seat, made.rev, made.state, made.players], [0, 0, null, ["fb:111"]]);
  assert.deepEqual((await call(K + "lobby", { as: "fb:222" })).json.matches, [{ code: made.code, players: 1 }]);
  assert.deepEqual((await call(K + "lobby", { as: "fb:111" })).json.matches, []);
  const alone = await call(K + "match/turn", { as: "fb:111", body: { id: made.id, rev: 0, state: "x" } });
  assert.deepEqual(alone.json, { ok: false, error: "waiting for a friend to join" });

  const joined = (await call(K + "match/join", { as: "fb:222", body: { code: made.code.toLowerCase() } })).json;
  assert.deepEqual([joined.seat, joined.your_turn, joined.turn_of], [1, false, "fb:111"]);
  const again = (await call(K + "match/join", { as: "fb:222", body: { code: made.code } })).json;
  assert.deepEqual(again, joined);
  const third = await call(K + "match/join", { as: "fb:333", body: { code: made.code } });
  assert.deepEqual([third.status, third.json.error], [409, "that circle has filled"]);

  const early = await call(K + "match/turn", { as: "fb:222", body: { id: made.id, rev: 0, state: "no" } });
  assert.equal(early.status, 409);
  const moved = (await call(K + "match/turn", { as: "fb:111", body: { id: made.id, rev: 0, state: "not json {" } })).json;
  assert.deepEqual([moved.rev, moved.state, moved.your_turn, moved.turn_of], [1, "not json {", false, "fb:222"]);
  const replay = await call(K + "match/turn", { as: "fb:222", body: { id: made.id, rev: 0, state: "old" } });
  assert.deepEqual([replay.status, replay.json.error], [409, "stale turn — refresh"]);
  await call(K + "match/turn", { as: "fb:222", body: { id: made.id, rev: 1, state: "reply" } });
  const poll = (await call(K + "match?id=" + made.id, { as: "fb:111" })).json;
  assert.deepEqual([poll.rev, poll.your_turn, poll.state], [2, true, "reply"]);

  const stranger = await call(K + "match?id=" + made.id, { as: "fb:333" });
  assert.deepEqual([stranger.status, stranger.json], [404, { ok: false, error: "match not found" }]);
  assert.equal((await call("/games/api/weiqi/match?id=" + made.id, { as: "fb:111" })).status, 404);
  assert.equal((await call(K + "match/turn", { as: "fb:333", body: { id: made.id, rev: 2, state: "z" } })).status, 404);
});

test("sage turns pass around four players", async () => {
  const { call } = world();
  const S = "/games/api/sage/";
  const made = (await call(S + "match/new", { as: "fb:1", body: {} })).json;
  for (const p of ["fb:2", "fb:3", "fb:4"]) await call(S + "match/join", { as: p, body: { code: made.code } });
  assert.equal((await call(S + "match/join", { as: "fb:5", body: { code: made.code } })).status, 409);
  const order = [];
  for (let rev = 0; rev < 5; rev++) {
    const who = "fb:" + ((rev % 4) + 1);
    order.push((await call(S + "match/turn", { as: who, body: { id: made.id, rev, state: "s" } })).json.turn_of);
  }
  assert.deepEqual(order, ["fb:2", "fb:3", "fb:4", "fb:1", "fb:2"]);
});

test("everything else stays with the site's own server", async () => {
  const { call } = world();
  for (const path of ["/games/api/konane/admin", "/games/api/supporter/checkout", "/games/api/chess/me", "/games/api/konane/me/x"]) {
    const res = await call(path, { as: "fb:1", headers: { Origin: "https://12sgi.com" } });
    assert.equal(res.status, 404, path);
    assert.match(res.text, /Private surface/);
    assert.equal(res.headers.get("access-control-allow-origin"), "https://12sgi.com");
  }
});

test("a King session signs in, and its token is never stored", async () => {
  const seen = [];
  const issuer = async (url, init) => {
    seen.push([url, init.headers["X-Service-Token"], JSON.parse(init.body).token]);
    const good = JSON.parse(init.body).token === "king-session-abc";
    return Response.json(good ? { active: true, claims: { sub: "someone@example.test", role: "RegisteredUser", tenant_id: "tribegamestudios" } } : { active: false });
  };
  const { call, env } = world({ KING_INTROSPECT_URL: "https://auth.example.test/introspect", KING_SERVICE_TOKEN: "test-service" }, issuer);
  const me = (await call(K + "me", { as: "king-session-abc" })).json;
  assert.match(me.who, /^king:[0-9a-f]{20}$/);
  await call(K + "match/new", { as: "king-session-abc", body: {} });
  const stored = JSON.stringify(env.DB.raw.prepare("SELECT * FROM matches").all());
  assert.ok(!stored.includes("king-session-abc") && !stored.includes("@example.test"));
  assert.equal((await call(K + "lobby", { as: "someone-else" })).status, 401);
  assert.equal(seen[0][1], "test-service");
});

test("if the sign-in service is down, Facebook guests still play", async () => {
  const down = async () => new Response("", { status: 502 });
  const { call } = world({ KING_INTROSPECT_URL: "https://auth.example.test/introspect", KING_SERVICE_TOKEN: "t" }, down);
  assert.equal((await call(K + "lobby", { as: "king-session" })).status, 503);
  assert.equal((await call(K + "me", { as: "king-session" })).json.logged_in, false);
  assert.equal((await call(K + "match/new", { as: "fb:9", body: {} })).status, 200);
});

// ---- Facebook signed player info: "fbsig:<signature>.<payload>" (FBInstant getSignedPlayerInfoAsync) ----
const SECRET = "test-app-secret";
const nowSeconds = () => Math.floor(Date.now() / 1000);
const b64url = (value) => Buffer.from(value).toString("base64url");

function signed(playerId, { secret = SECRET, issued = nowSeconds(), algorithm = "HMAC-SHA256" } = {}) {
  const payload = b64url(JSON.stringify({ algorithm, issued_at: issued, player_id: playerId, request_payload: "tribegame-circle" }));
  return "fbsig:" + createHmac("sha256", secret).update(payload).digest("base64url") + "." + payload;
}

const who = async (call, as) => (await call(K + "me", { as })).json.who;

test("a signed Facebook player is signed in as that player", async () => {
  const { call, env } = world({ FB_APP_SECRET: SECRET });
  const token = signed("9001");
  assert.deepEqual((await call(K + "me", { as: token })).json, { ok: true, logged_in: true, who: "fb:9001" });
  const made = (await call(K + "match/new", { as: token, body: {} })).json;
  assert.deepEqual(made.players, ["fb:9001"]);
  assert.ok(!JSON.stringify(env.DB.raw.prepare("SELECT * FROM matches").all()).includes(token.slice(6)));
});

test("a signature that does not check out signs nobody in", async () => {
  const { call } = world({ FB_APP_SECRET: SECRET });
  const [good, payload] = signed("9001").slice(6).split(".");
  const forged = b64url(JSON.stringify({ algorithm: "HMAC-SHA256", issued_at: nowSeconds(), player_id: "9002" }));
  const bad = {
    "another secret": signed("9001", { secret: "guess" }),
    "changed player": "fbsig:" + good + "." + forged,
    "day-old": signed("9001", { issued: nowSeconds() - 25 * 3600 }),
    "from the future": signed("9001", { issued: nowSeconds() + 3600 }),
    "other algorithm": signed("9001", { algorithm: "none" }),
    "odd player id": signed("90/01"),
    "no signature": "fbsig:." + payload,
    "no dot": "fbsig:" + good,
    "three parts": "fbsig:" + good + "." + payload + ".x",
    "not base64": "fbsig:!!!." + payload,
    "too long": "fbsig:" + good + "." + "A".repeat(5000),
  };
  for (const [name, token] of Object.entries(bad)) {
    assert.equal(await who(call, token), null, name);
    assert.equal((await call(K + "match/new", { as: token, body: {} })).status, 401, name);
  }
});

test("without the app secret, signed sign-in stays off and guests still work", async () => {
  const { call } = world();
  assert.equal(await who(call, signed("9001")), null);
  assert.equal(await who(call, "fb:9001"), "fb:9001");
});

test("once a player has signed in properly, nobody can borrow that id as a guest", async () => {
  const { call } = world({ FB_APP_SECRET: SECRET });
  const made = (await call(K + "match/new", { as: "fb:1", body: {} })).json;       // old bundle
  await call(K + "match/join", { as: "fb:2", body: { code: made.code } });
  const upgraded = (await call(K + "match?id=" + made.id, { as: signed("1") })).json; // same player, new bundle
  assert.equal(upgraded.seat, 0);
  const stolen = await call(K + "match/turn", { as: "fb:1", body: { id: made.id, rev: 0, state: "theirs" } });
  assert.deepEqual([stolen.status, stolen.json.error], [401, "sign in required"]);
  assert.equal(await who(call, "fb:1"), null);
  assert.equal(await who(call, "fb:2"), "fb:2");                                     // not upgraded yet
  const mine = await call(K + "match/turn", { as: signed("1"), body: { id: made.id, rev: 0, state: "mine" } });
  assert.equal(mine.json.rev, 1);
});

test("guests can be switched off entirely", async () => {
  const { call } = world({ FB_APP_SECRET: SECRET, FB_UNVERIFIED_GUESTS: "off" });
  assert.equal(await who(call, "fb:2"), null);
  assert.equal((await call(K + "lobby", { as: "fb:2" })).status, 401);
  assert.equal(await who(call, signed("2")), "fb:2");
});
