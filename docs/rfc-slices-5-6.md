# Chessir Technical RFC — Slices 5 & 6: Full-Game Agent Surface, Bundle Slimming & Public Discovery Funnel

- **Date:** `2026-12-04`
- **Target Repo:** `shaanchanchani/chessir` (building cleanly atop `feat/agent-surface` Slices 1–4)
- **Companion Public Plugin Repo:** `chessir-plugin`
- **Status:** `Ready for Implementation Post-Slice-4 Merge`

---

## 0. Current Baseline & Pre-Flight Constraints (Observed on `feat/agent-surface`)

Slices 1–4 establish Chessir's closed-loop agent foundation:
- **7 model-facing MCP tools** in `server/mcp-server.mjs`:
  - `inspect_student` (`chessir:read`)
  - `query_opening_truth` (`chessir:read`)
  - `upsert_study` (`chessir:study:write`)
  - `queue_drills` (`chessir:study:write`)
  - `present_drill` (`chessir:drill:run`, `ui://chessir/drill.html`)
  - `run_chessir_program` (`chessir:read`, or `chessir:study:write` when `commit: true`)
  - `stage_live_board` (`chessir:coach`, routing to `ChessirCoachAgent` DO)
- **2 app-only MCP tools** (`_meta.ui.visibility: ['app']`): `grade_drill_move`, `save_drill_to_fsrs`.
- **OAuth 2.1 Scopes (`server/mcp-oauth.mjs`):** `chessir:read`, `chessir:study:write`, `chessir:drill:run`, `chessir:coach`.
- **Coach DO & WebMCP:** `/api/v1/coach/*` (`ws`, `pair`, `pair/redeem`, `state`, `scan`, `event`, `set-profile`) in `server/app-handler.mjs` + `server/coach-agent-do.mjs` (`ChessirCoachAgent`) + `public/app/webmcp.mjs`.

### Pre-Flight Issue #1 — Domain Fix (`chessir.app`)
- **Observed:** `docs/mcp-plugin-example/README.md` and `docs/mcp-plugin-example/mcp_config.json` must point to **`https://chessir.app/mcp`** (matching `chessir-plugin`), and `server/mcp-oauth.mjs` metadata (`resource`, `issuer`, `authorization_endpoint`, `token_endpoint`, `registration_endpoint`) must derive strictly from `new URL(request.url).origin`.

### Pre-Flight Issue #2 — Worker Bundle Ceiling (`497,071 / 524,288` Bytes Used)
Measured exact byte sizes in `dist/cloudflare/` against `MAX_WORKER_BUNDLE_BYTES = 524,288` (`512 * 1024`) enforced by `scripts/check-factory.mjs`:

| Module | Exact Bytes | Slimming Action |
|---|---:|---|
| `training-api.mjs` | `85,300` | Split non-hot export/admin helpers or strip comments |
| `feedback-api.mjs` | `42,927` | Move inline `/admin/feedback` HTML+JS UI to `public/admin/feedback.html` via `env.ASSETS` (`requireAdmin` stays in Worker) |
| `mcp-server.mjs` | `42,913` | Keep core router + extract new Slice 5 handlers to `mcp-games.mjs` after freeing space |
| `auth.mjs` | `38,920` | Keep Sign-In gate compact; strip comments at build time |
| `mcp-codemode.mjs` | `35,998` | Serve `chessir://sdk/types.d.ts` from `env.ASSETS` (`/sdk/types.d.ts`) instead of inline string (~`3 KB` saved) |
| `opening-stats.mjs` | `33,898` | Strip comments/whitespace in `dist/cloudflare/` |
| `mcp-oauth.mjs` | `29,568` | Strip comments/whitespace in `dist/cloudflare/` |
| `admin-metrics.mjs` | `29,398` | Move `/admin` dashboard HTML+CSS+JS out of Worker into `public/admin/index.html` served via `env.ASSETS` after `requireAdmin` |
| `chess-rules.mjs` | `23,126` | Already shared |
| Remaining 14 modules | `135,023` | `opening-stats-packed`, `app-handler`, `coach-agent-do`, `chess-verifier`, `product-telemetry`, `lichess`, `opening-packed-codec`, `native-recheck`, `legal-pages`, `chess-com`, `evals`, `cache`, `index`, `release-meta` |
| **Total** | **`497,071`** | **Only `27,217` bytes (`26.6 KiB`) headroom remaining** |

