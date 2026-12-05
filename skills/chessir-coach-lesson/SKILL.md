---
name: chessir-coach-lesson
description: Prepare a chess coach's next lesson from a student's recent games and Chessir FSRS state. Summarizes how non-wins were decided, surfaces the top 3 teaching moments verified with D1 ground truth, saves a lesson study, stages the opening board live, and links homework.
---

# Prepare Your Next Coaching Lesson

Turn a student's recent play and Chessir FSRS telemetry into a structured 45–60 minute lesson plan in under two minutes.

## Workflow

1. **Gather student data:**
   - Call `inspect_student` (`recentLimit: 50`) to inspect FSRS due/mastered counts and recent `move_graded` mistakes.
   - Pull the student's recent online games via Slice 5 `fetch_games` / `analyze_player_patterns`—or in a coding agent run `fetch_games.py` + `pgn_patterns.py` (`--pgn <file> --player <student> --json`).
2. **Summarize how non-wins were decided:**
   - Report exact counts: wins/draws/losses, losses under 20 moves, opening-phase leaks, and clock-trouble games (if `[%clk]` is present).
3. **Select & verify 3 lesson moments (`query_opening_truth`):**
   - Pick 3 high-leverage teaching moments (1 opening decision / trap, 1 recurring structural or tactical leak, 1 strong positive habit or conversion moment).
   - Verify lines and `<= 40 cp` alternatives via `query_opening_truth`.
4. **Save study, stage board & set homework:**
   - Call `upsert_study` to save the 3-chapter lesson plan to the student's Chessir profile.
   - Optionally call `stage_live_board` to load Chapter 1 onto the live `chessir.app` board with arrows and a starter coaching note.
   - Hand off to `chessir-homework` (or call `queue_drills`) for 3–4 between-lesson homework positions.

## Strict Verification Rules

- Only cite counts, scores, and moves directly observed in tool or script output.
- Verify every recommended move against `query_opening_truth` / `upsert_study` before putting it in the lesson plan.
