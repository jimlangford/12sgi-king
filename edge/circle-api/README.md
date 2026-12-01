# tribegame-circle-api

Cloudflare Worker for TribeGameStudios circle multiplayer.
Live at https://12sgi.com/games/api/<game>/ (konane, weiqi, mahjong, sage).

- `worker.mjs` — the Worker (recovered from the live Cloudflare deployment
  06010d4c on 2026-12-01, plus CORS origins for all four Instant Games apps).
- `wrangler.toml` — Worker config: route `12sgi.com/games/api/*`,
  D1 binding `DB` -> `tribegame-circle`, compatibility date 2026-06-01.

Deploy: Cloudflare Workers Builds connected to this repo (root directory
`edge/circle-api`, deploy command `npx wrangler deploy`), or manually with
`npx wrangler deploy` from this directory.

Secrets (set in Cloudflare Worker settings, never in this repo):
`FB_APP_SECRET`, `KING_INTROSPECT_URL`, `KING_SERVICE_TOKEN`,
`FB_UNVERIFIED_GUESTS`.
