# Paste-ready update for local AI / other systems — Muse changes, Dec. 8–9, 2026

Context: ElementLOTUS games lobby at https://12sgi.com/games/lobby.html, served by the
Cloudflare Worker `tribegame-circle-api` from `edge/circle-api/lobby-html.mjs` in
github.com/jimlangford/12sgi-king (main). Pushes to main touching `edge/circle-api/**`
auto-deploy via GitHub Actions after tests. Jim's rule (Dec. 9): every GitHub change
must be checked in on a branch and attached to a PR for tracking; report the PR link.

## What changed

1. PR #505 (Dec. 8): entitlement identity fix — paid-entitlement validate/me reject
   bare fbId / plain `fb:<id>` guest tokens; verified Facebook/Instagram/King identity
   required (live guest check returned 401). Accessibility + workflow-permission fixes.
2. PR #508 (Dec. 8): Clash Royale-style lobby hierarchy — player banner, one huge
   PLAY, arena/mode cards, using actual app-icon artwork.
3. PR #509 (Dec. 8): login-first gate before the games landing lobby — Facebook,
   Instagram, Google, Apple buttons; guest entry removed; PLAY requires verified
   session. Google/Apple Worker callbacks exist
   (12sgi.com/games/api/auth/google|apple/callback) but start routes return
   503 not configured — GOOGLE_/APPLE_ variables are NOT set in the Cloudflare
   Worker. Jim directed auth host off: auth.12sgi.com DNS deleted Dec. 8.
   Do NOT restore auth.12sgi.com or open King ports without Jim's explicit reversal.
   King ports loopback-only, always.
4. PR #512 (Dec. 8): lobby art pass from Jim's four full artwork images — ahupuaʻa
   valley (moon arc/gold lotus) as background, Weiqi beach board / Mahjong tile
   pyramid / SAGE card fan as game-tab thumbnails (compressed data URIs), and a
   resume fix: resumed match marked already-opened (`openedFor = r.j.id`) so a stale
   paired match no longer auto-redirects on every lobby load.
5. PRs #513–#518 (Dec. 8): successive attempts to make the valley background paint
   in Jim's in-app browser — !important backgrounds, longhand properties, dropping
   background-attachment:fixed, fixed <img> artwork layer + gradient overlay,
   transparent body, then stripping CSS background rules leaving img layer +
   transparent login gate. Device screenshots still showed dark navy / only a
   narrow moon banner strip. Artwork NOT visually verified in this sequence.
6. PR #519 (Dec. 9, merge 8a2ef16c): re-added `body{background:transparent !important}`
   (dropped in #518 cleanup). Live HTML verified serving; iPad screenshot still
   dark navy around the login card.
7. PR #520 (Dec. 9, merge 0bf46300): artwork/overlay layers raised to z-index 0,
   main content z-index 1, overlay lightened, slight saturation/brightness.
   iPad screenshot still dark navy.
8. PR #521 (Dec. 9, merge ea74504c): overlay darkening removed over top 40%
   (bottom fade only), artwork brightened/saturated more. iPad screenshot still
   black above / dark navy below, moons only in the narrow top banner strip.
9. PR #522 (Dec. 9, merge c9b21cec): valley artwork also set directly as the
   login-gate background via inline style (topmost fixed layer), keeping the img
   layer behind. Live HTML verified serving (~806 KB). Visual screenshot
   verification was in progress when this report was written — do not claim the
   valley background visually verified until a screenshot or Jim confirms it.

## Current state / open items

- Lobby source of truth (local): files/multiplayer-lobby-12sgi.html in the
  elementlotus-meta-presence-build goal workspace; regenerate
  edge/circle-api/lobby-html.mjs from it on every lobby change. Re-sync from repo
  main before editing — other systems also commit to main.
- Facebook/Instagram login: dev-mode only; public login needs app review +
  business verification chain. Meta business verification was REJECTED Dec. 3;
  12 Stones Global Inc is involuntarily dissolved (Nov. 14, 2025) — reinstatement
  first, then Certificate of Good Standing, then Meta resubmission. Hold all FB
  publishing/Partner/payout moves until verification clears AND Jim calls it worthy.
- Google/Apple login: variables not in the Worker; completion route pending Jim.
- Remove Ads pass price: still Jim's call, no price in code.
- Nothing publishes on the ElementLotus Page/profiles without Jim's exact-copy approval.
