# One shell, one CSS, and education as the spine — 2026-12-03

Status: **owner decisions recorded, nothing shipped.** Evidence was measured on a real `build_site.py` build (512 HTML
pages, 393px phone). The owner lifted the production pause on 2026-12-03 (see `docs/ACTIVE_AGENT_HANDOFF.md`); this document ships nothing and does not authorize deployment or publishing.

## 0. Owner decisions (Jimmy, 2026-12-03) — these replace the earlier open questions

1. **Simplest solution, one CSS.** If that means Night Ocean, then Night Ocean everywhere (civic included).
2. **The bar carries only the ElementLotus mark and a link back to 12sgi.com.** Nothing else.
3. **Education is the main civic surface.** It shows curricula approved by each municipality's department of education.
   The curriculum is created automatically from the civic knowledge. Films and games are aware of that curriculum and
   integrate with it. Music videos are separate and read all of that data after it has been fully processed.
4. **All backend work is finished before any render.** Script, timing, camera work and checks happen first, so the
   prompts are accurate and the render itself takes minutes (sometimes moments).

## 1. Why the old shell had to go (measured)

| Fact | Where |
|---|---|
| 4 header systems: `govos-nav` (JS-injected), `cs-top` (build-time wrap), page-owned headers, game `el-strip` | `govos-shell.js`, `civic_shell.py`, `index.html`, `game_studio/elotus_chrome.css` |
| 500 of 512 pages get the nav from a script after load; JavaScript off or slow = no nav | `ensureNav()` |
| 10 pages stack two navs (`blog.html`: 102px of chrome before content) | built-site scan |
| Menu button 35×29px, no `aria-expanded`, no Escape | `.gn-burger` |
| Tenant switcher adds ~92px of two stacked selects on a phone | `wireTenantSwitcher()` |
| Nav links, 22-entry search index, 5-tenant registry are literals in one 17KB script | `govos-shell.js` |
| `tenant-shell.js` is a second shell with its own registry and a hard-coded `localhost:8109` | `tenant-shell.js` |

Root cause: every surface forked its own header. The fix is not a better nav, it is **less nav**.

## 2. The shell: one file of CSS, one static bar

```
[ ◯ ElementLotus mark ]                                   [ 12sgi.com ]
```

- **One stylesheet, `shell.css`, Night Ocean**: navy gradient, gold hairline, sand text. It is the only shell CSS. The
  `el-strip` styles I already built for the games become this file; the 45 `gn-` rules, the `cs-top` header and the
  `tenant-shell.js` nav parts are deleted, not themed.
- **One static bar**, written into the HTML at build time (about 6 lines of markup). No JavaScript, no menu, no search,
  no tenant switcher, no burger. Nothing to open, so nothing to fail or mis-size: the mark and the link are ≥44px
  tap targets.
- **Where did navigation go?** Into the content. The civic front door is Education (section 3); each page links to what
  it needs in its own body. The old "Across govOS" list, Testify, Request Records and Take part become entry points
  inside Education and on 12sgi.com, not a bar on every page.
- **Tenant context** moves from a global switcher to the page itself (a tenant is part of a curriculum unit's address,
  e.g. `/education/maui/…`), so it is read, not chosen from a control.