**Concrete Slimming Plan (Target: recover `150–220 KiB` before adding Slice 5):**
1. **Offload Admin & Feedback HTML/JS to `env.ASSETS` (`~40–55 KiB` saved):**
   - Extract the inline HTML/CSS/JS document templates inside `server/admin-metrics.mjs` (`GET /admin`) and `server/feedback-api.mjs` (`GET /admin/feedback`) into `public/admin/index.html` + `public/admin/feedback.html` (and `.mjs`).
   - Worker handlers still execute `requireAdmin(request, env)` first (`401`/`403` fail-closed), then return `env.ASSETS.fetch(...)` with `Cache-Control: private, no-store` and `SAFETY_HEADERS`.
2. **Offload Static Docs & SDK Types (`~15–20 KiB` saved + `0` Worker bytes for Slice 6):**
   - Serve `chessir://sdk/types.d.ts` via `env.ASSETS` fallback (`public/sdk/types.d.ts`) in `mcp-server.mjs`.
   - Serve all Slice 6 static/SEO content (`/llms.txt`, `/setup.md`, `/use-cases`, `/use-cases/*`, `/skills`, `/plugin/chessir.zip`, `/openings/*`, `/sitemap.xml`, `/robots.txt`) directly through `env.ASSETS` (`0` Worker bytes added).
3. **Build-Time Worker Minification in `scripts/build.mjs` (`~110–145 KiB` saved):**
   - Run `esbuild` minify (`minifyWhitespace: true, minifyIdentifiers: false, minifySyntax: true`, preserving stack readability) or a deterministic comment/whitespace stripper on `dist/cloudflare/*.mjs` during `pnpm build` (verified via `node --check` + Miniflare integration tests).
   - Keep `MAX_WORKER_BUNDLE_BYTES` at `512 KiB` (or document safe bump only after confirming compressed Worker size stays `< 3 MiB` against Cloudflare Workers Paid `10 MiB` limit).

---

## 1. Slice 5 — Complete `/mcp` Surface & 3-Tier Whole-Game Engine

**Goal:** Enable any chat client (Claude.ai, ChatGPT, Claude Code, Codex, Cursor, Antigravity) to handle all 16 user jobs from a single username, PGN, or game URL—with zero local Python required—while maintaining near-`$0` COGS.

### New Module: `server/mcp-games.mjs` (registered in `server/mcp-server.mjs`)

Reuses existing hardened fetchers (`server/chess-com.mjs`, `server/lichess.mjs`), opening verifier (`server/chess-verifier.mjs`), and D1 `opening_evals` / `opening_stats_packed`.

#### Tool Inventory (6 New Model-Facing Tools)

| Tool | Scope | Primary Inputs | Key `structuredContent` Output |
|---|---|---|---|
| `fetch_games` | `chessir:read` | `source` (`chesscom`\|`lichess`\|`url`\|`lichess_study`), `username?`, `url?`, `studyId?`, `perf?`, `max?` (`1..200`, default `20`) | `{ ok, source, count, games: [{ id, url, date, speed, white, black, result, eco, pgn, moves[] }] }` |
| `scout_opponent` | `chessir:read` | `source` (`chesscom`\|`lichess`\|`pgn`), `username?`, `pgn?`, `maxGames?` (`1..200`, default `100`), `speed?`, `ratingMin?`, `ratingMax?` | `{ ok, opponent, gamesAnalyzed, avgBookPly, whiteSummary, blackSummary, trapLeaks[], suggestedStudy }` |
| `analyze_game` | `chessir:read` | `pgn?` \| `url?` \| (`source` + `username` for latest), `playerSide?` (`white`\|`black`\|`auto`), `ratingBand?`, `includeBestLines?` | `{ ok, gameMeta, evalCoverage, bookDeparturePly, phaseSummary, turningPoints[], drillCandidates[] }` |
| `analyze_player_patterns` | `chessir:read` | `profileId?`, `source?` (`chesscom`\|`lichess`\|`pgn`), `username?`, `pgn?`, `maxGames?` (`10..100`, default `50`) | `{ ok, player, d1FsrsSummary, totals, groups[], shortLosses[], clockCollapses[], repairDrills[] }` |
| `build_creator_brief` | `chessir:read` | `pgn?` \| `url?` \| `moves?`, `fen?`, `creatorRef?`, `ratingBrackets?` (default `[[1000,1200],[1400,1600],[1800,2000]]`) | `{ ok, annotatedPgn, talkingPoints[], peerStatsByBracket[], castUrl, tryDrillPayload, tryUrl? }` |
| `create_homework_pack` | `chessir:study:write` | `profileId?`, `title`, `studentName?`, `items: [{ title, fen, color, targetMoves[], prompt?, note? }]` (`1..12`) | `{ ok, packId, verifiedCount, rejected[], homeworkUrl, items: [{ title, tryUrl, solutionSan }] }` |

