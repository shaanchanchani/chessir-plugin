---
name: chessir-opening-drill
description: Turn a pasted PGN, Lichess study lines, or opening variation into a verified Chessir cloud study and FSRS spaced-repetition drill. Use when someone says "drill this opening", "memorize these lines", "turn this PGN into flashcards", or wants to practice lines with cohort-weighted or strict replies.
---

# Turn Opening Lines into Cloud FSRS Drills

Convert any opening line, variation list, or PGN snippet into a Stockfish-verified Chessir cloud study and spaced-repetition drill queue synced across chat and `https://chessir.app`.

## Workflow

1. **Inspect student context:**
   - Call `inspect_student` to resolve `activeProfileId` and avoid duplicate drills.
2. **Verify every move against D1 ground truth:**
   - Call `query_opening_truth` along the main line and key opponent deviations (using the user's speed and rating band, default `blitz` `1400–1600`).
   - Check `competitiveAlternatives` (`<= 40 cp`). If a user-supplied move loses `> 50 cp` (`upsert_study` / `queue_drills` verifier rejection), surface the verifier message honestly and offer the sound engine alternative.
3. **Persist cloud study & enqueue drills:**
   - Call `upsert_study` with `replyMode: "cohort"` (for practical prep) or `"strict"` (for exact memorization), organizing variations into clean chapters.
   - Call `queue_drills` for the critical decision points so FSRS schedules reviews right before the user forgets them.
4. **Start drilling right away:**
   - Call `present_drill` with the new `drillId` to render the interactive `ui://chessir/drill.html` board directly in chat (zero-latency move grading via `grade_drill_move`).
   - If the student also has `https://chessir.app` open, optionally offer `stage_live_board` to load the study on their main board.
   - Include the playable `/try` links returned by `queue_drills` so they can revisit or share on mobile.

## Strict Verification Rules

- Only report moves, alternatives, and cohort frequencies returned by `query_opening_truth`, `upsert_study`, or `queue_drills`.
- If `upsert_study` rejects a line for unsoundness (`lossCp > 50`), never claim the line was saved; explain the exact refutation returned by the verifier and ask how they want to proceed.