- **Page-specific context** (game name, `?match=CODE`, tonight's pō) stays in each page's own content area, below the bar.
- Token names `--mauios-*` and the filename `MauiOS Government OS.html` stay (code, not labels).

Trade-off to accept knowingly: a bar this plain removes the site-wide jump to Testify and Records. That is the point of
the simplification, but it makes Education's landing page and 12sgi.com carry that wayfinding. A build check should fail
any page that has no route to either.

## 3. Education is the civic spine

```
civic knowledge (sourced)  ─►  curriculum compiler  ─►  curriculum units (per municipality, per grade band)
                                                            │
                         ┌──────────────────────────────────┼───────────────────────────┐
                         ▼                                  ▼                           ▼
                      GAMES                              FILMS                    MUSIC VIDEOS
              (aware of the unit,                  (aware of the unit,        (separate lane; reads the
               integrate via an                     storyboard built from      finished curriculum + story
               educator-reviewed                    it; separate film          data, never writes to it)
               node manifest)                       approval manifest)
```

### 3.1 What already exists (use it, don't rebuild)
- `watchers/education_pathways.py` returns a per-grade record (civic tools + activities, a game, a film slot, a publishing
  scope) from `GRADE_BANDS`, `CIVIC_TOOLS`, `USES` in `watchers/education_to_graph.py`. Six bands: k2, g35, g68, g912,
  college, grad. This record **is the seed of a curriculum unit**.
- Honest gaps it already records: film assets `awaiting_approved_asset`, SAGE `simulation_not_evidence`, publishing
  `not_staged`, no invented node assignments (docs/EDUCATION_AI_SYSTEM_REVIEW.md, gates 3 and 4).
- `watchers/explainer_storyboard.py` (beats, narration, env-only visuals, seconds) and
  `services/studio_assets/app/storyboard_api.py` (lock, revisions, provenance) already model a storyboard.

### 3.2 The curriculum compiler (new, CPU-only, no network at run time)
Input: sourced civic knowledge + each municipality's published DOE standards. Output: one unit per
`(municipality, grade band, topic)` with `standards[]`, `civic_sources[]`, `activities[]`, `game_hooks[]`, `film_hooks[]`.
Every unit carries a **status that only moves forward and is never inferred**:

`draft_aligned` (compiled automatically) → `educator_reviewed` → `doe_approved` (requires a link to that DOE's own
adoption record)

The page may say **"approved by <DOE>"** only at the last state. Compiled-and-aligned is labelled "draft, aligned to
<standard>". This keeps the rule the repo already holds: civic data is sourced-only, and public release status is not
curriculum approval. The automation does the writing and alignment; the approval stays a fact about the outside world.

**Check before building:** Hawaiʻi has one statewide DOE, so Maui, Hawaiʻi, Kauaʻi and Honolulu likely map to the same
approver, while New York has its own. The tenant registry should record `doe` per tenant (many-to-one is fine).

### 3.3 How games, films and music videos attach
- **Games** (SAGE, Konane, Weiqi) read a unit and show its hook. Grade-to-node assignments stay in an
  educator-reviewed manifest; until it exists, games show the unit but claim no mapping.
- **Films** read a unit to build their storyboard. A separate film-approval manifest decides which film may appear
  against a grade.
- **Music videos** are a separate lane: a read-only consumer of the processed curriculum and story data. They never write
  back, and they start only after the unit and its source data are final.

## 4. Preflight before render

A render job should only *execute* a finished manifest; every decision is made earlier, on CPU.

| Stage | Done before the GPU is touched |
|---|---|
| Script | narration lines from the unit, voice profile applied, every fact sourced |
| Timing | seconds per beat, total length, beat order locked |
| Camera | shot list per beat, env-only visuals (no likeness) per the civic policy |
| Prompts | built from the locked script/timing/camera, one prompt per shot |
| Checks | sources present, policy checks, prompt length and shape, asset paths exist, storyboard locked |

Only a manifest that passes every check can enter the render queue. A failure stops at preflight (seconds, no GPU cost)
instead of mid-render. Because preflight is CPU-only it never competes with the render lane or ComfyUI for the single
GPU; the render stage still re-checks free VRAM and backs off rather than OOM. "Minutes or moments" is the goal this
design points at; the actual render time depends on the model and the card and should be measured, not promised.

## 5. Migration (each its own reversible PR)

1. **Shell:** add `shell.css` + the static bar; pilot on the games and Education only. Remove the 10 double-nav pages'
   duplicate header as part of the pilot.
2. **Shell, flip:** build stamps the bar everywhere; delete runtime `ensureNav`, the tenant switcher, search, `cs-top`
   header, nav parts of `tenant-shell.js`; one axe-baseline prune. This is the only step that touches every page, and it
   waits for the pause to lift.
3. **Curriculum:** extend `education_pathways` into a unit record with `status`, `standards`, `doe` per tenant; render
   Education from it. No approvals invented; units start `draft_aligned`.
4. **Hooks:** games and films read units (read-only), behind the manifests described above.
5. **Preflight:** a manifest builder + checker in front of the render queue; music videos consume the finished data.

## 6. Preserved / out of scope
Circle API, auth contracts, scoring, pricing/entitlements, the lobby, the `--mauios-*` token names and the
`MauiOS Government OS.html` filename, generated `site/`, GPU co-tenant rules, owner-only surfaces (never published), and
the production pause. No student data, no live Neo4j curriculum writes, no auto-approval of any curriculum.
