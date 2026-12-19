# Active Agent Handoff

## King bridge owner sign-in, Join page free plans, Membership links — 2026-12-19

- King bridge: jobs, tree, models and workboard pulse now need the owner's sign-in. Internal routes return 503 when `INTERNAL_SERVICE_TOKEN` is missing; the live container has it. `/owner_jobs.html` itself still loads (it holds no data and signs in with its stored owner token), so the deploy workflow's 200 check holds.
- Owner can override a job with a required reason; approve, reject and override return 404 for an unknown job.
- Public pages link to Membership and Sign in, not the Join page under review. The Join page shows Civic Member and Council Pro as free with a sign-up link, never a price or checkout.
- Merging changes no live page by itself: 12sgi.com needs its normal build and publish, and the WordPress Contact page keeps its Join link until it is released. The King bridge container picks up the code on its next restart.
- Open: `tests/test_client_storefront.cjs` does not run in CI yet. Draft #570 overlaps the Contact change and conflicts with main.

## elementLOTUS studio leads with education and civic games — 2026-12-17

- The owner changed the studio's focus: elementLOTUS now offers learning and civic-awareness games. The Studio page leads with the free SAGE ʻĪao–Wailuku pilot (grades 6 to 8), the three free lessons, the Agenda Explainer, "Who paid for the vote?" and the games hub.
- Film and music-video production is not offered as a service for now (owner's decision). Films and music appear only as the founder's own work.
- These changes are already live on elementlotus.com (studio page 65 and the front page Studio card), applied Dec 17 with the owner's yes. This repo copy keeps a later bundle apply from restoring the old text.
- `/agenda-explainer/` and `/who-paid-the-vote/` are now preserved WordPress routes in `watchers/deploy_elementlotus_wp.py`.

## By-hand lessons lead both home pages — 2026-12-16

- The owner is an educator. 12sgi.com home and education now open with the by-hand lesson method and the three free lessons; civic records follow. The elementLOTUS home package does the same.
- `/studio.html` is the Studio page. The build no longer overwrites it with the elementLOTUS home page.
- The withdrawn $4.99 Circles Pass reads coming soon on Commentary and govOS sign-up.
- On WordPress, the `zoologist//front-page` template prints an old hard-coded home and hides page 2. It must print the page content before any home release shows. Draft #570 edits the same home lines and also removes the Join links.
- After merge, verify 12sgi.com home, education and studio at desktop and phone width.

## ElementLOTUS public Contact release — 2026-12-15

- WordPress serves the native Jetpack Name, Email and Message form at https://elementlotus.com/contact/. The static Contact page points straight to the public inquiry section.
- The publisher can release a single allowlisted page, verifies the signed-out Contact form, and retains its per-page journal. The owner-held partner page stays outside the release.
- The scoped Contact release is live. At 390px in WebKit, required-field validation worked, the page fit the viewport, and the valid test submission reached the site’s Jetpack AJAX route through browser interception. The fixture never reached WordPress.
- The private civic mirror skips Contact and Partner. For current proof, recheck the signed-out page and the original publisher journal before considering a new write.

## Public Lāhainā school recovery replay — 2026-12-15

- The Learn page links the Lāhainā workbook to a seven-record school recovery scenario. All eight learning stages and three tiers use the workbook prompts and assigned core-game practice.
- The replay distinguishes the announced and confirmed Pulelehua opening. Kuʻia remains a planned campus through the last dated record. Act 123 links the school and offsite lines to the School Facilities Authority and the roadways line to the Department of Transportation. The December record gives students a voucher question even after they spend all five classroom counters.
- Chromium and WebKit verified all 24 age and tier paths at phone width, prior choices, budget gates, and the existing Wailuku and water-energy replays. The seven public citations remain available without JavaScript.
- After merge, verify both public hosts. A later official record can be added as a new dated card with its available decisions while keeping the earlier record order.

## Public SB 2579 funding decisions replay — 2026-12-15

- The Learn page links the printable workbook and an interactive replay for eight learning stages and three tiers. The same page continues to offer the Wailuku gauge replay.
- The enacted funding question stays open at the verified Ways and Means referral. Students can record that question even after the classroom counters are spent.
- Verified all 24 stage and tier choices, spending and revising decisions, the full river sequence, and both sets of records with JavaScript disabled. After merge, verify the two replays on the primary site and GitHub Pages.

## Water and energy curriculum for Molokaʻi and Lānaʻi — 2026-12-15

- The Learn page links a printable SB 2579 replay for eight learning stages and three tiers. The worksheets include the assigned core games and preserve the first choice beside the choice after the next official record.
- The official 2026 history ends at the Ways and Means referral. The handout points to the draft's blank appropriation amount and proposed Hawaiʻi State Energy Office spending role.
- All nine PDF pages were rendered and inspected. The first page's eight source links and the assigned game on each age page passed PDF checks. After merge, verify the live card and PDF on the primary site and GitHub Pages.

## Public Wailuku River replay — 2026-12-15

- The Learn page now lets students choose where to monitor as five dated USGS stage records appear. It keeps the prior choice visible and offers Kōnane, SAGE or Weiqi practice for each of eight learning stages.
- Front-door tests passed. WebKit and Chromium at phone width completed all five turns and checked all eight practice assignments. With JavaScript disabled, readers could access every source row. All five official URLs returned the displayed provisional readings.
- PR #563 is ready for hosted checks. After merge, verify the replay and both classroom PDFs on 12sgi.com and GitHub Pages.

## Public Hawaiʻi curriculum downloads — 2026-12-15

- CHANGED: the Learn section shows the ʻĪao gauge example and Lāhainā school appropriation, links the public records behind them, and offers one printable lesson for each case. Both lessons cover eight ages and three curriculum tiers with core-game practice.
- SOURCE: `docs/education/` holds the editable lessons. The public builder copies the two named PDFs from `assets/curriculum/`.
- VERIFY: ten focused education and front-door tests passed. The isolated site build completed 31 lanes. The PDFs were checked for nine pages each, clickable public links and all age and tier activities.
- NEXT: finish PR #562 checks and verify the public Learn page and both PDF downloads after the regular website delivery.

## Legacy model helper compile repair — 2026-12-15

- CHANGED: the model helper constructs its model path without an unterminated string and substitutes it literally. CI no longer exempts that syntax error.
- VERIFY: the helper compiles without execution. CI check tests pass on Windows, and the strict linter checks the modified files.
- NEXT: review hosted checks before merging. This source repair does not call for running the historical model refresh.

## Element LOTUS publisher merge and release status — 2026-12-13

- MERGED: PR #555 as `177c7ea00`; every hosted check passed, including agent continuity, Python 3.11/3.12 tests, lint, secret scan, and all four accessibility shards.
- DEPLOYED: the private V2 deployment run `49114535583` completed with service readiness checks passing. This confirms the backend deploy, not a WordPress page write.
- PREVIEW: the merged package is seven writable routes; `/partner/` is clearly held out. The Contact page includes the Jetpack contact form block. The publisher regression test proves the held route is not fetched or written, and SQLite handles close after each transaction.
- PUBLISH STATUS: the WordPress page write is still pending. The local publisher connector is unconfigured and the owner publisher route has not been verified through its serving path. Do not report these pages as published.
- NEXT: make the owner-authenticated publisher reachable with the existing connector, publish the seven previewed routes, and verify their live HTML while preserving `/partner/`.
- LOCAL-AI LEARNING: backend readiness and public page delivery are separate facts; report each from its own live receipt.

## Element LOTUS publisher safeguard — 2026-12-13

- REVIEWED: PR #555's existing owner-directed `/partner/` hold was applied in preview and publish, but its plan still contained all eight routes and status misleadingly described the held route as writable. SQLite connection contexts also committed without closing the connection, which can leave the journal locked on Windows.
- CHANGED: added regression coverage proving `/partner/` is absent from preview and is never fetched or written during publish; publisher database contexts now commit or roll back and always close their connection.
- VERIFY: focused Windows unittest passes (1 test); `git diff --check` passes. Hosted PR checks are pending the branch update. No WordPress write or production action occurred.
- NEXT: let PR #555 hosted checks finish, then merge only when all required checks pass. The held partnership page remains owner-managed.
- LOCAL-AI LEARNING: database context managers must close SQLite handles on Windows, and publisher preview and execution must honor the same explicit held-route list.

## Local-first continuity and public accessibility — 2026-12-13

- MERGED: PR #531 (local-first continuity checker) as `a5b9cebcb`; PR #556 (Commentary Seat and govOS signup accessibility repair) as `d594627b`.
- CHANGED: explicit-ref read-only continuity checker, malformed-input diagnostics, six isolated regression tests and hosted PR CI; repaired the two page landmarks, skip navigation, visible links and contrast, pruning only their resolved findings.
- PRESERVED: local Git independence; the checker reads only the selected local repository and never changes refs, remotes or working files. Existing generated site output and local work were preserved.
- VERIFY: both PRs passed hosted checks, including all four full-site accessibility shards, Python 3.11/3.12 tests, lint and secret scan. The six continuity tests passed locally. Local main-source rebuild completed 31 lanes with zero failures; instant publish promoted the Docker origin, WordPress sync updated 28 pages with zero failures, a fresh currency check passed, and both repaired `12sgi.com/king/` routes returned HTTP 200 with the expected landmarks. One System recorded the fix and rebuilt three local models.
- NEXT: the system-wide self-healing goal remains open. Resume the split-card plan-pieces handoff against current Work Board state, then trace the 316-commit/359-file public checkout divergence by provenance; preserve dirty generated files and don't reset or bulk-stage them.
- LOCAL-AI LEARNING: shared continuity checks must be testable locally against explicit refs, fail closed on unrelated histories, and report actionable reasons. Recheck the actual serving route after a build; a successful source build alone does not prove the public snapshot updated.


## Quad OS sales page — 2026-12-10

- BRANCH: `feat/quad-os-sales-page`, based on `main` at `1584c70a`.
- OWNER: James approved publishing this page on 12sgi.com on 2026-12-10.
- CHANGED: new source `sales_pages/quad_os.html` (self-contained, carries the `standalone-aurora` marker so the recolor pass leaves its palette and nav alone); `build_site.py` lane `quad_os_sales` copies it to `site/quad_os.html`; `platform.html` footer links to it.
- PRESERVED: no billing, no license terms, no county figures; quote buttons go to the existing elementlotus.com contact form and the public email already on the site.
- VERIFY: isolated `KA_SITE` build completed 31 lanes, 0 failed; the built page is byte-identical to the source. The three failing tests in `test_king_go_wrapper_parity.py` and `test_public_frontdoor.py` fail the same way on `main` without this change.
- NEXT: after merge, let the local website pipeline build and promote, then confirm `https://12sgi.com/quad_os.html` returns the page at 320px and desktop.
- LOCAL-AI LEARNING: add a self-styled public page as a source file plus a copy lane; never edit `site/` directly.

## Kōnane and Weiqi board art moved into source — 2026-12-09

- BRANCH: `fix/game-boards-source`, based on `main` at `7981e570`.
- INSPECTED: the 2.5D board redesign (`40a6b68d`, `1dbff553`) edited only `site/games/`. `build_site.py` replaces that folder from `game_studio/` on every build, so the redesign was lost and the public pages showed the older boards.
- CHANGED: `game_studio/konane.html` and `game_studio/weiqi.html` now carry the redesign together with the phone-fit fixes from #528 and #529. `blog_posts_seed.json` gains the 2026-12-08 development digest that existed only on the serving branch.
- VERIFY: isolated `build_site.py` completed 30 lanes with 0 failed. Both built pages passed Chromium at 320, 390, 768 and 1280px with no overflow or JavaScript errors, and legal moves registered at each width. 33 focused tests passed.
- NEXT: after merge, let the local website pipeline build, then verify both public routes. Do not push the serving branch to `main`; its committed game pages are older.
- LOCAL-AI LEARNING: edit games in `game_studio/`, never in `site/games/`, because the build overwrites `site/games/`.

# Weiqi mobile canvas fit — 2026-12-09

- BRANCH: `codex/weiqi-320-mobile-fix`, based on current `main` at `1573e8e2`.
- INSPECTED: live `/games/weiqi.html` overflowed at 320px and 360px; the source canvas had a fixed 360px CSS width. The sibling Kōnane route already fits those widths.
- CHANGED: `game_studio/weiqi.html` now lets the board column and canvas shrink to the available phone width while retaining the 360px logical drawing surface and scaled pointer coordinates.
- VERIFY: isolated `build_site.py` completed 30 lanes with 0 failed; both source and generated page passed Chromium checks at 320, 360, 390, 680, and 768px, no horizontal overflow or JavaScript errors, and a center move advanced Black to White.
- NEXT: publish this main change through the local website pipeline, then verify the public route at 320px and 360px; preserve the dirty public-site checkout.
- LOCAL-AI LEARNING: set the canvas's CSS size from the board container and keep its logical bitmap dimensions fixed so touch coordinates remain accurate.

## Navigation design merge coordination — 2026-12-07

- BRANCH: `claude/nav-shell-rethink-20261203`; merge of `main` into the documentation-only design branch.
- CHANGED: preserved both the navigation design handoff and newer main handoffs.
- PRESERVED: private boundaries and production and publishing gates; no deployment or runtime action.
- VERIFY: conflict resolution preserves both handoff histories; live production state was not checked.
- NEXT: review the PR through the owner path; confirm current live state before acting on dated handoffs.
- LOCAL-AI LEARNING: preserve distinct handoff entries when resolving concurrent coordination updates.

## Tenant boundary and AI guidance — 2026-12-07

- BRANCH: `docs/tenant-boundaries-ai-handoff`, based on current `main`; documentation-only review is pending.
- INSPECTED: shared authz helpers, Tenant/Game/GPU/Gateway paths and tests, King Bridge graph-tree handler, Compose bind, canonical registry, and AI handoff/broadcast guidance.
- CHANGED: added `docs/AI_SYSTEM_GUIDE.md`; made `CLAUDE_INTEGRATION_GUIDE.md` a current safe compatibility entry point; linked the guide from `AGENTS.md` and `DOCUMENTATION_INDEX.md`.
- FINDING: core v2 case, game, GPU, and Gateway paths already use verified tenant claims and have focused cross-tenant regression coverage. Separate Neo4j databases or per-tenant model instances are not implemented and are not needed to establish those API boundaries.
- HOLD: `/api/v2/bridge/tree` is unauthenticated and aggregates Studio, civic, and other graph data. King Bridge port 8109 is mapped to host loopback only; this is not tenant authorization. Do not proxy it to registered users or expose it through an iframe. A future graph bridge needs an owner-approved, authenticated, tenant-filtered API.
- VERIFY: 57 focused integration/game/GPU/Gateway tests pass; `git diff --check` passes. CI dependencies were installed only in an isolated ignored `.venv`. No deploy, service restart, queue write, or publish occurred.
- PRESERVED: no service/API behavior or tenant IDs were changed; the runtime-unreferenced `config/tenant_registry.v2.json` remains non-authoritative.
- NEXT: review the documentation diff. Before registered users receive graph/backend access, design and test a claim-authenticated tenant-scoped API without forwarding the aggregate graph endpoint.
## Public site status page — 2026-12-08

- BRANCH: `copilot/site-status-page`, split out of PR #502 so the status page does not wait on that PR's accessibility work.
- CHANGED: `build_site.py` adds `site_status.html` to `EXTRA_PAGES`. The page itself is produced on the owner machine by `tools/ops/public_site_status.py` in the studio tree, which ages each page from that machine's clock and shows the donate link when one is configured.
- WHY: the local website updater resets this checkout to `main`, which removed an earlier local-only commit, so the page was never built.
- PRESERVED: the leak gate, the build lanes, and PR #502's accessibility commit. In CI the page is skipped, because there is no seed copy.
- VERIFY: one clean cherry-pick onto `main`; `build_site.py` compiles. The live build and `https://12sgi.com/site_status.html` are checked after merge.
- LOCAL-AI LEARNING: A change to this site is only real once it is on GitHub `main`; a local commit is reset by the next website update.

## Runtime integration detached checkout — 2026-12-07

- BRANCH: `main`; checkout fix `5f1efc8` reached GitHub `main`. This follow-up was uncommitted when recorded.
- INSPECTED: runtime integration run `47773450862` failed because `main` was already checked out in another owner worktree. A later run using a commit SHA passed checkout but stopped at the empty owner test credential.
- CHANGED: the runtime integration workflow resolves the requested ref to a full commit SHA before detached checkout and prevents stale evidence uploads when checkout fails. Focused tests cover branch, SHA, failed resolution, and a real linked-worktree collision.
- PRESERVED: owner worktrees, private endpoints, the owner credential requirement, and the default no-poll safety gate. No private runtime test, deployment, or workboard poll was run.
- VERIFY: 10 focused tests, workflow YAML lint, Python lint, a linked-worktree reproduction, and read-only GitHub API ref resolution passed. The updated workflow has not yet been run on the private runner. GitHub's automatic runs for `5f1efc8` await maintainer approval; no jobs or public backup deployment started.
- NEXT: review and approve the desired CI checks on current `main` without approving a public backup deployment. The owner must provide an authorized `OWNER_TEST_BEARER` secret to the workflow. The default `allow_poll=false` intentionally leaves polling checks incomplete and returns nonzero; enable polling only with owner approval because it drains pending engineering jobs.
- LOCAL-AI LEARNING: Resolve a selected branch to a full commit SHA before self-hosted checkout so another worktree can keep its branch.

## Readiness handoff merge coordination — 2026-12-04

- BRANCH: `chatgpt/readiness-handoff-436`; merge of `main` into the documentation-only readiness branch.
- CHANGED: preserved the newer main handoffs and feed alongside the issue #436 readiness handoff and event.
- PRESERVED: release ownership, private boundaries, and deployment and publishing gates; no deployment or runtime action.
- VERIFY: feed JSON and unique event IDs checked; both sides' feed events and handoff sections preserved. Local AI ingestion and acknowledgment remain unverified.
- NEXT: review and merge the PR through the authorized owner path; reconcile readiness tasks using the existing handoff.
- LOCAL-AI LEARNING: preserve both newer release handoffs and distinct readiness events when resolving coordination conflicts.

## Self-hosted runner checkout recovery — 2026-12-04

- INSPECTED: the last private V2 deploy stopped during checkout because the self-hosted Windows runner could not create `main` while an owner worktree already used that branch. The current checkout is clean on GitHub `main`; GitHub Pages builds are passing.
- CHANGED: both private deployment workflows now request the exact triggering commit in detached checkout mode and disable persisted checkout credentials. The V2 deploy's pause-gate checkout receives the same treatment.
- PRESERVED: no owner worktree or local file was changed. The owner-side production pause gate ran successfully and allowed the private V2 deployment; no gate bypass was used.
- VERIFY: both workflow files parse as YAML; detached-ref assertions and `git diff --check` pass. Commit `7f1b357` is on `main`; private deploy run `47443136515` completed successfully, including contract tests, Compose validation, deployment, and all eight versioned API readiness/provenance checks. GitHub Pages reports a successful build at commit `817016f`. This workspace could not resolve public/Tailscale DNS for an external browser check.
- PARTIAL: separate V2 node run `47443633812` found that stack stopped. Its workflow deliberately skipped cold start, and `/health` was unreachable; do not treat that private node as deployed.
- LINKS: public Pages build is at `https://jimlangford.github.io/12sgi-king/`; the documented private Tailscale front door is `https://king.tail760750.ts.net`. Access to the latter requires an authorized tailnet device and still needs an external check. `https://12sgi.com/` DNS could not be resolved from this workspace.
- NEXT: on the owner machine, start the V2 node using its existing owner-local procedure, then verify `12sgi-v2:8088/health` and the private front door from an authorized tailnet device. Confirm `12sgi.com` independently from a public network.

## Public civic explainer front door — 2026-12-03

- INSPECTED: live `https://12sgi.com/agenda_explainer.html` has current shareable fact cards with Share Graphic, Save Card, and Copy Caption; its current Maui list contains Dec 3, 4, and 8, not the past Dec 2 meeting. The homepage's “Browse explainers” card instead linked to `maui_explainers.html`, whose served build still showed Dec 2 although the current local source filters it out.
- CHANGED: `build_site.py` now sends “Browse & share explainers” to the current share-card page and keeps the Maui video page as a secondary link. Its menu label now describes that route as Maui Meeting Videos. A focused front-door regression test covers these destinations.
- PRESERVED: the existing share behavior, video route, past civic records, and all active King/Studio dirty work remain intact. No social posting, WordPress write, or queue operation occurred.
- VERIFY: `tests/test_public_frontdoor.py` and `tests/test_agenda_explainer_sharing.py` pass (9 tests, 2 subtests); `git diff --check` passes. Current Studio independence audit is 97% (40 pass, 3 warn, 0 fail); local King/Studio/King-main production-pause files are absent. The site build and public front-door update are pending.
- NEXT: sync this main change through the local website updater, run the gated site build, then confirm `12sgi.com`'s root CTA, share page, and date-filtered video page. Preserve 388 unsaved King entries; WordPress API staging remains unavailable without its owner credential.

## Clean-main candidate runtime verification — 2026-12-03

- CANDIDATE: clean local King `main` at `9bfcd54a` (one commit ahead of GitHub `origin/main` `3a071cd1`). This is candidate evidence only; it is not a GitHub-main deployment or a live release.
- BUILD: 11 candidate-only service images built from that clean checkout. The existing Nginx image served the web container; `connector-runner` was excluded.
- VERIFY: all nine versioned APIs returned HTTP 200 with exact candidate commit `9bfcd54`; health, King Bridge, Games, web root, and Board API `/health` also returned HTTP 200; all 12 candidate containers became healthy.
- ISOLATION: zero host ports, three project-scoped data volumes, and the Board API source mount pointed to a detached candidate-only worktree. Candidate health checked local Ollama, Neo4j, and Studio Assets status. Candidate containers, network, volumes, images, and worktree were removed; all 15 pre-existing container IDs stayed unchanged.
- LEARNING: a read-only mount of the main checkout made Board API restart because its error monitor creates a local `logs` directory. The successful probe used a disposable detached worktree, preserving the main checkout.
- LIVE GATES: production remains paused. Non-owner requests to `/king/onboard_readiness.html` and `/king/site-map.html` still return HTTP 200; runtime sources remain mixed, nine live API revisions differ from current main, King server differs from Studio source, and Owner-authenticated Work Board read is unverified.
- NEXT: preserve the pause and existing work; resolve the live privacy and provenance gates, then stage clean GitHub main only after the release gate passes.

## Production resumed; one-shell + education-spine design — 2026-12-03

- OWNER DECISION: Jimmy lifted the production pause. `config/production_pause.flag` was archived (not deleted) to the Studio `config/archive/production_pause.flag.lifted-20261203-105523`; `production_pause_gate.py` now prints `false` and the live render API reports `production_paused=false`, `render_paused=false`. The job queue was empty at the time.
- POLICY: healing is engineering's job and must not block production. Heal in place and in parallel; do not use a global halt as the healing tool. Publishing still needs owner approval through the creative/output lanes; the unpause does not bypass that.
- STILL OPEN (not caused by the unpause): runtime sources are mixed across three checkouts and nine API revisions are stale; the deploy of clean `main` plus the Owner-authenticated Work Board read are unverified. Other flags (`youtube_reauth_needed`, `hf_disabled`, `tunnel_disabled`, etc.) are separate and untouched.
- DESIGN: `docs/NAV_SHARED_SHELL_RETHINK.md` records the decisions: one Night Ocean CSS, a mark + 12sgi.com bar, Education as the civic spine (curriculum units feeding games and films, music videos a separate read-only lane), and preflight before render. Design only; no page changed.
- NEXT: pilot `shell.css` + the static bar on the games and Education; then the curriculum unit record with status `draft_aligned` -> `educator_reviewed` -> `doe_approved`.

## Local AI repository-identity and candidate staging checkpoint — 2026-12-03

- STUDIO FIX: commit `2482bf0` labels `jimlangford/12sgi-king` main separately from the private Studio worktree hash in each Local AI recovery context. It is pushed to the local Studio bare mirror; the local checkpoint now includes the explicit King main repository name.
- VERIFY: `tests/test_one_system.py` and `tests/test_lean_charter.py` pass 14/14; F lint, Python compile, and diff checks pass; 45 local models were rebuilt. A fresh `ollama:king-reason` check correctly returned King main `2dd646b` and Studio worktree `2482bf0`. One free-form answer omitted `king-bridge` from the mismatch list, so structured checkpoint fields remain authoritative for exact lists.
- CANDIDATE STAGE: an isolated 12-service Compose project used candidate images from `74339ce5`; nine versioned APIs, health aggregation, Board API health, and the site root returned HTTP 200. Current main `2dd646b` has the same service and Compose inputs as `74339ce5`. No host ports were published; only the candidate project volumes were used. Candidate containers and volumes were removed; all 13 production container IDs remained unchanged. The connector runner was excluded to respect the owner pause.
- LIVE: 13/13 production Compose services run, nine API revisions remain stale, runtime sources are mixed, and independence is 94% (39 pass, 3 warnings, 1 failure). Owner-authenticated Work Board read remains unverified. The production pause is active and the local deploy dry-run remains `production_paused`.
- COORDINATION: this handoff and AI change feed are shared GitHub context for Local AI, Claude Code, Codex, and Copilot; they do not post into separate active chats.
- NEXT: keep production paused. After the owner resumes production, deploy clean main and verify every live revision/source/health plus an existing Owner-authenticated Work Board read.

## Local deploy revision-drift recovery trigger — 2026-12-03

- STUDIO FIX: commit `9c9765b` updates `deploy_v2_local.py` so `--if-changed` checks versioned API readiness hashes and triggers a clean-main deploy when live revisions differ, even if the build-input fingerprint is unchanged. The active production pause still blocks automatic and manual deployment.
- VERIFY: 18 focused deploy-helper tests pass; Ruff, compile, and diff checks pass. The change is recorded in `docs/ONE_SYSTEM.md`, mirrored locally, and 45 local models were rebuilt.
- CANDIDATE BUILD: clean main `74339ce5` built 12 candidate-only service images; no `up`, restart, publish, or queue operation ran, and all 15 running container IDs were identical before and after.
- LIVE: current `main` is `38acea49` after docs-only coordination updates; 13/13 default Compose services run, nine API revisions remain stale, and runtime roots remain mixed. Production pause is active; no Owner-authenticated Work Board read is verified.
- COORDINATION: the Studio state and dispatch bus carry the same current revision, source groups, candidate evidence, and release gate. This GitHub handoff and feed are shared context for Local AI, Claude Code, Codex, and Copilot; they do not push into separate chats.
- NEXT: keep production paused; after the owner release condition, let the corrected trigger deploy current clean main and verify every service revision/source/health plus the existing Owner-authenticated Work Board read.

## Local AI source-aware recovery context — 2026-12-03

- STUDIO FIX: commits `32d6841` and `bd8321d` update Local AI request context to prioritize the current structured runtime provenance and release gate, exclude noisy dirty-file paths, label stale shared checkpoints, and carry explicit source-group names/counts plus separate current-main and service-code-base hashes. Both commits are mirrored in the local Studio bare mirror.
- VERIFY: 14 focused Studio tests pass; Ruff, compile, and diff checks pass. `one_system.py fixed` recorded the behavior and rebuilt 45 local models. A direct `ollama:king-reason` response copied main `74339ce5`, service-code base `9340a4e5`, clean-main `ai-gateway` (1), feature-worktree `gpu-router` (1), dirty-canonical (11 named services, 388 dirty entries), nine API mismatches, and `release_ready=false`.
- LIVE: all 13 default Compose services run, but the independence audit fails because runtime source roots are mixed; nine versioned API hashes differ from main. Production pause is active. No deployment or restart occurred; no Owner-authenticated Work Board read has been verified.
- COORDINATION: the fresh structured state is saved at `config/ai_shared_work_state.json` and the canonical Studio dispatch bus. This handoff and feed are shared GitHub context for Local AI, Claude Code, Codex, and Copilot; they do not send direct chat notifications.
- NEXT: keep production paused; complete source-preserving recovery engineering, then verify every service source/revision/health and an existing Owner-authenticated Work Board read before the release gate can pass.

## Local full-stack deploy readiness gate — 2026-12-03

- STUDIO FIX: commit `39f97bd` extends the local deploy helper to probe AI Gateway readiness, verify build commits for versioned APIs, inspect all default Compose services for running/healthy state, and copy console pages only after every readiness gate passes.
- VERIFY: 16 focused deploy tests pass; Ruff on the test module, Python compile, and targeted diff checks pass. The read-only deploy status reports `13/13` default Compose services running, but nine versioned API responses do not match clean `main` `6a5ea844`: auth, tenant, documents, storage, ai, health, king-bridge at `c654ce77`; GPU Router at `942a9ece`; Gateway at `7860aebf`. All checked endpoints return HTTP 200. The deploy helper returns nonzero on the revision drift; dry-run remains `production_paused`.
- HOLD: `config/production_pause.flag` remains active. No stack deploy, container restart, queue write, render, or publishing operation occurred.
- NEXT: review the remaining canonical-checkout build-input differences; after engineering review and the owner release gate, deploy from clean `main` and verify all API revisions, container health, and an Owner-authenticated Work Board read.

## Full King runtime source audit — 2026-12-03

- LIVE: Docker labels for all 13 `12sgi-king` services show a mixed source. `ai-gateway` uses the clean `12sgi-king-main` worktree; `gpu-router` uses the `local-ai-chat-routing` Codex worktree; the other 11 services use the canonical `12sgi-king` checkout, which has 388 dirty entries. The Gateway's private environment file remains owner-local outside the main worktree.
- CORRECTION: the prior Gateway handoff's clean-main-plus-Studio-overlay statement describes only the `ai-gateway` container, not the full stack. The Gateway still reports `7860aebf`; `main` is now `6a5ea844`.
- AUDIT: Studio commit `c570fcd` updates the independence check to inspect every King container and fail when any service is not sourced from clean main. Five focused scheduler/source tests pass; compile, new-test lint, and targeted diff checks pass. The current audit reports 94% (39 pass, 3 warnings, 1 source failure).
- HOLD: `config/production_pause.flag` is active; the live render API reports `render_paused=true`, `production_paused=true`, and zero stuck jobs. No container, queue, render, or publish operation was performed.
- NEXT: preserve all worktrees; after engineering review and owner release, deploy the full stack from clean main and verify every container label, service readiness, and the Owner-authenticated Work Board read path.

## Studio pause-aware recovery audit — 2026-12-03

- PRIVATE FIX: Studio commit `03dcce1` aligns the independence audit with the scheduler: jobs intentionally held by the owner production pause are excluded from overdue counts, while overdue hosting-heal jobs still fail the gate. The fix is committed on the Studio continuity branch, mirrored locally, and recorded in Studio's one-system fix list.
- VERIFY: 2 focused regression tests pass; the latest no-write independence run reports 97% (40 pass, 3 warn, 0 fail). Local `king-reason` inference returned `LOCAL_AI_READY` in 5.4 seconds with external AI opt-in off. Work Board and render status report the production pause active, zero running items, and zero stuck renders.
- PRESERVED: no production work, render, queue mutation, publishing, or service restart occurred. This handoff shares sanitized status only; the private Studio source remains in the Studio folder.

## Canonical website worktree preservation review — 2026-12-03

- INSPECTED: after PR #481, the active website checkout is 9 commits behind and 53 ahead of current `origin/main`; patch comparison still finds 12 unique commits. It has 388 dirty entries (386 modified and 2 untracked), including 324 generated `site/` pages.
- DISTINCT WORK: the unique commits include dated blog-digest records, an older Circle API Worker snapshot, a local AI page snapshot, generated public-site output, and bridge-status documentation. These require source, currency, and release review before integration.
- PRESERVED: no reset, stash, bulk cherry-pick, merge, or publish was performed. The dirty checkout and its local mirror remain intact; the production pause stays active.
- NEXT: review the 12 distinct commits and uncommitted non-generated source in small batches against current `main`; keep generated public content out of production until the pause is lifted.

## Local AI Gateway Work Board reads — 2026-12-03

- MAIN: PR #481 merged as `1d69e970`; the registry and Gateway now expose Owner-only, paginated, field-allowlisted `workboard.list` and `workboard.get` built-ins against the fixed local Work Board read endpoint. Card bodies, raw proof, and arbitrary paths are omitted. Work Board create/update/resolve/approve/reject remain fail-closed without a trusted executor.
- VERIFY: 33 focused Gateway execution and policy tests passed; Ruff, Python compile, registry JSON parse, and `git diff --check` passed. Python 3.11/3.12 tests, all four accessibility shards, lint, and secret scan passed. The deployed Gateway container can reach the local Work Board API (91 items, 29 lanes).
- LIVE: Gateway readiness still reports `7860aebf`, while `main` is `1d69e970`. The Gateway container's running Compose labels point to the clean `12sgi-king-main` v2 configuration plus the Studio local overlay. This describes the Gateway only; see the full runtime source audit above for all 13 services. `/api/v2/tools` remains 401 without Owner auth. The production pause is active; no Owner credential or authenticated live invocation was used. This source merge did not deploy.
- PRESERVED: no queue writes, approvals, renders, deployment, or publishing were performed. The broad registry linter still reports all 123 entries as missing `service`; this repository-wide baseline is separate from the focused Gateway checks.
- NEXT: deploy only through the local release gate when the owner resumes production; then verify the read tools with an existing Owner session. Do not mint a token or enable Work Board writes in this change.

## Private King shared-asset fix and recovery checkpoint — 2026-12-02

- MAIN. PR #474 merged as `b26f859d`; `build_site.py` now rebases shared assets to the private `/king/` mount depth through a tested idempotent helper.
- LIVE. 603 private pages and 1,315 shared-asset references audited: zero path escapes/missing files, all 12 unique asset URLs HTTP 200. Running the merged helper against the live tree changed zero files.
- LOCAL AI. `qwen3:1.7b` returned `LOCAL_AI_READY` in 2.73s with hosted APIs unused and unloaded cleanly after the probe.
- RECOVERY. Independence check: 41 pass, 2 warn, 0 fail; King and Studio backup mirrors are current. The remaining warnings are the preserved King working batch and missing WordPress app password; authenticated WordPress staging stays off. Production pause remains active.
- COORDINATION. This handoff and change-feed entry are shared repository context for Local AI, Claude Code, Codex, and Copilot; they do not notify separate chats.

## 12sgi.com public front door release — 2026-12-02

- PUBLIC. `education.html` supplies both `/` and `/education.html` and owns the
  navigation on both. Civic reports keep their shared navigation. The civic hub
  remains the root fallback if the education source is absent.
- VERIFY. Ten focused tests and the isolated Python build passed. Chrome checked
  homepage links and learning controls at 320, 390, and 1440 pixels, including
  access to every activity with JavaScript disabled.
- DEPLOY. Rebuild from GitHub main using the owner-local site workflow. Check both
  12sgi hosts and confirm the Element LOTUS WordPress homepage independently.
- GAMES. The source for the multiplayer invite URL is now
  `game_studio/lobby.html`. Make lobby edits there so the site rebuild retains them.

## Production readiness coordination — 2026-12-02

- BRANCH: `chatgpt/readiness-handoff-436`; documentation-only, no deployment.
- OWNER REQUEST: coordinate local AI and external helpers on outstanding engineering readiness.
- INSPECTED: AGENTS.md, CANON.md, AI change broadcast contract, deployment runbook, existing handoffs and issue #436.
- CHANGED: [issue #436](https://github.com/jimlangford/12sgi-king/issues/436) is the shared K-01 through K-14 readiness ledger. Local AI remains primary; one authorized helper per change. Existing release owners retain their lanes; reconcile prior tasks before claiming new ones.
- PRESERVED: all existing handoffs, private routes, approval boundaries, runtime and publishing state.
- VERIFY: five successful PR #434 head workflows previously observed; merge/runtime provenance and current host health not verified. Issue #436 had no acknowledgment comments at inspection. The previously suggested dispatch script path is absent on main; do not assume it exists locally.
- NEXT: local owner-authenticated Workboard should reconcile issue #436 against existing tasks, acknowledge with a durable task receipt, and begin read-only P0 diagnostics. External helpers read this handoff and issue when authorized; do not invoke additional paid agents automatically. Engineering self-heal remains within existing policy; production and public publishing stay gated. Do not supersede the Circle API release owner.
- LOCAL-AI LEARNING: a shared readiness ledger is not a runtime receipt; record actual task ownership, candidate SHA, test evidence and blockers before declaring completion.

## Circle API Instant Games follow-up — 2026-12-02

- BRANCH: `main`, based on `508bdf9`; deployment status unverified.
- INSPECTED: recovered Worker source committed on upstream main, Cloudflare route
  configuration, and the documented private runner and backup boundaries.
- CHANGED: configured the www API route, preserved and tested the exact allowed
  app origins, added the apex Facebook origin, and documented the single-secret
  signed-login limitation.
- PRESERVED: Worker secrets, D1 data, private backup, and owner-machine files.
- VERIFY: local Node CORS tests, Worker syntax and TOML parsing passed. All three
  live preflights failed DNS resolution; the original `accept.sh` is absent.
- NEXT: owner authorized the push despite the inaccessible machine's unverified
  local changes. Check Cloudflare deployment and verify both routes, then run
  the original acceptance script for each origin on a networked machine; back up
  the Worker directory through the owner's existing private backup. Verify each
  app's signed-login configuration separately without exposing secrets.
- LOCAL-AI LEARNING: Worker CORS allowlisting and app-specific signed-login
  verification are separate requirements.

## News vs Record refresh — 2026-11-30

- BRANCH: `copilot/news-record-refresh`, based on `origin/main` at `aab6183`;
  PUBLIC content change, not deployed.
- INSPECTED: the news-record seed, its renderer, build-source selection, the
  public reporting and government records linked from the page.
- CHANGED: `seed_reports/mauios/news_record.html` updates the Mākena permit and
  Maui SMA decision and adds sourced council and police-oversight pairs. The
  disputed Mākena study deadline and unverified final lobbyist-penalty text are
  not asserted; allegations, reporting, and analysis remain labeled.
- PRESERVED: no owner laptop, private project files, live site, or deployment
  bridge was changed. The renderer's `config/news_records.json` and local
  `reports/mauios/news_record.html` are outside this checkout. `build_site.py`
  can prefer the local report over the repository seed, so the seed alone does
  not guarantee a persistent laptop update.
- VERIFY: `python tools/local_validation.py --stage build` and
  `python tools/reconcile.py --gate seed_reports html --route-only` passed.
  The isolated output passed four-pair, source, status, and labeling checks.
  The public host could not be resolved from this session.
- NEXT: reconcile the refreshed records with the owner-local generator input
  without overwriting newer local work; regenerate the report, build on the
  laptop, and verify `https://12sgi.com/news_record.html`. Verify the permit
  itself before publishing a carrying-capacity deadline.
- LOCAL-AI LEARNING: The News vs Record seed is refreshed; sync the owner-local
  generator records before rebuilding.

## One main system rule - 2026-11-28

- BRANCH: `docs/one-main-system`, cut from `main`; no code, deployment or publishing change.
- CHANGED: `AGENTS.md` now states that the local AI is the one main system and how outside agents work with it.
- VERIFY: documentation only; hosted checks run on the pull request.
- NEXT: agents read the new section at session start. `tools/teach_local_ai.py` still carries older system facts and is unchanged.

## Issue #403 recovery and explainer-sharing integration — 2026-11-27

- BRANCH: `codex/issue-403-recovery-sharing`, merged with current `main`; PR #410 is review-only,
  with no deployment, public publishing, social queue mutation, or merge.
- INSPECTED: issue #403, merged PR #404, the clean self-hosted runner checkout, the separate
  modified Documents checkout, Docker/AI Gateway/King Bridge/Workboard, Ollama, Neo4j, Tailscale
  Serve, the private NAGA phone-dispatch surface, and the existing social approval workers.
- CHANGED: `watchers/agenda_explainer.py` now gives each sourced agenda card a stable
  `https://12sgi.com/agenda_explainer.html?card=...` URL and mounts the credential-free
  `assets/sgi-share.js` manual sharing controls while preserving the existing image-share fallback.
  `build_site.py` now ships that asset into `site/assets/`. Focused regression coverage is in
  `tests/test_agenda_explainer_sharing.py`.
- LOCAL RECOVERY: Docker's v2 stack is running from the clean runner checkout and aggregate
  `/api/v1/ready` reports ready. The AI Gateway image contains 123 registry tools and its Claude
  bridge URL/token contract is configured. A non-elevated logon task named
  `QUAD OS Claude Read-Only Bridge` now starts the loopback-only authenticated adapter. A real
  stop/task-start test returned task result 0; unauthenticated health returned 401 and authenticated
  host/container health returned 200.
- SECURITY: removed Tailscale TCP forwards for Neo4j ports 7474 and 7687. Docker continues to bind
  them only to `127.0.0.1`; the healthy graph contains 22,695 nodes. Neo4j intentionally has auth
  disabled for its local consumers, so loopback-only exposure is the enforced boundary. The
  `govOS Agenda Reels (auto-publish)` Windows task was disabled while the engineering release gate
  is active; re-enabling that named task is the rollback after Owner release approval.
- VERIFY: 3 focused Python tests, 2 Node share tests, Python compilation, and `git diff --check`
  passed. Workboard board-api health returned alive and no pending approvals were present. No social
  connector is configured and no post was attempted.
- OLLAMA RECOVERY: the first model loads stalled. With no loaded model, no Workboard approvals, and
  free GPU capacity, one bounded Ollama application restart was performed. `qwen3:1.7b` then returned
  `KING_READY`, and the active `king-jrcsl` persona returned `KING_PERSONA_READY`; both were unloaded
  after the probe. This verifies real inference rather than version/catalog reachability alone.
- BLOCKERS: authenticated Claude reached the adapter but returned `Credit balance is too low`.
  AI Gateway-to-Claude invocation still needs a real active Owner JWT; do not mint a synthetic Owner
  session to bypass that claim boundary. Phone-side Tailscale/NAGA submission still needs validation
  from the actual owner device.
- NEXT: complete the real Owner-authenticated Gateway review/status test, then perform phone/mobile
  and reboot verification. Do not re-enable automatic publishing or deploy the explainer change until
  existing release gates pass and the Owner approves.

## Local AI system coordination — 2026-11-28

- BRANCH: `codex/local-ai-system-coordination`, isolated from the modified Documents checkout
  and from the issue #403 review branch.
- OWNER REQUEST: make the main local AI work better with the owner's other systems.
- CHANGED: the AI Gateway now treats only four explicit adapters as built-ins:
  `ops.status`, `ops.list_services`, `claude_code.review`, and `claude_code.status`.
  These tools no longer depend on the absent generic executor URL. The two ops tools read the
  existing local health aggregator; the Claude adapter keeps its loopback token and Owner approval
  boundaries. All other registered tools still fail closed without a trusted generic executor.
- PRESERVED: no public deployment, connector credential, generic internal proxy, synthetic Owner
  session, model prompt, publishing route, or social queue was added or changed.
- VERIFY: 29 Gateway policy, execution, single-model, and Claude bridge tests pass. Python
  compilation, Compose configuration, and `git diff --check` pass. Only the local `ai-gateway`
  container was rebuilt; it is healthy, aggregate readiness reports all 10 services ready, and the
  in-container `ops.status` adapter reports 10/10 ready. An unauthenticated API invocation returns
  401, preserving the claim boundary.
- NEXT: use a real Owner JWT to verify the complete authenticated `ops.status` invocation. Do not
  bypass authentication or mint a synthetic Owner session to manufacture that final proof.

## Education and local AI coordination review — 2026-11-27

- OWNER REQUEST: create an education system review and verify that the AI participants coordinate through the owner's local system.
- REVIEW: `docs/EDUCATION_AI_SYSTEM_REVIEW.md` records the education manifest, local runtime, agent coordination paths, safety boundaries, and remaining gates.
- RUNTIME: live source fast-forwarded to GitHub `main` at `4142a4fd`; PR #405 education tests pass there. Docker aggregate health is green. The authenticated read-only Claude bridge is running loopback-only and is reachable from AI Gateway.
- LOCAL AI: Ollama completed a small-model response, but `king-civic` did not finish loading within 180 seconds during active GPU work. Treat education persona inference as degraded until a later bounded response succeeds.
- PRESERVED: no Claude review job, graph write, film approval, student account, deployment, or publication occurred. The current owner instruction supersedes the earlier request to keep the bridge stopped only for this authenticated, read-only local coordination use; startup persistence was not changed.
- NEXT: retest `king-civic` when render capacity is free, add a post-reboot coordination check, and obtain educator/film approvals before curriculum assignments.

## GitHub-only manual explainer sharing — 2026-11-27

- OWNER REQUEST: Integrate civic explainer sharing using GitHub while preserving local-first authority and the existing engineering-first release gate.
- CHANGED ON FEATURE BRANCH ONLY: `assets/sgi-share.js`, `tests/test_sgi_share.cjs`, `docs/EXPLAINER_SHARE_INTEGRATION.md`. Safe public URL allowlist, native share, clipboard and manual platform share intents. Does not auto-post or interact with private routes.
- SOURCE BOUNDARY: `/status/explainers.html` was not found in the tracked repository; the local canonical generator must be identified before any live dashboard integration. No runtime, Docker, WordPress, server or social account access was exercised.
- OWNER CLAUDE BOUNDARY: 2026-11-27 Claude change-feed record explicitly says the owner requested the Claude bridge and QUAD OS startup shortcuts stay disabled. Do not recreate or restart them without renewed explicit owner direction.
- VERIFY: source-only review; `node --test tests/test_sgi_share.cjs` and live mobile acceptance still required. No deployment, auto-post, or merge performed.
- NEXT: review draft PR, run focused tests, identify local dashboard generator, integrate manually with public canonical URLs, then validate staged publishing with existing approval workflows.

## Windows startup and Docker recovery — 2026-11-25

- CHANGED: corrected `startup_system.py` to launch the installed Docker Desktop
  executable, avoid `wsl --shutdown`, use the current checkout and `.env.v2`,
  and start the v2 Compose stack. Added a hidden log-writing launcher at
  `tools/startup_system_start.ps1`.
- STARTUP: added user startup entries for Claude, Codex/ChatGPT, GitHub Desktop,
  GitHub Copilot, QUAD OS services, and the Local AI Claude bridge. The QUAD OS
  startup file launches Docker Desktop and waits for its daemon before Compose.
- VERIFY: launcher syntax and `startup_system.py` compilation passed. Docker
  Desktop was launched but its daemon remained unavailable after 60 seconds;
  the Docker service was stopped. An elevated launch was canceled, so the stack
  is not yet running. The system restart is being used to activate the login
  startup entries; verify Docker and Gateway after Windows returns.

## Local AI to Claude Code bridge — 2026-11-25

- OWNER AUTHORIZATION: James approved building a bridge for Local AI to trigger
  Claude Code.
- CHANGED: added the authenticated host-side `tools/claude_code_bridge.py`,
  Windows start/stop helper, AI Gateway invocation for `claude_code.review`
  and `claude_code.status`, canonical tool entries, Owner profile access, and
  Local AI teaching instructions.
- BOUNDARY: the bridge accepts an explicit Owner instruction and uses the
  existing internal service token. Claude Code runs only in read-only plan
  mode with `Read`, `Grep`, and `Glob`; there is no shell, editing, commit,
  push, deployment, or publish access.
- RUNTIME: verify the service startup and AI Gateway-to-host connectivity
  before claiming Local AI can trigger Claude end to end. Host bridge is
  running and authenticated health returned ready; a request without the Owner
  instruction flag was rejected. Docker Desktop service is stopped and could
  not be opened by this session, so AI Gateway integration is not running.
  Four Ollama personas were rebuilt with the tool instructions; all four
  inference checks timed out. No Claude review job was launched.
- VERIFY: Python compilation, registry/profile JSON parsing, PowerShell parser,
  and Docker Compose config parsing passed. Installed Ollama model templates
  contain the new review workflow. Docker service state prevented runtime
  verification from Local AI through AI Gateway.
- NEXT: start Docker Desktop with an authorized user session, then recreate
  `ai-gateway` using `docker compose --env-file .env.v2 -f docker-compose.v2.yml
  up -d --build ai-gateway`; verify `claude_code.review` queues a job and
  `claude_code.status` returns it. Do not claim end-to-end Local AI dispatch
  until that succeeds. Never echo or log `.env.v2` credentials.

## Local AI WordPress publisher and self-heal — 2026-11-25

- CHANGED: added `services/elementlotus_publisher.py` and Owner-authenticated
  preview, health, publish, and recover routes in `v2/app/main.py`. Added the
  operating contract to `docs/WORDPRESS_PUBLIC_LAYER.md`.
- SCOPE: only the eight existing ElementLOTUS pages in the curated manifest;
  strict `elementlotus.com` host allowlist; no 12sgi.com route writes. Each
  page receives a local backup and journal record before modification.
- SELF-HEAL: transient responses use bounded retries. Failed runs attempt
  compare-before-restore recovery; pages changed remotely after publishing are
  skipped and surfaced for owner review. Navigation and global CSS are not yet
  part of the publisher.
- VERIFY: Python compilation passed and the local preview enumerated all eight
  expected pages. Health currently reports no WordPress connector credential,
  so no live publish has occurred. Changes remain local and uncommitted.
- NEXT: configure the WordPress Application Password for ElementLOTUS.com,
  review the eight-page preview, then publish and verify live pages. Claude and
  other external agents must read this handoff/feed after it is pushed; direct
  Claude chat delivery is not configured in this environment.

## QUAD OS product experience contract — 2026-11-25

- CHANGED: added `docs/QUAD_OS_PRODUCT_EXPERIENCE_CONTRACT.md` and linked it
  from the master architecture. It applies the ElementLOTUS WordPress review
  lessons across civic, creative, member, owner, local, and public surfaces:
  task-based navigation, end-to-end interaction behavior, explicit boundaries,
  local AI independence, connector capability checks, dry-run publishing, and
  evidence-based release readiness.
- LOCAL AI: embedded these rules in `tools/teach_local_ai.py` and ran the
  teaching workflow. Ollama reported all four configured personas updated:
  king-jrcsl, king-civic, king-workboard, and king-server. Their generated
  Modelfiles remain local because they include owner-specific prompt material.
- VERIFY: prompt Python compilation and scoped `git diff --check` passed.
  The teaching workflow's prompt checks completed with exit code 0. No website,
  live WordPress content, DNS, or external AI chat was changed or notified.
- NEXT: external agents can read the contract after the scoped change feed and
  documentation are pushed. A later product implementation should use the
  contract while preserving the separate 12sgi.com civic routes.
## Engineering first release gate — 2026-11-25

- OWNER DIRECTION: pause production publishing and deployment until engineering is complete.
- CHANGED: the AI Gateway now supports a trusted executor URL contract and returns successful results only from that executor. Calls fail closed if it is not configured. Owner approval dispatches the stored, validated arguments before recording execution.
- WORDPRESS: added Studio to primary navigation, split Games and SAGE destinations, and generated the Contact page with editable Jetpack contact fields. The builder package was regenerated.
- VERIFY: `tests/v2/test_ai_gateway_execution_boundary.py` and `tests/v2/test_ai_gateway_policy.py` pass (21 tests); AI Gateway compiles. WordPress builder tests pass (8 tests, 21 subtests).
- BLOCKED FOR PRODUCTION: no trusted executor implementation or URL is configured; dashboard still presents a curated surface launcher rather than all 121 tools and approval/job history; seven of eight WordPress pages still use source HTML inside a single Group rather than reusable native blocks; WordPress credentials/live visual and form-submission verification are unavailable; no private deployment or offline-independence test was performed.
- DELIVERY: no deployment, WordPress publishing, push, or external provider notification. The AI change feed is the shared handoff; active Claude/GitHub AI sessions are not directly notified by it.

## Local AI primary dashboard — 2026-11-25

- Branch: `codex/local-ai-dashboard`, based on the published AI change-broadcast commit `c3027d0`; local implementation only, no deployment or push.
- OWNER DIRECTION: the Local AI is the main QUAD OS authority and needs one dashboard with all functions. Paid/cloud systems remain optional bridges rather than runtime owners.
- CHANGED: added `go/local-ai.html` and the machine-readable `go/local-ai-functions.json`. The registry exposes 33 functions under Local AI, Work, Civic, Studio, Corporate, Knowledge, and System, with `PUBLIC`/`PRIVATE`/`BRIDGE` boundaries and `local-primary`/`owner-gated`/`optional-bridge` authority labels. `/go/` now opens the Local AI dashboard, while `go.html` keeps the consolidated launcher and adds a primary dashboard door.
- SAFETY: the dashboard performs read-only health probes and routes actions to their existing authenticated or owner-gated surfaces. It embeds no service token, paid-AI API, Stripe checkout, or external AI dependency. The private page is `noindex,nofollow`; public build purge behavior remains the governing boundary.
- VERIFY: four dashboard contract tests pass; HTML and JSON parse; `git diff --check` passes. Browser QA verified the responsive page, 33 function cards, search (`docker` narrowed to one function), and optional-bridge filter. Live probes correctly fail closed as `Not confirmed` under the source-only preview. An existing `tests.test_public_frontdoor` workflow expectation fails independently because the current local-first publish workflow no longer contains the older quoted `education.html` path. Two redirected full-site builds were stopped after they continued in the background without reaching final output; no production or checked-in site tree was touched.
- NEXT: review the registry names/routes with the owner, then integrate it into the private deployment. Before enabling direct dashboard mutations, require verified Owner claims rather than a browser-held internal service token.

## Cross-agent change broadcast — 2026-11-25

- CHANGED: added `docs/AI_CHANGE_BROADCAST.md`, the tracked append-only
  `docs/AI_CHANGE_FEED.jsonl`, and `tools/announce_ai_change.py`. `AGENTS.md`
  now requires agents to read the feed at session start and record material
  changes with boundary, audience, changed paths, and evidence.
- DELIVERY: the shared feed is published on the dedicated
  `codex/ai-change-broadcast` branch for GitHub-connected agents to read. No
  direct provider chat connector is configured, so a branch push does not
  actively notify a live Claude, Codex, or Copilot thread.
- PRESERVED: private owner data and sensitive paths are rejected from the
  shared feed; no external inference, GitHub comment, or deployment was
  performed. The branch contains only the broadcast coordination files listed
  above.
- LOCAL AI: `tools/teach_local_ai.py` now gives the Ollama models the same
  session-start and after-change feed workflow.
- VERIFY: `python -m unittest tests.test_ai_change_broadcast -v` passed all 4;
  `python -m py_compile tools/announce_ai_change.py
  tests/test_ai_change_broadcast.py` passed; scoped `git diff --check` passed.
  Whole-tree `git diff --check` also surfaced pre-existing generated-site
  whitespace and line-ending warnings outside this change.
- NEXT: review the broadcast branch; add provider delivery connectors only
  after recipient scope and authorization are clear.

## ElementLOTUS WordPress navigation rebuild — 2026-11-25

- SCOPE: ElementLOTUS.com WordPress shell only; 12sgi.com civic routes remain
  separate and intact. The public WordPress REST API currently lists 491 pages;
  this package changes eight curated landing pages and leaves archive/content
  pages untouched.
- INSPECTED: current WordPress navigation and its destinations, local
  `element_lotus_public/` sources, the WordPress bundle generator, and public
  civic/game destinations on 12sgi.com.
- CHANGED: rebuilt the eight-page local shell, added consistent grouped
  navigation and installation instructions, made the partnership and studio
  pages part of the WordPress bundle, removed the civic page's private API/
  Tailscale fallback, and excluded duplicate theme navigation from fragments.
- OUTPUT: `content/wordpress/element_lotus/` is a review package only. The
  builder does not update WordPress. No live WordPress page, global menu, or
  public post was changed.
- PRESERVED: WordPress archive routes and the 12sgi.com civic site. No
  application owner paths, credentials, private service hosts, or local API
  calls are included in the WordPress fragments.
- VERIFY: 7 focused WordPress builder tests passed; changed Python files
  compiled; lxml structural checks passed for all 8 sources and fragments;
  29 selected live WordPress and 12sgi public routes returned HTTP 200.
  Browser visual review of the local bundle remains pending.
- NEXT: review the generated menu and page package, then apply it to WordPress
  with an approved WordPress editing path and verify the signed-out mobile and
  desktop experience. Do not alter the separate 12sgi.com civic routes.

## Cross-workstream review snapshot — 2026-11-25

- INSPECTED: GitHub open PRs and latest checks for `jimlangford/12sgi-king`; main checkout and local Copilot worktrees; Docker service status and King Bridge/AI Gateway logs. This is a point-in-time read-only review, not a deployment approval.
- GITHUB: PR #386 is the only open PR found. Its title/body describe prerequisite documentation, while its 26-file diff adds public RegisteredUser game signup, auth changes, a games API, Nginx routing, and Compose wiring. The automated review text says it reviewed the dispatch documentation, so it does not establish a review of the full implementation. Python lint and all four accessibility shards fail; Python 3.11/3.12 tests, secret scan, shell lint, and YAML lint pass. Public host forwarding and live multiplayer remain unverified.
- LOCAL MAIN: checkout is at `f2b953d`, equal to `origin/main`, on `codex/owner-job-authentication`; the owner-auth and public-navigation changes remain uncommitted together. Keep those review scopes separate before preparing PRs.
- LOCAL GOVOS V2: `jimlangford-probable-guacamole` is 47 commits behind main with a large uncommitted diff. Its `docs/GOVOS_V2_AUDIT.md` identifies the dispatch log/worker mismatch, missing verified Owner authorization for privileged actions, unconstrained file references, and separate database/dispatch writes. Treat these APIs as queued only until authorization, path policy, durable dispatch, and end-to-end execution are verified.
- RUNTIME: AI Gateway is restarting because `/repo/config/ai_tool_registry.v2.json` is absent or invalid in the container. Neo4j currently publishes ports 7474 and 7687 on all host interfaces; external reachability is unverified and should be reconciled with the local-only architecture. The games service from PR #386 is not running in the inspected local Compose stack.
- NEXT: resolve PR #386 scope and failed CI gates; restore Gateway registry availability; verify the Neo4j host/firewall boundary; keep GovOS v2 in queue-validation status; separate the local navigation and owner-auth changes. No GitHub changes, deployments, service changes, or merge were made during this review.

## Public HTML/navigation verification — 2026-11-24

- Branch: `codex/owner-job-authentication`; verification and source fix only, no commit or deployment.
- FINDING: the isolated Python build succeeded, but the post-build link crawler found `grants.html` and `platform.html` still linked to private `go.html`, which the public owner-ops purge correctly removes.
- CHANGED: both source pages now link to `site/index.html` (normalized to public `index.html` by the builder); `tests/test_public_frontdoor.py` covers the public/private navigation boundary and now verifies the current local-first workflow invokes the full validation build.
- VERIFY: redirected `KA_SITE` build completed 29/29 lanes; Python parsed 658 rendered HTML pages with zero structural or duplicate-ID findings; `tools/link_audit.py` scanned 10,869 links/assets with zero broken internal links and zero broken anchors; five focused tests plus two subtests passed; reviewed private owner pages were absent from public output; `git diff --check` passed.
- PRESERVED / NEXT: generated `site/` was not overwritten, owner-only routes remain private, and no publish occurred. Review and commit this navigation fix separately or with the active owner-authentication patch as appropriate.

## Owner job authentication — 2026-11-24

- Branch: `codex/owner-job-authentication`, based on `main`; no commit or deployment.
- INSPECTED: `AGENTS.md`, `CANON.md`, `README.md`, the owner job dashboard, King Bridge owner job routes, shared `services/authz.py`, existing token usage in King frontend/apps, and public build exclusion test. Source inventory count: 81 HTML/JS files in `king_public_src/`, 9 in `element_lotus_public/`, 17 in `go/`, and 8 in `apps/`. No `dev-internal-token` or `X-Service-Token` literal found in those frontend directories beyond the reviewed owner dashboard before this change.
- FINDING: `GET /api/v2/owner/jobs*` had no authentication. Approval relied on a browser-embedded `dev-internal-token`; the backend required only internal service trust for writes. This makes authenticated Owner identity unavailable for auditing approval actor attribution.
- CHANGED: owner job list/stats/detail/approval routes require shared auth-service introspection and `Owner` role. Approval actor uses the verified subject. Dashboard sends bearer credentials and migrates `king_ownerToken` to the existing `king.ownerToken` key. Added focused regression tests.
- PRESERVED: existing bridge routes, local-first services, public build exclusion for `owner_jobs.html`, and internal service authentication for other bridge mutation/inference endpoints. No publishing, deployment, DNS, or merge.
- VERIFY: `python -m unittest tests.test_king_bridge_owner_auth -v` passed (3 tests); `git diff --check` passed. `python tools/local_validation.py --stage test` ran 548 tests and failed 6 unrelated Windows/environment tests: two scanner setup/exit checks (including missing npm), coverage reporting, Windows newline filename handling, and two `PermissionError` failures in public release pointer tests. The focused auth tests passed in that full run. Live auth-service integration remains unverified.
- NEXT: review this focused diff; then continue the full interface and API-routing inventory. Before production use, confirm King Bridge can reach the configured auth introspection endpoint and align auth-service service credentials in deployment configuration.
## Education and creative connections — 2026-11-24

- Branch: `copilot/enable-registered-users-access-backend`.
- PUBLIC: connect education, games, films, music, and civic source pages with
  descriptive links; regenerate the existing WordPress fragments.
- PRIVATE: align the existing Neo education activities with the current page.
  The loader marks current `USES` edges with a revision; its reader filters by
  revision and falls back to the current static map until the loader runs.
  Older edges remain intact, and other graph readers may still see them.
- VERIFY: isolated public build, built-link checks at root and project mounts,
  12 focused education/graph/bundle tests, Python compilation, and secret scan
  passed. No live graph, public route, publishing, or deployment was exercised.
- NEXT: owner review the links and mapping, reconcile other graph consumers, and
  arrange an owner-machine graph load and verification before claiming live status.

## Registered-user branch merge coordination — 2026-11-24

- Branch: `copilot/enable-registered-users-access-backend`; merge current `main`.
- Scope: retain both handoffs and dispatch entries, plus both game and AI-gateway
  health dependencies and container ports. No deployment or owner-machine action.
- VERIFY: Compose configuration, YAML lint, private-defaults test, and secret scan
  passed. CodeQL found zero Python or JavaScript alerts. Focused auth/game tests
  could not run here because FastAPI is unavailable.
- NEXT: run the auth/game tests with dependencies available; verify the public game
  route before claiming production availability.

## CI YAML lint repair — 2026-11-23

- Branch: `copilot/fix-compose-yaml-lint`, based on `738fe2c`; no deployment.
- INSPECTED: the GitHub job reported only a PRIVATE receipt; reproduction
  showed an indentation warning promoted to failure by strict yamllint.
- Scope: whitespace-only alignment of the `ai-gateway` volume list in
  `docker-compose.v2.yml` to repair the strict YAML lint job. This overlaps
  deployment configuration but does not change mounts or service behavior.
- PRESERVED: existing release ownership, PRIVATE/BRIDGE configuration, and
  creative/output approval gates.
- VERIFY: `python tools/local_validation.py --stage lint-yaml` passed on Python
  3.12 with yamllint 1.38.0; the parsed Compose model is unchanged, and
  `tests.test_private_hosting.ConfigTests.test_private_defaults` passed.
- NEXT: review the change and confirm GitHub lint on the resulting head;
  no post-fix GitHub run is claimed.

## Active implementation — game-player magic links and multiplayer — 2026-11-20

- INSPECTED: PR #380 (auth/Studio release) and PR #385 (local deployment hardening)
  are merged. Work is isolated on `copilot/enable-registered-users-access-backend`.
- CHANGED: public verified-email magic-link onboarding now issues a game-only
  `RegisteredUser` session; a separate Compose-only service serves Konane/Weiqi
  shared circles through the narrow `/games/api/` route. Owner allowlisting and
  private backend routes remain unchanged.
- PRESERVED: no general backend/Tailscale access, direct host publish for the game
  API, production cutover, or owner-machine operation was performed.
- VERIFY: 33 focused auth/game tests and the repository test stage pass. The isolated
  public build, YAML lint, Compose config, targeted Ruff, Python compilation,
  JavaScript syntax, whitespace, explicit-base Python lint, and secret checks pass.
  Final read-only review found no significant remaining issues. Initial CodeQL
  flagged polynomial backtracking in email validation; this was replaced with
  bounded linear validation and covered by a regression test. The post-fix CodeQL
  request timed out, so a clean CodeQL result is not established.
- NEXT: obtain a successful CodeQL verification when available and confirm the static
  host forwards `/games/api/` to the Compose web-server. GitHub Pages static backup
  alone cannot run multiplayer; do not claim production availability until the host
  route and live service are verified.

## Deployment branch merge coordination — 2026-11-20

- Owner requested conflict resolution on `copilot/fix-12sgi-king` (PR #385).
- Merge latest `main`, retaining both the private deployment maintenance notes and
  the newer CI/public-release handoffs. No deployment activation, source rewrites,
  DNS changes, owner-machine operations, or release ownership changes are intended.
- VERIFY: targeted merged-tree checks follow the merge commit; host-only deployment
  verification remains pending as documented below.
- NEXT: review updated PR checks before merge; preserve the newer public-release
  approval/validation requirements independently of private deployment maintenance.

## Held-request triage — 2026-11-20 (repository evidence only)

**Scope / ownership:** Copilot reviewed the six owner-supplied summaries on
`copilot/fix-ci-cd-workflows`. This is not a claim of live workboard ownership:
the owner-machine Claude session must identify the actual jobs and coordinate
with their current lanes. Existing auth/Studio and release ownership below is
preserved. Waiting is safe; do not infer that a stale request is still broken.

**VERIFY:** the cloud checkout was clean before this documentation change.
`.dispatch_log.jsonl` (the default workboard event log) and
`reports/_status/remote_threads.json` are absent here. Complete job descriptions,
IDs (except a historical WordPress reference), lane reports, and current local
runtime evidence are therefore unavailable. No owner-machine service was
probed through cloud localhost. The reported ages, 7904 MiB usage, four rungs,
27 lanes, and 13 threads are owner-provided snapshots, not current measurements.

| Request | Disposition | Observed evidence / next responsible lane |
| --- | --- | --- |
| EI / audit-quad-os Fable v3 | **awaiting decision** | No request-specific ladder or adoption artifact located in this checkout. Owner-machine Claude should ask the EI/audit lane for the four rung definitions, complete 27-lane roster, and per-lane selection evidence; witness the result without changing selections or inventing ladder values. |
| Wā8 ComfyUI restart | **awaiting decision** | `watchers/surface_health.py` explicitly makes ComfyUI/Ollama report-only. No current owner GPU/queue readings are available. `comfyui-quad-os` should confirm current service readiness, VRAM and active Ollama/render jobs against the actual 7800 MiB gate; coordinate any unload/restart and preserve queued work. Do not equate unavailable queue data with an empty queue. |
| Yale-blue guided onboarding tour | **awaiting decision** | The actual `onboarding_tour` target and owning dashboard checkout were not located. `design-system-thread` should identify the source, existing dashboard tokens and current implementation, then coordinate styling and `design:accessibility-review` before publication. Generic recolor history does not verify this tour. |
| ComfyUI-hub render audit | **awaiting decision** | `watchers/comfy_client.py` documents completion as `executing` with `node == None` for the same prompt ID, and outputs from history. This contract is not evidence that the owner's conductor produced a playable `scene_NN.mp4`. Render lane must supply its fix report and the complete untruncated audit checklist; audit lane then verifies prompt identity, actual finished media and playback. |
| Remote-activated thread audit | **awaiting decision** | Requested status JSON is absent. Owner-machine audit lane should locate the actual report, check its timestamp and reconcile every reported entry with its original source, activation and latest outcome. The stated count of 13 is not a forced target. Retain stale/unresolved distinctions and private evidence locally. |
| `wp-go-live` milestone | **awaiting decision** | Historical dispatch references #299 and a bundle ready for WordPress paste; neither proves current milestone identity, READY, or PUBLISHED. WordPress/output lane should retrieve current gates, lane reports and MILESTONE markers, reuse matching evidence, and obtain authenticated delivery plus live-page verification before claiming publication. |

**Next evidence record (PRIVATE, on owner machine):** for each actual job record
its ID, owning lane, source/report timestamp, observed acceptance evidence,
disposition, and next responsible lane. Use **verified complete** only when the
full current checklist is met; **needs action** for a confirmed unmet criterion;
**awaiting decision** for missing evidence or a required coordination decision.
Update the live board only after reconciling its current state; do not create
duplicate jobs or mark existing ones done from these summaries.

**Verified complete (repository subcheck only):**
`python -m unittest tests.test_deploy_elementlotus_wp` passed all **4 tests**
during this triage. This confirms the tested bundle generation/parity behavior,
not the live WordPress configuration, rendered site, or go-live milestone.

**Safe inspection:** read the actual configured workboard event log or use an
explicit read-only board view. `services/v2_workboard.py` defaults to
`selfheal_engineering_jobs()` when invoked without an action: do not run the
bare CLI as an inventory command. `--pending` lists creative/output approvals
only, not all six requests. Do not approve/reject/archive jobs merely to triage.
Keep credentials, job payloads and private evidence out of this public handoff.

**PRESERVED / NEXT:** no model upgrades, GPU operations, restarts, UI changes,
workboard mutations, milestone completion, WordPress publication, DNS changes,
or gate changes were performed. Claude on the owner's machine should reconcile
these six requests against fresh evidence first. READY remains distinct from
PUBLISHED; creative/output approvals and existing privacy boundaries remain.

## Active implementation — local primary and public static backup, 2026-11-19

- Owner requested implementation of the prepared local-first plan. Copilot is
  working on repository-side public release automation on
  `copilot/fix-ci-cd-workflows`; the auth/Studio release ownership below is
  unchanged. Local machine integration requires Claude on that machine.
- CHANGED: `tools/public_release.py` provides full validation before promotion,
  isolated detached worktrees, overlap protection, hash-verified retained
  releases, atomic serving-pointer promotion/rollback, bounded source backup,
  and PRIVATE per-phase status. The source backup requires an explicit reviewed
  clean commit and branch; it never stages arbitrary files or force-pushes.
- PUBLIC packaging: the existing isolated validator removes only explicit
  non-runtime implementation/backup artifacts before accessibility scans the
  output. `tools/public_build_hygiene.py` does not alter source files or the
  private mirror. `tools/fix_link_prefixes.py` makes existing public root-relative
  HTML links mount-independent before validation. Export checks reject private
  paths/content and emit a minimal public commit marker without private logs.
- GITHUB: `.github/workflows/public-static-backup.yml` is disabled unless owner
  approval variables match the release. Read-only Pages checks require the
  explicit default github.io backup URL and no custom domain; the workflow
  must not replace a primary/custom-domain Pages deployment. Protected
  environments and actual Pages settings still require owner verification.
- Boundaries: no private Docker/server changes, DNS changes, WordPress posts,
  traffic failover, creative/output auto-approval, or accessibility allowances.
  Only isolated, validated PUBLIC output may become a hosting artifact.
- ACTIVATION / NEXT (Claude): follow the exact CLI, state-path, rollback,
  scheduler, source credential-manager, Pages environment/approval-variable,
  and serving-root instructions in `README.md`. Locate and inspect the real
  checkout first. Approve explicit prior-base and release SHAs rather than
  blindly accepting changing HEAD. Do not start the old private deployment
  servers or serve the release-state parent. Keep Windows state ACLs private.
- VERIFY (implementation agent): `python tools/local_ci.py` passed **511 tests**.
  Ruff, yamllint, compilation, and whitespace checks passed. An actual isolated
  build produced **29 lanes / 499 pages**; structural/privacy export checks
  accepted **722 public files** after the explicit artifact cleanup. Export
  checks alone are not a successful full release gate or WCAG conformance.
  Read-only review found no remaining significant issues; changed-file secret
  scanning passed.
- SECURITY / source: implementation commit `2be4abca`; post-commit CodeQL
  analyzed Python and Actions with **zero alerts**. This is repository evidence,
  not a deployed commit or verification of owner-machine/backup freshness.
- VERIFY (limits): this checkout still lacks Gitleaks/browser prerequisites for
  the complete release gate. The previously recorded accessibility divergence
  remains unresolved; no allowances were regenerated. A meaningful local base
  and complete history must be provisioned where missing. No full-gate success
  or current full-site browser result is claimed.
- Status: **Approved for repository review and owner-machine preparation**;
  not activated on the owner machine. No local scheduler/server was configured,
  source backup invoked, Pages deployment triggered, DNS changed, or WordPress
  post created here. Live URLs and owner-machine synchronization remain
  unverified. A source push is not proof of a healthy served release.

## Claude restart priority — owner direction, 2026-11-19 UTC

**Owner request:** "I want 12sgi to work locally with GitHub backup".
This section is the restart entry point; historical release ownership below
is preserved, not superseded by permission to merge or deploy.

### Confirmed follow-up — automatic updates and public backup hosting

The owner subsequently requested automatic local-site publishing and GitHub
updates, then confirmed **public backup hosting too**. This expands the requested
implementation beyond source backup; the older no-deployment instructions below
describe the initial inventory, not a rejection of this new requirement.

- LOCAL PRIMARY: automate updates to the existing local educational site using
  reviewed public inputs and the existing validators. This is not permission
  to auto-approve creative/output work, publish private content, or bypass a
  failed check.
- GITHUB SOURCE BACKUP: automate backup of reviewed source changes only. Use
  explicit file scope, secret scanning, and conflict-safe synchronization;
  never blanket-add local files, overwrite owner edits, or force-push.
- PUBLIC BACKUP HOSTING: implement a separately reachable GitHub-hosted static
  backup of validated PUBLIC educational pages and assets. Reuse an existing
  Pages path if appropriate after checking repository settings and ownership.
  Do not upload the checkout, private receipts, databases, models, credentials,
  owner pages, or Tailscale services.
- SAFETY: publish only a successfully validated release; retain the last known
  good version on failure. Record source commit, validation evidence, deployment
  URL, and backup freshness. A successful source push alone is not hosting
  success, and a static backup does not provide private backend functionality.
- SEPARATE DECISIONS: automatic DNS/traffic failover and the relationship between
  12sgi.com and ElementLOTUS.com remain unconfirmed. This confirmation does not
  authorize WordPress posts or changes to its existing approval policy.
- STATUS: **Approved for implementation scope: local automatic updates and public
  static backup hosting, owner direction.** Operational readiness remains pending
  verification. This handoff update configures no scheduler, backup host, DNS,
  or deployment; Claude must inspect the real local environment and existing
  publishing paths before implementing and verifying them.

### Operating intent and scope

- PRIVATE: the owner's machine remains the primary runtime, educational-data
  host, local AI/Neo4j environment, and validation authority.
- BRIDGE: GitHub holds reviewed source, history, and coordination backups. It
  is not required for local runtime operation. A source push does not back up
  ignored databases, private content, model files, credentials, or running state.
  Inventory existing private backup mechanisms before proposing any changes;
  never upload those assets to this public repository.
- PUBLIC: the owner identified ElementLOTUS.com as the WordPress site.
  The relationship between that site, 12sgi.com, and locally hosted educational
  pages still needs confirmation. Local operation does not require public DNS.
  Leave DNS, Cloudflare/Tailscale bridges, and WordPress publishing unchanged.
- Scope labels should say "Approved for" a specific use, with the approver,
  commit, evidence, and limitations. The request names personal use but does not
  define all other categories or grant deployment approval. Record unverified
  scopes as "pending verification"; do not relabel failed checks as passing.

### First actions for Claude Code on the owner's machine

1. Read `CANON.md`, this file, `docs/CI_OWNER_ACTIONS.md`, and the newest
   `DISPATCH_LOG.md` entries. Locate the real local checkout(s); do not assume
   this cloud path is the owner's filesystem location.
2. Before changing anything, record each relevant checkout's branch, commit,
   dirty status, configured upstream, and any already-recorded running service
   or build version. Inspect only; do not dump environment variables,
   authenticated remote URLs, credentials, or private content into shared logs.
   Cloud head at preparation: `8f623eec`, branch
   `copilot/fix-ci-cd-workflows`; the handoff commit will be newer. This is not
   evidence that the owner's checkout, main, or running system matches it.
3. Preserve uncommitted edits and other agents' release ownership. Compare local
   refs first; any needed fetch is an explicit network operation. Do not reset,
   force-pull, merge, or overwrite the owner's work automatically. Review this
   branch's changes before bringing them into the owner-approved local branch.
4. Reuse the isolated environment and existing dependencies. Run the existing
   `tools/local_validation.py` from the identified checkout, using an available
   reviewed comparison base when required. It isolates public builds and home/
   profile paths and saves PRIVATE receipts outside the checkout. Do not run
   `build_site.py` directly in the owner's normal private environment.
5. Establish local readiness with the actual validator results and read-only
   checks of the already-running local site's educational links and assets.
   Verify the existing approved serving root and loopback/private binding;
   never serve the whole repository or a private directory as a public root.
   Do not start deployment/recovery servers, restart Docker, expose Tailscale,
   or publish a test WordPress post as part of this inventory.
6. Report `INSPECTED`, `CHANGED`, `PRESERVED`, `VERIFY`, and `NEXT`, plus
   "Approved for" scopes only where supported by explicit approval and evidence.
   Keep local validation, GitHub source backup/check status, local runtime
   status, public domain routing, and WordPress delivery as separate results.
   Update this handoff and the dispatch log before passing work to another agent.

### Evidence carried forward — not a new local-machine verification

The prior cloud working-tree run passed 440 tests, the isolated 499-page build,
and 21 browser self-tests. Its overall result remained FAIL: 35 new/changed
accessibility findings and 40 resolved baseline entries on
`prosecutor_public_feed.html`, missing default lint comparison refs, missing
Gitleaks, and shallow history. Preserve those results and the unchanged baseline
until properly investigated. This preparation runs no validators or services
on the owner's machine and establishes no new approval for runtime or publishing.

---

Updated: 2026-07-18 HST
Owner: Codex
Status: public-ready

## Current Release Work

- Public branch: `agent/complete-studio-auth-release`
- Public PR: `#380 Complete Studio auth and release integration`
- Public scope: Google owner auth, magic email, Studio asset readiness, shared Neo4j projections,
  authenticated project mutations, local GPU routing, and multi-gate workboard approvals.
- Private Studio main: `0f5d526 integrate Studio SAGE civic and shared-agent release work`
- Private continuity: `AGENTS.md`, `config/ai_shared_work_state.json`, system awareness, and local-AI
  request context now make the active owner request mandatory reading for Claude, Codex, and local AI.

## Validation So Far

- Private Studio: 62 tests pass; changed Python compiles; changed JSON parses.
- Public focused release suite: 182 tests plus 5 subtests pass after integration with `main`.
- Public full suite: 256 tests plus 13 subtests pass.
- Docker Compose plans validate for govOS v2 and the standalone Studio asset service.
- The current Element Lotus WordPress bundle is regenerated and parity-checked against the public shell.
- All eight GitHub checks pass on the reviewed release head: V2 and Studio tests, Python/YAML/shell
  lint, accessibility, secret scan, and path labeling.

## Coordination Rule

Codex owns this integration until this file says `Status: shipped` or records a blocker. Other agents
may inspect and report findings, but should not rewrite the listed release surfaces or push this branch
without first recording a coordinated handoff.

## Next

Merge PR #380, record its merge commit in the shared private Studio state and dispatch log, then run
the environment-gated paired-aspect episode canary before declaring the complete Studio beta shipped.

## Parallel Deployment Maintenance — 2026-11-17

- Agent: Copilot; branch: `copilot/fix-12sgi-king`.
- Scope: PRIVATE/BRIDGE Tailscale deployment configuration, host cleanup, local CI,
  recovery, health verification, and focused regression tests. No auth, Studio application,
  creative/output approval, public publishing, or Neo4j data changes.
- Coordination: existing release ownership above remains intact; deployment configuration
  overlaps are recorded in `DISPATCH_LOG.md` for owner review before merge.
- Changed: loopback publishing; host nginx routes (including Studio project/media APIs and
  private native owner routes); signed CI with local mode; safe stale-artifact/PID cleanup;
  bounded recovery; Studio readiness; read-only host preflight/verification and runbook.
- VERIFY: 61 focused/existing tests pass, including live nginx and static-path isolation tests.
  Python compilation, v2/standalone-Neo4j Compose models, nginx configuration, and PowerShell
  parsing pass. Secret scan clean; initial CodeQL Python analysis found no alerts.
- Limits: broader tests require FastAPI and generated site artifacts absent here. No host
  cleanup, DNS/TLS/ACL change, RAM observation, or live graph count was performed.
- Next: owner/release agent reviews overlap before merge; follow `COMPLETE_INDEPENDENCE.md`
  on king-server, verify native owner routes and separate Studio startup, and export
  `DEPLOYMENT_HOSTNAME=12sgi.com` only when intentionally verifying custom-domain cutover.

## Local-first Validation Follow-up — Copilot, 2026-11-18

- Branch: `copilot/fix-ci-cd-workflows` (continuation of PR #387).
  Scope coordinated in `DISPATCH_LOG.md`; Codex's release ownership above
  remains unchanged.
- CHANGED: distinctly named `tools/local_validation.py` combines
  existing validators with isolated builds and private receipts;
  `tools/ci_checks.py` shares lint/secret policy with validation workflows.
  Validation-only callers and local operating instructions use the new entry point.
- PRESERVED: no baseline regeneration, source HTML changes, private deployment
  changes, Docker/Tailscale exposure, runtime integration, automatic installs,
  or automatic history fetching.
- VERIFY: shared-gate implementation agent reports 30 regression tests passing,
  pinned yamllint 1.38.0, maintained ShellCheck 0.9.0, and compilation passing.
  YAML validation included the manual validation-build caller. Missing tools
  fail by name. Read-only review found and resolved timeout-descendant cleanup
  and committed-file local lint gaps; follow-up found no significant issues.
- VERIFY (combined, Python 3.12 working tree): 440 tests passed, 45.73% service
  coverage; all 29 public build lanes and 499 pages passed isolation checks.
  Twenty-one real browser self-tests passed. Final focused runner/test-gate
  tests: 27 passed. Focused Ruff E/W/F/I passed all five changed Python files.
  One-time provisioning used existing pinned dependencies; the runner itself
  never installs. Provisioning caches were removed from the checkout.
- SECURITY REVIEW: changed-file secret scanning found no secrets before commit.
  Post-commit CodeQL Actions/Python analysis reported zero alerts. These checks
  do not replace the blocked full-history Gitleaks gate.
- LOCAL RESULT: **failed, not approved for deployment**. The full 499-page
  browser scan completed with zero scan errors but found 35 new/changed
  findings and 40 resolved baseline entries, all on `prosecutor_public_feed.html`.
  This is separate from the unchanged 14,694-finding reviewed baseline.
  No baseline entries, exceptions, or HTML sources were changed to hide it.
  A passing 136-page shard does not override this full-site failure.
- PRIVATE evidence: the full working-tree receipt is in the external run
  `run-173bf754c22641a2a547e5213241b424`, under the sibling
  `.12sgi-local-validation-check` output directory. Reports, coverage, logs,
  and isolated HTML remain outside source control and are not uploaded.
- LOCAL LIMITATIONS: this checkout is shallow and has no default remote-branch
  comparison ref. The local gates must fail rather than fetch or silently
  ignore committed changes. Provision full history and an available reviewed
  lint base manually; use `--base`/`--head` for explicit offline comparisons.
  The default Python lint stage failed on missing comparison refs; the secret
  stage failed on missing Gitleaks. A changed-file secret check passed, but that
  is not a full-history scan.
- NEXT: inspect the public-feed renderer (`watchers/prosecutor_public_feed.py`)
  and the full report to establish the cause of the baseline divergence before
  any coordinated source fix or manually reviewed baseline pruning. Do not
  regenerate allowances. Provision Gitleaks and complete local refs/history,
  rerun the full gate, then obtain separate GitHub approval/status evidence.
  Historical GitHub green results below do not certify the new head; local
  validation, GitHub approval, and deployment authorization remain distinct.

## Separate Phase 1 CI Work — Copilot, 2026-11-17

- Branch: `copilot/fix-ci-cd-workflows`. Scope coordinated in `DISPATCH_LOG.md`;
  the Codex release ownership and next action above are unchanged.
- INSPECTED: four `ci-*.yml` workflows, existing V2/Studio tests, and GitHub runs.
  Main checks were green with suppressed failures; the initial PR runs reported
  `action_required` without jobs or logs. Do not equate that state with code failure.
- CHANGED: strict Python 3.11/3.12 test matrix, CI-only pinned dependencies,
  pytest configuration, non-vacuous contract assertions, and cleanup on failed
  integration startup. The owner's follow-up local-workflow request is handled
  by `python tools/local_ci.py`, also called by GitHub; setup is in `README.md`.
  This runner never installs packages or deploys. Lint, accessibility, secret scan,
  and Dependabot repairs are part of this separate CI branch, not the Studio release.
- PRESERVED: auth/Studio service implementation, local Neo4j/Ollama,
  Tailscale/Cloudflare paths, creative/output gates, and all deployment workflows.
  These checks do not change private deployment ordering or automatically
  promote artifacts.
- VERIFY: all 73 focused tests passed on Python 3.11 and 3.12 without Docker or
  external services; dependency checks passed. Negative contract mutations and
  a simulated failed integration startup were rejected/cleaned up as expected.
  The final shared local runner passed all 387 V2/Studio/runner tests on both
  Python versions (46% service coverage, reported without a fabricated threshold).
  Changed-file Ruff/import sorting, the explicit full-tree correctness baseline,
  workflow/Compose YAML, and maintained-automation ShellCheck gates passed.
  Five real-scanner regression tests passed; the tracked tree and reachable
  history were clean after exact documented false-positive exceptions.
  CodeQL Actions/Python analysis reported zero alerts.
- COMPLETED — Claude's full-site migration supersedes the earlier eight-page
  pilot blocker. Copilot reviewed the implementation and queried GitHub on
  2026-11-17 after 23:07 UTC: all five validation workflows passed on `5bca6d9`.
  Accessibility run `44192297689` passed all four shards and `a11y-complete`;
  every shard finished in under three minutes. The reviewed baseline contains
  all 499 pages and 14,694 existing node findings, with no excluded pages.
  New findings, missing/fixed baseline entries, scan errors, and removed pages
  fail the gate. Seventeen scanner tests cover browser checks and gate behavior.
  Only `target-size` message pixel measurements are normalized for runner font
  variation; other messages, including contrast ratios, remain exact.
- VERIFY (GitHub evidence): test run `44192297725` passed both Python versions;
  the Python 3.12 log records 387 passed and 46% service coverage. Lint run
  `44192298058`, secret scan `44192297700`, and labeling `44192298442` passed.
  This completion review did not rerun Claude's completed tests/builds.
- REVIEW FIX: replaced broad missing-stylesheet substring exceptions with 11
  exact normalized paths. A new missing file in the same directory now fails,
  and every individually resolved exception must be pruned. The implementation
  agent verified 21 scanner tests, a sanitized 499-page/29-lane build, and the
  actual Sage page (11 expected missing paths, five unchanged baseline findings).
  No source HTML or accessibility baseline was changed. Follow-up review found
  no further significant issues. The full-site scan was not repeated locally.
- FINAL-HEAD STATUS: the review push `3318cb3` triggered GitHub approval-required
  runs (for example accessibility `44196827567`); owner approval of the latest
  PR checks is still required. Prior green evidence above is for `5bca6d9`,
  not an assertion that the later review commits have executed in GitHub.
- KNOWN DEBT: this is a desktop static accessibility regression gate, not WCAG
  conformance. Existing findings, incomplete checks needing human review, and
  the explicitly reported Sage Realm missing stylesheets remain documented in
  `docs/CI_OWNER_ACTIONS.md` and the scanner baseline/scope. Fix shared templates
  in separately coordinated work; never refresh the baseline merely to hide
  regressions. Production deployment and post-merge `main` results are not
  established by a passing PR.
- NEXT (owner): review PR #387 for readiness and merge authorization; configure
  branch protection to require the resulting check names. Enable GitHub secret
  scanning/push protection and any custom patterns in repository settings.
  History scanning cannot prove that inaccessible/deleted remote refs are clean;
  rotate/revoke any exposed credential before considering history remediation.
  Never rewrite shared history or redeploy private services as part of this CI PR.

## Backend HTML navigation — 2026-11-25

- Branch: `codex/simplify-backend-html-navigation`, based on `main` at `84ef6ef`.
- Scope: PRIVATE `/king/go.html` launcher and `/king/go/` owner routes.
- CHANGED: add concise section navigation; point owner-tool cards at their working `.html` routes; return owner pages and the `/king/go/` index to `/king/go.html`.
- PRESERVED: public WordPress, civic routes, Tailscale boundaries, and deployment configuration.
- VERIFY: live route inventory returned HTTP 200 for all eight `.html` pages; old extensionless owner links returned 404. Source diff passes `git diff --check`. Live post-deploy verification is pending.
- NEXT: merge the reviewed change to `main`; the existing path-filtered private deployment workflow should deploy it. Confirm launcher navigation and owner-page back links on `king.tail760750.ts.net`.
## Local AI guarded self-heal teaching — 2026-11-25

- Codex updated `tools/teach_local_ai.py` so every generated persona inherits a
  self-heal covenant: continuous diagnosis and bounded safe actions, with
  ownership, active-job, approval, and post-repair verification checks.
- Removed the old blanket permission for free engineering self-heal, Docker
  restart/prune, service restarts, and package installs. ComfyUI remains solely
  owned by `app/server/studio_supervisor.py`; cleanup, installs, restarts,
  deployments, publishing, credential changes, and destructive edits require
  the documented owner gate.
- Ollama `0.40.18` accepted updates for `king-jrcsl`, `king-civic`,
  `king-workboard`, and `king-server`. `/api/show` confirmed the covenant and
  ComfyUI ownership instruction in all four active model templates.
- The teaching script's four inference checks timed out. Prompt installation is
  confirmed; responsive inference is not. Do not report end-to-end self-heal or
  service recovery as runtime-proven until a model response and approved repair
  path are verified. No service was restarted and no jobs were interrupted.
- Shared AI change feed entry added for Local AI, Claude Code, Codex, and GitHub
  Copilot. It is shared-file visibility, not a direct external chat notification.

## Work Board owner dashboard — 2026-12-02

- Branch: `codex/king-live-workboard-dashboard`, based on current `main` at `d3647fd8`.
- Scope: private King `/king/go.html`, `/king/go/local-ai.html`, and `/king/ops_board.html` source/build output. Civic routes and public WordPress remain unchanged.
- CHANGED: make `/board/` the single Live Work front door; show Running now, Needs you, and Recent receipts with title, handler, last change, and evidence links. Queue freshness is asserted only after `/board/api/items` returns `queue_status.ok=true`; failures show last known data or “Can’t reach King.”
- VERIFY: `python -m unittest tests.test_local_ai_dashboard -v` passed 11 tests; `git diff --check` passed; `python build_site.py` generated `king/ops_board.html` with live queue validation; live private Work Board API answered HTTP 200. Production remains paused.
- LIMIT: physical iPhone Safari and this branch’s deployed dashboard routes are not yet verified.
- NEXT: push the branch, open a PR, merge through repository policy, then confirm the private deployment workflow and check all three live routes on King.

### Deployment evidence — 2026-12-02

- PR #459 merged as `7907b6b5`; all PR CI, lint, secret-scan, and accessibility checks passed.
- GitHub reports `deploy-v2-king-server.yml` is `disabled_manually`, so workflow dispatch was unavailable. Applied the workflow's exact three-file HTML copy to the configured `king-local` directory with rollback backups at `C:\Users\12sgi\AppData\Local\king-extract\deploy\king-local\rollback-20261202-...`.
- Live verification: `/king/go.html`, `/king/go/local-ai.html`, and `/king/board.html` returned HTTP 200 and contain the expected summary/navigation scripts. `/board/api/items` returned HTTP 200, `queue_status.ok=true`, and 91 items. `/board/api/render-live` returned HTTP 200 with `render_paused=true`, `production_paused=true`, and `stuck=0`.
- Physical iPhone Safari interaction remains unverified. GitHub's private deploy workflow remains disabled; do not claim it ran.

## Local AI Gateway execution visibility — 2026-12-03

- CODE: PR #462 merged to `main` as `904803bd`. The authenticated tool catalog reports each tool's Gateway built-in/trusted-executor/no-route binding, whether required Gateway configuration exists, and whether Owner approval is required. Its summary explicitly says configuration status does not prove target health or authorize a call.
- LIVE: the `ai-gateway` container was rebuilt from clean `main` and is healthy. `/api/v2/ready` reports `ready`, commit `904803bd`, and ready auth/GPU Router dependencies. The unauthenticated catalog returns 401.
- COVERAGE: the running image has 123 registered tools; four have Gateway built-in paths and 119 fail closed because no trusted executor is configured. No Owner credential was used to query the protected catalog.
- VERIFY: 26 focused Gateway execution/policy tests passed; GitHub CI, lint, secret scan, and all accessibility shards passed. The fix was recorded with `one_system.py fixed` and shared to local models. Owner production pause remains active; ComfyUI is idle-down because render queues are empty.
- COLLABORATION: a read-only Claude review is queued in the `audit-quad-os` inbox; the authenticated result is still pending. A shared AI change-feed notice is prepared for Local AI, Claude Code, Codex, and Copilot.
- NEXT: review the current Claude findings and design allowlisted per-domain executor coverage. Keep invocation fail-closed and production paused; never add a generic unauthenticated proxy.

## Local AI Gateway document read — 2026-12-03

- CODE: PR #464 merged to `main` as `cebafb85`. `documents.get` is a narrow Gateway built-in. It forwards the authenticated caller token to the Documents service, which independently enforces `documents:read` and tenant access; all other document tools still fail closed without a trusted executor.
- LIVE: only `ai-gateway` was rebuilt from clean `main`; readiness reports `cebafb85`. Unauthenticated tool catalog access returns 401. All ten monitored backend services report HTTP 200. Owner production pause remains active.
- VERIFY: 27 focused Gateway policy/execution tests passed locally; both Python CI suites, lint, secret scan, and all four accessibility shards passed. No Owner credential was used, so authenticated live document retrieval has not been exercised.
- LEARNING: `one_system.py fixed` recorded this change in Studio and reported 45 local models rebuilt.
- COLLABORATION: a BRIDGE entry for Local AI, Claude Code, Codex, and Copilot is appended to `docs/AI_CHANGE_FEED.jsonl`. The feed is shared repository context only; it does not notify active external AI sessions directly.
- NEXT: retain fail-closed behavior for the remaining registry tools. Design each adapter against its live service contract, identity and tenant policy, and receipt behavior before enabling it. Do not unpause production.

## Local AI Gateway asset reads and branch recovery — 2026-12-03

- CODE: PR #466 merged to `main` as `00980e0f`. `assets.list` and `assets.get` route through Studio Assets only for the authenticated Owner role. List pages are capped at 100 and host/container paths are removed from returned metadata. The protected catalog reports the Owner role requirement. The service itself remains loopback-only.
- LIVE: rebuilt only `ai-gateway` from clean `main`; `/api/v2/ready` reports `00980e0f`, unauthenticated `/api/v2/tools` returns 401, all ten monitored services return HTTP 200, and the production pause flag remains active. No Owner credential was used, so live authenticated invocation is unverified.
- VERIFY: 28 focused Gateway tests passed; Python CI on 3.11 and 3.12, lint, secret scan, and all accessibility shards passed.
- RECOVERY: local bare mirrors now contain the committed revisions of the active King branch, Studio branch, and Local AI coordination branch. Uncommitted working changes remain untouched. The local independence gate passes with 98 percent, 41 passes, 2 warnings, and zero failures; warnings are the large uncommitted King batch and absent WordPress app password.
- COLLABORATION: two BRIDGE notices were added to the shared change feed for Local AI, Claude Code, Codex, and Copilot. The feed does not notify active external sessions. Claude's separate read-only review request for PR #462 remains pending in `audit-quad-os`.
- NEXT: retain fail-closed behavior for every other tool until it has a matching live service contract and verified identity/tenant policy. Keep production paused. Do not claim authenticated Owner tool execution until it has been tested with an authorized session.

## Local AI Gateway Civic case read — 2026-12-03

- CODE: PR #468 merged to `main` as `e1ac9e8b`. `civic.get_case` forwards the caller's Authorization header to the Tenant service, which checks `tenant:read` and resource tenant ownership. `civic.list_cases` remains fail-closed because the existing API returns an unpaginated all-tenant list.
- LIVE: only `ai-gateway` was rebuilt from clean `main`; readiness reports `e1ac9e8b`, unauthenticated tool catalog access returns 401, all ten monitored backend services return HTTP 200, and production remains paused.
- VERIFY: 29 focused Gateway tests passed; both Python CI versions, lint, secret scan, and all accessibility shards passed. Authenticated case retrieval has not been live-tested because no Owner credential was used.
- RECOVERY: the active website branch's latest committed sync revision is backed up in the local bare mirror. Its working tree still has 386 uncommitted entries and is one commit behind `main`; it remains excluded from deployment. The clean `main` worktree is the deploy source.
- COLLABORATION: Civic and branch-state BRIDGE notices are appended to the feed for Local AI, Claude Code, Codex, and Copilot. This is repository context, not a direct message. Claude's PR #462 review remains pending in `audit-quad-os`.
- NEXT: map the remaining tools one service at a time; preserve tenant identity and Owner approvals, and do not enable generic proxy execution or unpaginated global reads. Do not unpause production.

## Local AI Gateway Studio project read — 2026-12-03

- CODE: PR #470 merged to `main` as `7860aebf`. `studio.get_project` returns an allowlisted project summary through the loopback Studio Assets API and is restricted to the authenticated Owner. `studio.list_projects` remains fail-closed because its current service route is global and unpaginated.
- LIVE: rebuilt only `ai-gateway` from clean `main`; readiness reports `7860aebf`, unauthenticated tool catalog access returns 401, and all ten monitored backend services return HTTP 200. The production pause flag is present and still holds render, job, assembly, prompt, scheduling, and publishing lanes.
- VERIFY: 30 focused Gateway tests passed; both Python CI suites, lint, secret scan, and all accessibility shards passed. Authenticated live invocation was not tested without an Owner session.
- LEARNING: `one_system.py fixed` recorded this change in Studio and reported 45 local models rebuilt.
- COLLABORATION: a BRIDGE notice was appended for Local AI, Claude Code, Codex, and Copilot. It is shared repository context, not a direct message to active external sessions.
- NEXT: retain fail-closed behavior for other tools until each has a live service contract, identity policy, and receipt path. Keep production paused.

## Local recovery self-settlement gate — 2026-12-03

- CODE: The private Studio jobrunner ordering assertion now follows the current owner work order: civic, games, film, then music. Production queues were not run.
- VERIFY: The no-render jobrunner honesty script passed; the bounded rebuild and recovery suite passed 41 tests; a fresh Local AI master-plan run marks E03 done. The plan still has other open engineering items, including broken owner-page links and unsaved cross-system changes.
- LEARNING: `one_system.py fixed` recorded the result in Studio and rebuilt 45 local models.
- COLLABORATION: This BRIDGE notice shares the recovery result with Local AI, Claude Code, Codex, and Copilot. The feed is repository context, not a direct notification to an active external session.
- NEXT: Continue from the remaining engineering items in the Local AI plan. Preserve the production pause and concurrent dirty work.

## Owner-link verification and recovery gates — 2026-12-03

- CODE: Studio's local pointer audit now rechecks a reported loopback link finding. A live 200/204 clears a transient timeout; a confirmed HTTP error remains broken; a timeout that cannot be confirmed is marked not checked.
- VERIFY: Pointer audit reports zero broken and no unchecked links. Local link health checked 157 links with zero broken. The owner-link crawl's timed-out game route returned HTTP 200 on three consecutive checks with the same owner headers. Fresh Local AI master plan marks E03 (41 recovery tests) and E04b (clock and owner-page links) done.
- STATE: ComfyUI remains down by design while on-demand and the production pause is active. No render or publishing job was started.
- LEARNING: `one_system.py fixed` recorded this change in Studio and rebuilt 45 local models.
- COLLABORATION: A BRIDGE notice is included for Local AI, Claude Code, Codex, and Copilot. It is shared repository context, not a live chat notification.
- NEXT: Continue the remaining Local AI engineering items. Keep the production pause in force and preserve concurrent dirty worktrees.

## Past-dated civic Work Board closeout — 2026-12-03

- STATE: The Local AI Work Board archived the owner's canceled 2026-11-20 civic explainer card through the owner action, with an append-only audit reason. Its source and evidence records remain intact; no matching queue or running job existed.
- VERIFY: The Local AI proof backlog fell from seven cards to six. Other blocked cards remain visible and unchanged. Production pause is still active.
- LEARNING: `one_system.py fixed` recorded the cancellation in Studio and rebuilt 45 local models.
- COLLABORATION: A BRIDGE notice shares the sanitized result with Local AI, Claude Code, Codex, and Copilot. It is repository context, not live chat delivery.

## Local deployment helper pause guard — 2026-12-03

- CODE: PR #477 merged to `main` as `690bf29d`. The legacy local deployment helper now checks the authoritative Studio production-pause flag before pull, preflight, image build, or Compose work and fails closed if the flag source is unavailable. Its startup text no longer claims that GitHub can reach the loopback webhook or that push deploy is configured.
- VERIFY: clean worktree tests passed (28 passed, 1 skipped because nginx is unavailable, 15 subtests); Ruff, local Python lint, compile, and diff checks passed. All pre-merge GitHub checks passed. Post-merge test, lint, and secret-scan checks passed; the accessibility workflow was still running at this update.
- STATE: the Studio production pause remains active. No production deploy or publish was run. The deploy-helper guard is merged but is not yet installed in the running checkout; do not mark it runtime-complete or record it with `one_system.py fixed` yet.
- COORDINATION: the canonical King checkout already has matching unsaved edits in these same three files. Preserve them and reconcile against `main`; do not overwrite or reset the shared checkout. Its larger unsaved batch remains intact.
- NEXT: verify the post-merge accessibility workflow, reconcile the overlapping checkout only after its unsaved batch is reviewed, then validate the running deploy helper behind the active pause. Keep production paused.

## Kandinsky-only production resumed — 2026-12-03

- CODE: Studio commit a1c3dc4 disables alternate video generator entry points and hosted video fallbacks; Kandinsky5 remains the only scheduled video engine. The owner has lifted the production pause.
- VERIFY: Four focused Kandinsky policy tests and Python compilation passed; model capability lint passed. Live Studio reports an active Kandinsky render in ComfyUI, with no scheduled jobs waiting. The Studio queue endpoint and ComfyUI are reachable.
- TRUST: No Muse model/provider route was identified in the scanned Studio configuration, tools, or docs. Keep it outside production until its exact identity and behavior are established.
- LEARNING: Studio recorded the fix with one_system.py and rebuilt 45 local models.
- COLLABORATION: A BRIDGE notice was appended for Local AI, Claude Code, Codex, and Copilot. It is repository context, not a direct provider message.
- NEXT: Monitor the active Kandinsky job and continue remaining local/live recovery gates. Preserve concurrent dirty worktrees.

## Thermal hold stopped a Kandinsky episode — 2026-12-03

- CODE: Studio commits 1344ee3, b356993, and 6c4f69e stop active/pending ComfyUI work at the thermal limit and make storyboard batches recheck pause flags between render phases.
- VERIFY: Six focused tests and Python compilation passed; the new tests pass Ruff. Existing thermal-guard lint debt remains outside this change. A live render reached 86C; the guard stopped the ComfyUI queue, and the batch wrote a failure receipt. At 58C the guard lifted its own pause; ComfyUI is idle with no pending prompts.
- STATE: The 12 Stones episode is not complete and no render is active. Its schedule is failed after the thermal interruption; resume only through the Kandinsky schedule after resource checks.
- TRUST: No Muse route is identified; keep Muse out of production pending identity and verification.
- NEXT: Continue thermal/recovery engineering and preserve concurrent dirty worktrees.

## Thermal guard cadence tightened — 2026-12-03

- CODE: Studio commit 4f57350 changes the in-loop GPU thermal check from every 180 seconds to every 60 seconds. The live supervisor reloads this schedule without a restart.
- VERIFY: Seven focused tests and Python compilation passed. The live schedule reports every 60s; supervisor logs confirm reload and a guard tick. GPU was 54C, ComfyUI was idle, and the thermal pause was clear.
- STATE: No production render is active. The last 12 Stones attempt failed at the thermal gate; do not mark the episode complete.
- NEXT: Continue remaining system recovery gates and preserve concurrent dirty worktrees.

## Studio game API owner boundary and shared database location — 2026-12-14

- SOURCE: Reconciled the unique two-file change from local King checkout commit `7139d898`; it had not reached GitHub main. It now lives on `fix/studio-game-owner-auth` as commit `5d9a9b53`, with regression coverage.
- CODE: The game API uses a sibling `game.db` beside `STUDIO_ASSETS_DB_PATH` unless an explicit `STUDIO_GAME_DB_PATH` is configured. The mounted game router uses the shared Studio owner dependency, consistent with the other owner-only Studio APIs.
- VERIFY: 107 tests passed across the new boundary tests, `tests/test_studio_assets_crosswalk.py`, and `tests/v2/test_media_phase22_studio.py`.
- STATE: Hosted CI and live service verification are pending. No deployment or database migration ran.
- NEXT: Run hosted CI, reconcile any findings, then make the reviewed engineering fix part of main and verify the running Studio Assets service.
