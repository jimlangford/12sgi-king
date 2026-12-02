# Circle multiplayer API at the edge

`https://12sgi.com/games/api/<konane|sage|weiqi|mahjong>/<me|lobby|match|match/new|match/join|match/turn>`,
answered by a Cloudflare Worker with matches in D1. The contract is `game_studio/circle_core.js`.
Every other path under `/games/api/` is passed to the site's own server unchanged.

**Status: LIVE since 2026-11-29 17:27 HST.** Worker `tribegame-circle-api`, D1 `tribegame-circle`, route
`12sgi.com/games/api/*`. `accept.sh` passed 17 of 17 against the public address (`accept-output.txt`).
Not yet checked: play inside the Facebook client.

## Deploy

`pwsh -File deploy.ps1` uses the `CLOUDFLARE_API_TOKEN` variable or asks for the token (hidden, never saved),
does every step below, runs the public checks and writes `accept-output.txt`. Token permissions: Account Workers Scripts edit and D1 edit; zone
12sgi.com Workers Routes edit and Zone read.

By hand:

1. Create D1 database `tribegame-circle`; put its id in `wrangler.toml`.
2. Apply `schema.sql` to it.
3. Deploy `worker.mjs` with the `DB` binding and the route `12sgi.com/games/api/*`.
4. `bash edge/circle-api/accept.sh` against the public address.

With wrangler: `npx wrangler d1 create tribegame-circle`,
`npx wrangler d1 execute tribegame-circle --remote --file=schema.sql`, `npx wrangler deploy` (in this folder).
Remove the route to undo; the site then answers as before.

## Settings (Cloudflare dashboard)

| Name | Meaning |
|---|---|
| `FB_APP_SECRET` (secret) | The Facebook app secret. With it, a player can sign in with proof: `fbsig:<getSignedPlayerInfoAsync signature>` (good for 24 hours). Without it, only guests. |
| `FB_UNVERIFIED_GUESTS` | `off` refuses every plain `fb:<id>` guest. Set it only after the signed bundle is live; `accept.sh` signs in as guests and will then fail. |
| `KING_INTROSPECT_URL`, `KING_SERVICE_TOKEN` (secret) | Needed for King sessions. Until both exist, only `fb:` guests can sign in. `auth.12sgi.com` has no public address today. |

## Limits

- `fb:<playerId>` is a guest name, not proof: anyone who knows an id (an opponent sees it) can play as it, until that
  player has signed in once with `fbsig:` or guests are switched off. Bundle snippet: `fb-signin-client.js`.
- Seats: konane, weiqi, mahjong 2; sage 4. State is stored as given (256 KB at most); rules are not checked.
- A match is removed after 7 quiet days. A player can open 40 circles a day.

## Test

`node --experimental-sqlite --test edge/circle-api/test/worker.test.mjs`
