# tribegame-circle-api

Cloudflare Worker for TribeGameStudios circle multiplayer.
Live at https://12sgi.com/games/api/<game>/ (konane, weiqi, mahjong, sage).

- `worker.mjs` — the Worker (recovered from the live Cloudflare deployment
  06010d4c on 2026-12-01, plus CORS origins for all four Instant Games apps).
- `wrangler.toml` — Worker config: routes `12sgi.com/games/api/*` and
  `www.12sgi.com/games/api/*`,
  D1 binding `DB` -> `tribegame-circle`, compatibility date 2026-06-01.

Deploy: Cloudflare Workers Builds connected to this repo (root directory
`edge/circle-api`, deploy command `npx wrangler deploy`), or manually with
`npx wrangler deploy` from this directory.

Secrets (set in Cloudflare Worker settings, never in this repo):
`FB_APP_SECRET`, `KING_INTROSPECT_URL`, `KING_SERVICE_TOKEN`,
`FB_UNVERIFIED_GUESTS`.

The Worker currently verifies signed Facebook player info with one app secret.
Allowing an app's origin does not configure or verify that app's signed login.

Run the local CORS checks with `node --test edge/circle-api/cors.test.mjs`.

Run the live public acceptance suite with
`bash edge/circle-api/accept.sh https://12sgi.com/games/api/konane`.
It verifies authentication behavior, every Instant Games preflight, rejection
of an unlisted origin, the `www` route, and a complete two-player match flow.
