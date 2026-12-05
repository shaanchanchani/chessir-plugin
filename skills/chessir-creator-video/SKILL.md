---
name: chessir-creator-video
description: Turn any chess game, PGN, or opening trap into a creator breakdown pack—an annotated Lichess-ready PGN with [%cal]/[%csl] arrows, 3-5 camera talking points anchored in real peer-bracket blunder stats from Chessir's 407k corpus, a /cast studio setup, and a playable /try viewer drill link.
---

# Annotate a Game & Build a Creator Drill Funnel

Equip chess video and stream creators with verified annotations, empirical club-player stats, and an interactive `/try` drill that routes engaged viewers back to their own channel or course.

## Workflow

1. **Gather the game or opening line:**
   - Accept a PGN, Chess.com/Lichess game URL, or opening move sequence + optional `ref=<creator_handle>`.
   - If given a URL and Slice 5 `build_creator_brief` / `fetch_games` is available, call it directly; otherwise use `fetch_games.py --url <url>`.
2. **Pull empirical peer stats (`query_opening_truth` / `run_chessir_program`):**
   - Walk the opening / critical inflection points across relevant rating brackets (e.g., `1200–1400`, `1400–1600`, `1800–2000` Blitz) to pull exact:
     - Human move percentages (`cohortGames / totalGames`)
     - Opponent `>= 100 cp` mistake rates
     - Engine evals and `<= 40 cp` alternatives
3. **Assemble the 4-part Creator Brief:**
   - **A. Annotated PGN (Lichess Study Ready):** Include concise `{ comments }`, NAGs (`!`, `?`, `!?`), and `[%cal ...]` / `[%csl ...]` arrow/highlight tags matching verified moves.
   - **B. 3–5 Camera Talking Points:** Short, punchy beats anchored in real D1 numbers (e.g., *"At 1400–1600 Blitz, 66.5% play 6. O-O here—missing 6. Nb5! which jumps to +4.5"*).
   - **C. Recording Setup (`/cast`):** Direct link to `https://chessir.app/cast` (16:9 or 9:16 frameless HUD with `E` eval bar and `F` flip hotkeys).
   - **D. Playable Viewer Drill (`/try`):** Call `queue_drills` (with `ref` / creator note) to generate a real verified `/try?drill=...` link (adding `&ref=<creator>` if requested) so viewers can play the exact trap/tactic from the pinned comment or video description.

## Strict Verification Rules

- Every percentage, rating bracket, centipawn swing, and move must come directly from `query_opening_truth`, `run_chessir_program`, or the game PGN.
- Keep creator output strictly focused on chess accuracy, viewer engagement, and verified data.
