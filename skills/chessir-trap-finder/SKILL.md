---
name: chessir-trap-finder
description: Find practical, engine-sound opening traps and high-bleed lines calibrated to a specific Lichess rating band and speed. Use when a player or creator asks for "best traps at 1500", "practical gambits that aren't unsound", "sole killer moves", or wants to check if an opening trap is actually sound.
---

# Find Sound, Rating-Calibrated Opening Traps

Separate genuine practical weapons (`<= 50 cp` self-loss with high opponent blunder mass) from hope-chess gambits and routine auto-recaptures.

## Workflow

1. **Read Code Mode SDK types:**
   - Read `chessir://sdk/types.d.ts` before invoking `run_chessir_program`.
2. **Search candidate traps (`run_chessir_program` or `query_opening_truth`):**
   - Use `rank_candidates` with `maxSelfLossCp: 40` (or `50` ceiling), `minOppLossCp: 100`, `minOppShare: 0.03`, and the target `speed` + `ratingMin`/`ratingMax`.
   - When evaluating a specific user-proposed trap, walk the exact setup moves with `query_opening_truth` to inspect:
     - **Soundness:** Does the trap move itself stay within `<= 50 cp` if the opponent plays the best defense?
     - **Refutation check:** If it is unsound (`> 50 cp` loss), show the exact punishment line.
     - **Multi-good-answer check:** Check `competitiveAlternatives` (`<= 40 cp`) on the defender's side—do not call a move a "only defense" if 2+ moves stay within `40 cp`.
     - **Auto-recapture sanity check:** Never hype an obvious 99% recapture as a "trap"; focus on positions where real players in the target bracket actually misplay at `>= 3%` frequency.
3. **Deliver playable proof:**
   - Optionally call `queue_drills` (with user confirmation or request) so the player can drill the trap trigger and conversion line via `present_drill` and `/try`.

## Strict Verification Rules

- Always report exact cohort parameters (`speed`, `ratingMin`–`ratingMax`), empirical blunder share (`%`), and punishment `lossCp` from tool outputs.
- Clearly distinguish **sound practical traps** (`selfLossCp <= 50`) from **speculative gambits** (`selfLossCp > 50`).