#### Exact Input/Output & Validation Contracts

1. **`fetch_games`**
   - **SSRF / Host Allowlist:** Strictly reject arbitrary URLs. Only accept `https://lichess.org/...` (8/12-char game ID or 8-char study ID) and `https://www.chess.com/game/(live|daily)/<digits>` (requiring `username` for Chess.com archive lookup, matching `server/chess-com.mjs`).
   - **Bounds:** `max` clamped `1..200`; total returned payload trimmed to `< 128 KiB` (strip comments/clocks when `max > 25` unless `includeClocks: true`).
   - **Errors:** `invalid_input` (`-32602`), `upstream_rate_limited`, `upstream_not_found`, `upstream_unavailable`.

2. **`scout_opponent`**
   - Ports `buildScoutReport()` + `detectScoutTrapLeaks()` (`public/lib/opponent-scout.mjs`) into pure server-side execution over `server/chess-rules.mjs` + `lookupOpeningEvalsBatch(statsDb, candidateFen4s)`.
   - Also attaches `suggestedStudy` (pre-shaped for `upsert_study` with `replyMode: "cohort"` targeting the opponent's lowest-scoring lines and D1 trap leaks) so the agent can inspect and persist in 1–2 calls.

3. **`analyze_game` & the 3-Tier Whole-Game Engine Cascade**
   - **Budget & Wall-Time Guard:** Target `< 4,000ms` total Worker execution; hard `6,000ms` timeout per call so MCP HTTP requests never hit Worker timeouts.
   - **Tier 1 (`0ms`, `$0` — D1 Opening Corpus):**
     - Walk `moves[]` from `START_FEN` via `server/chess-rules.mjs`.
     - Batch-query `lookupOpeningEvalsBatch` + `activePackedMoves` for plies `0..24`.
     - Computes exact `bookDeparturePly`, empirical peer move percentages at the player's bracket, and opening `lossCp` for every move still in D1.
   - **Tier 2 (`~100–400ms`, `$0` — Edge-Cached Lichess Cloud Eval):**
     - For critical post-opening / inflection positions (up to 16 candidate plies selected deterministically around material changes, checks, captures, or queen/king moves) not in Tier 1, query `https://lichess.org/api/cloud-eval?fen=...&multiPv=3` in bounded concurrency (`max 4` in flight, `1,200ms` timeout per batch), cached at Cloudflare Edge (`caches.default`) by `canonicalFen4` (`Cache-Control: public, max-age=86400`).
     - In MCP App flows (`ui://chessir/drill.html` or `chessir.app` web tab), client-side **Stockfish 19 Lite WASM** remains free (`$0`) for unlimited interactive depth.
   - **Tier 3 (Optional Service Binding `env.ENGINE_SERVICE`, `~$5/mo` micro-VM/Container):**
     - Only invoked if `env.ENGINE_SERVICE` is configured AND uncached middlegame/endgame plies remain AND `mode === "full"`.
     - Internal contract: `POST https://engine.internal/v1/eval-game` with HMAC/shared-secret header, `depth: 14`, `multiPv: 2`, max `90` positions/request, `4,500ms` timeout, per-account rate limit (`15 games/hour`).
     - **Honest Degradation Rule:** If `env.ENGINE_SERVICE` is unset, `analyze_game` returns `evalCoverage: "opening_and_cloud"` (reporting exact `evaluatedPlies / totalPlies`) and deterministic tactical flags (hanging pieces, checks, material swings) without ever fabricating middlegame centipawns.

4. **`analyze_player_patterns`**
   - Fetches recent `move_graded` events from `TELEMETRY_DB` (`training_events` joined with `training_sessions`) + up to `100` recent games from `fetch_games` (or supplied `pgn`).
   - Aggregates deterministic pattern buckets:
     - Recurring early opening losses (`<= 12` plies, `>= 2` games, `score <= 45%`)
     - Short tactical collapses (`<= 20` full moves)
     - Clock-trouble collapses (when `[%clk]` tags show `< 20s` remaining)
     - Repeated D1 `move_graded` mistakes (`occurrences >= 2`)
   - Returns verified `repairDrills[]` (passing `verifyDrillAndClaims`) ready for `queue_drills`.

5. **`build_creator_brief`**
   - Cross-references key positions across up to 3 rating brackets (`1000–1200`, `1400–1600`, `1800–2000` Blitz/Rapid) using `queryOpeningTruth`.
   - Builds Lichess-compatible PGN comments + `[%cal ...]` / `[%csl ...]` arrows, `3–5` numeric peer-stat talking points, `castUrl` (`https://chessir.app/cast?fen=...`), and a verified `tryDrillPayload` (and `tryUrl` via `encodePlayableDrillToken` including `&ref=<creatorRef>`).

6. **`create_homework_pack`**
   - Validates `1..12` items through `verifyDrillAndClaims` (`maxSelfLossCp <= 50`).
   - Adds D1 migration `drizzle/telemetry/0008_homework_packs.sql`:
     ```sql
     CREATE TABLE IF NOT EXISTS agent_homework_packs (
       pack_id TEXT PRIMARY KEY,
       account_id TEXT NOT NULL,
       profile_id TEXT NOT NULL,
       title TEXT NOT NULL,
       student_name TEXT,
       items_json TEXT NOT NULL,
       created_at_ms INTEGER NOT NULL,
       expires_at_ms INTEGER
     ) STRICT;
     CREATE INDEX IF NOT EXISTS idx_homework_account ON agent_homework_packs(account_id, created_at_ms DESC);
     ```
   - Returns `/homework/<packId>` (printable HTML worksheet with SVG diagrams + Answer Key) and individual `/try?drill=...` links.

---

## 2. Slice 6 — Public Funnel, Agent Discovery & Programmatic SEO (`chessir.app`)

**Goal:** Turn `chessir.app` from a hard auth-walled app into a zero-friction public acquisition funnel while keeping all user data, archives, AI transcription, coach DO, and admin routes strictly fail-closed.

### Route Access Matrix (`server/app-handler.mjs`)

| Route Pattern | Auth Policy (Target Slice 6) | Caching / Rate Limit | Notes |
|---|---|---|---|
| `/`, `/index.html`, `/opening-stats`, `/cast` | Keep existing `isSignInRequired(env)` gate (or guest demo policy) | `private, no-cache` | Unchanged unless explicitly opened |
| `/try`, `/try/` | **Public (No Login Gate)** | `public, max-age=300` | Playable drill viewer works immediately; Save-to-FSRS triggers Google Sign-In |
| `/llms.txt`, `/setup.md` | **Public (No Login Gate)** | `public, max-age=3600` (`text/markdown` / `text/plain`) | Served via `env.ASSETS` (`0` Worker bytes) |
| `/use-cases`, `/use-cases/:slug`, `/skills` | **Public (No Login Gate)** | `public, max-age=3600` | Persona × goal filter UI + 1-click prompt copy + Connect MCP CTA |
| `/plugin/chessir.zip` | **Public (No Login Gate)** | `public, max-age=3600` (`application/zip`) | Copied from `chessir-plugin/dist/chessir.zip` into `public/plugin/` at build |
| `/openings`, `/openings/:slug` | **Public (No Login Gate)** | `public, max-age=86400` | Pre-rendered static HTML pages in `dist/client/openings/` |
| `/homework/:packId` | **Public Read-Only Token (`packId` >= 128-bit random ID)** | `private, no-store`, `X-Robots-Tag: noindex` | Renders printable worksheet + Answer Key (`0` PII beyond creator-supplied title) |
| `/sitemap.xml`, `/robots.txt` | **Public (No Login Gate)** | `public, max-age=86400` | Includes `/`, `/use-cases`, `/skills`, `/openings/*`, `/privacy`, `/terms` |
| `/api/opening-stats/coverage`, `/moves`, `/eval`, `/evals` | **Public Read-Only** (`GET`/`POST` lookup only; `/import` stays secret-key gated) | Edge Cache API + Cloudflare WAF rate limit (`100 req / 10s`) | Powers `/try` and `/openings/:slug` without login |
| `/api/v1/training/*`, `/api/v1/coach/*`, `/api/chess/*`, `/api/lichess/*`, `/api/v1/feedback/*`, `/mcp`, `/admin*` | **Strictly Fail-Closed** (`401`/`403` + OAuth / Admin checks) | `private, no-store` | Zero relaxation of auth, origin, or rate-limit protections |

### Programmatic `/openings` & `/openings/:slug` SEO Pipeline

1. **Build Script:** `scripts/build-opening-pages.mjs`:
   - Reads `OPENING_LINES` (`public/lib/opening-theory.mjs`, ~`2,038` CC0 openings) + snapshot summary JSON (`releases/openings-seo-snapshot.json` exported once from D1 stats + `opening_evals`, covering top `250` highest-volume openings first, expandable to `2,038`).
   - Generates clean static HTML pages under `dist/client/openings/<slug>/index.html` (`0` Worker bundle bytes, served by `env.ASSETS`!).
   - Each page includes:
     - Opening name, ECO/moves, static SVG starting diagram (`Cburnett` pieces), and `1` primary CTA: **"Drill this opening in Chessir"** (`/try?drill=<encoded>`).
     - Rating-band breakdown table (`1000–1200`, `1400–1600`, `1800–2000` Blitz/Rapid): top human replies, win/draw/loss scores, and `>= 100 cp` trap blunder rate.
     - JSON-LD metadata, canonical URL (`https://chessir.app/openings/<slug>`), and OpenGraph tags.
   - Generates `dist/client/sitemap.xml` automatically from the emitted slugs.

2. **Public `/use-cases` & `/skills` Static Pages:**
   - Consumes `docs/use-cases.json` (16 jobs across `Player`, `Coach`, `Parent`, `Creator` × `Understand`, `Get better`, `Prepare`, `Teach`, `Create`).
   - Vanilla ESM filter bar (zero framework deps), 1-click **"Copy prompt"** + **"Add to Claude / ChatGPT"** modal linking straight to `/setup.md` and `https://chessir.app/mcp`.

---

## 3. Acceptance Gates & Verification Plan

### Slice 5 Verification
1. **Bundle Check:** `pnpm build && pnpm check` passes with `dist/cloudflare` comfortably under `524,288` B (target `< 400 KiB`) and `0` factory violations.
2. **Unit & Contract Tests (`server/mcp-games.test.mjs`, `test/agent-slice5.test.mjs`):**
   - `fetch_games` rejects non-Chess.com/Lichess SSRF URLs and bounds `max <= 200`.
   - `scout_opponent` aggregates fixture archives + detects seeded D1 trap leaks matching `public/lib/opponent-scout.mjs`.
   - `analyze_game` resolves Tier-1 D1 opening plies, caches Tier-2 Lichess cloud evals, degrades honestly (`evalCoverage: "opening_and_cloud"`) when `ENGINE_SERVICE` is absent, and never fabricates middlegame centipawns.
   - `build_creator_brief` & `create_homework_pack` pass `verifyDrillAndClaims` and produce valid `/try` + `/homework/:packId` URLs.
3. **OAuth Scope Isolation:** Token with `chessir:read` succeeds on `fetch_games`, `scout_opponent`, `analyze_game`, `analyze_player_patterns`, `build_creator_brief`, and returns `403 insufficient_scope` on `create_homework_pack`.

### Slice 6 Verification
1. **Public Funnel Smoke (`scripts/smoke-prod.mjs`):**
   - Unauthenticated `GET` returns `200` on `/llms.txt`, `/setup.md`, `/use-cases`, `/skills`, `/openings`, `/openings/scandinavian-defense` (sample slug), `/try`, `/plugin/chessir.zip`, `/sitemap.xml`, and `GET /api/opening-stats/coverage`.
   - Unauthenticated requests still fail closed (`401`/`403`) on `/api/v1/training/me`, `/api/v1/coach/state`, `/api/chess/player/hikaru`, `/api/lichess/user/thibault`, `/api/v1/feedback/notes`, `/admin`, and `/mcp`.
2. **Playwright WebKit QA (`390×844` & `1280×800`):**
   - Guest opens `/try?drill=...` → plays drill move, receives grading via public `/api/opening-stats/eval`, sees `Save to FSRS (Sign in)` CTA, `0px` horizontal overflow, `0` console/page errors.
   - `/use-cases` persona/goal filters toggle smoothly with `0` layout shift.
