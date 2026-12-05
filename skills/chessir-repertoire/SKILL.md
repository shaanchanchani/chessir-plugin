---
name: chessir-repertoire
description: Compile a verified, rating-calibrated White or Black opening trap and soundness repertoire in one turn using Chessir Code Mode (run_chessir_program). Use when a player wants an opening repertoire built around what opponents at their exact Elo and speed actually play and blunder into, synced directly to Chessir cloud studies and FSRS drills.
---

# Compile a Rating-Calibrated Opening Repertoire

Build a verified multi-chapter opening study and FSRS drill queue tailored to the student's exact rating band and time control using Chessir's 407,680-position Lichess corpus and Stockfish verifier.

## Inputs to Confirm

Ask only for missing details (keep defaults smart if omitted):
- **Color:** `white` or `black`
- **Cohort:** speed (`bullet` | `blitz` | `rapid`, default `blitz`) and rating range (`ratingMin`–`ratingMax`, default `1400`–`1600`)
- **Starting line or opening focus:** e.g., `1. e4`, `Jobava London`, `Caro-Kann`, or `"surprise me with practical traps"`

## Workflow

1. **Inspect current profile first:**
   - Call `inspect_student` to get `activeProfileId`, existing studies, and current FSRS backlog.
2. **Read Code Mode SDK types:**
   - Read MCP resource `chessir://sdk/types.d.ts` before writing any `run_chessir_program` payload.
3. **Run a 1-turn Code Mode compilation (`run_chessir_program`):**
   - Prefer declarative `{ plan: { steps } }` (`walk` -> `rank_candidates` -> `build_chapter` -> `compile_study` -> `queue_top_drills`) or a short isolate program within budgets (`steps <= 64`, `nodesVisited <= 250`, `depth <= 12`, `chapters <= 12`).
   - Enforce soundness: set `maxSelfLossCp: 40` (never persist lines above `50 cp` loss) and rank candidate lines by opponent `>= 100 cp` blunder share (`minOppShare: 0.03`).
   - Set `replyMode: "cohort"` so Chessir trains the user against what players in their bracket actually play rather than only master mainlines.
4. **Verify and launch practice:**
   - Pass `commit: true` (or call `upsert_study` + `queue_drills` if previewing first) to persist into the student's cloud profile.
   - Call `present_drill` to launch the interactive `ui://chessir/drill.html` board immediately, or `stage_live_board` if the student has a live `chessir.app` tab connected.

## Strict Verification Rules

- **Never invent moves, evals, or percentages.** Every move, `selfLossCp`, and opponent blunder share must come from `run_chessir_program` or `query_opening_truth`.
- **Honor competitive alternatives:** If `acceptableMoves` includes multiple moves within `<= 40 cp`, mention them so the student knows which replies are equally sound.
- **Keep output concise:** Present a clean chapter summary table (Chapter, Trigger Line, Soundness `cp`, Top Cohort Trap + `%` miss rate, `/try` link), then open the first drill.
