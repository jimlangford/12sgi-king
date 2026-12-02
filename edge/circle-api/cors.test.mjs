import { test } from "node:test";
import assert from "node:assert/strict";
import { handle } from "./worker.mjs";

const origins = [
  "https://apps-4410639039148905.apps.fbsbx.com",
  "https://apps-1659992322447645.apps.fbsbx.com",
  "https://apps-29793816056972490.apps.fbsbx.com",
  "https://apps-2351124301958814.apps.fbsbx.com",
  "https://facebook.com",
  "https://www.facebook.com",
  "https://apps.facebook.com",
  "https://12sgi.com",
  "https://www.12sgi.com",
  "https://elementlotus.com",
  "https://www.elementlotus.com",
];

test("preflights allow each approved origin on both API hosts", async () => {
  for (const host of ["12sgi.com", "www.12sgi.com"]) {
    for (const origin of origins) {
      const request = new Request(`https://${host}/games/api/weiqi/me`, {
        method: "OPTIONS",
        headers: {
          Origin: origin,
          "Access-Control-Request-Method": "GET",
          "Access-Control-Request-Headers": "authorization,content-type",
        },
      });
      const response = await handle(request, {});
      assert.equal(response.status, 204, origin);
      assert.equal(response.headers.get("access-control-allow-origin"), origin);
      assert.match(response.headers.get("access-control-allow-methods"), /\bGET\b/);
      assert.match(response.headers.get("access-control-allow-headers"), /\bAuthorization\b/i);
      assert.match(response.headers.get("vary"), /\bOrigin\b/i);
    }
  }
});

test("unlisted origins receive no allow-origin header", async () => {
  for (const origin of [
    "https://apps-123.apps.fbsbx.com",
    "https://apps-1659992322447645.apps.fbsbx.com.evil.example",
    "http://apps-1659992322447645.apps.fbsbx.com",
    "https://evil.example",
  ]) {
    const request = new Request("https://12sgi.com/games/api/weiqi/me", {
      method: "OPTIONS",
      headers: { Origin: origin, "Access-Control-Request-Method": "GET" },
    });
    const response = await handle(request, {});
    assert.equal(response.status, 204);
    assert.equal(response.headers.get("access-control-allow-origin"), null, origin);
  }
});
