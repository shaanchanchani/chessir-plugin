---
name: chessir-coach-monitor
description: Run a weekly coaching check across one or more student profiles using Chessir FSRS telemetry, Coach Durable Object leak tracking, and recent Chess.com/Lichess games. Surfaces who played, score trends, recurring leaks, and the best opening position for each next lesson.
---

# Weekly Student Progress & Leak Monitor

Monitor student activity between lessons, verify whether previously flagged leaks returned, and queue or stage the exact starting position for the next session.

## Workflow

1. **Inspect profiles & FSRS progress:**
   - Call `inspect_student` for each student `profileId` (or list all profiles via `inspect_student` with no `profileId`) to check `fsrsSummary` (`dueCount`, `masteredCount`, `totalCards`), `recentMistakes`, `studies`, and pending `drills`.
2. **Check recent games since last check:**
   - Use Slice 5 `fetch_games` / `analyze_player_patterns` if available, or run `fetch_games.py` + `pgn_patterns.py` for each linked Chess.com/Lichess handle.
3. **Verify recurring leaks (`query_opening_truth`):**
   - Check whether any prior `recentMistakes` position reappeared in recent games and confirm the sound `<= 40 cp` antidote.
4. **Produce concise weekly coach digest:**
   - Per student: **Games played & score**, **FSRS status** (`due / total / mastered`), **Leak check** (fixed vs. recurring), and **Lesson Opener** (the single best position to open the next session with).
   - Offer to enqueue missing repair drills (`queue_drills`) or stage the opener (`stage_live_board`).

## Strict Verification Rules

- Distinguish clearly between Chessir FSRS drill data (`inspect_student`) and external game archive stats (`fetch_games` / `pgn_patterns.py`).
- Never fabricate activity or scores when a profile has zero new games.
