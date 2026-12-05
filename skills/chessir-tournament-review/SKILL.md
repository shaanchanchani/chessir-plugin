---
name: chessir-tournament-review
description: Review every game a player played in a multi-round tournament PGN at once. Computes round-by-round scores, White vs. Black splits, opening departures verified against Chessir D1 ground truth, top lessons, and saves a multi-chapter cloud study.
---

# Review a Multi-Round Tournament PGN

Analyze an entire tournament PGN file at zero API cost using local Python 3.9+ parsing, verify every round's opening inflection against Chessir D1 truth, and save a unified tournament review study.

## Prerequisites (Coding Agent)

- Python `3.9+` standard library (`python3 --version`, no pip packages required).
- If in a chat-only app without shell access, ask the user for their single most important game and run `chessir-game-review` first.

## Workflow

1. **Parse the tournament PGN locally:**
   ```bash
   python3 <this-skill>/scripts/tournament_summary.py --pgn <tournament.pgn> --player "<Player Name>" --json
   ```
   (If `--player` is omitted, the script lists detected players so you can pick or confirm.)
2. **Verify each round's opening phase (`query_opening_truth`):**
   - For each round's opening sequence (first 16–20 plies returned by `tournament_summary.py`), call `query_opening_truth` at the event's time control (`rapid` / `classical` / `blitz`) and approximate rating band.
   - Pinpoint each round's first deviation, any missed opening opportunity (`>= 100 cp` swing), and recurring opening problems across rounds.
3. **Persist a multi-chapter Tournament Study (`upsert_study`) + FSRS drills (`queue_drills`):**
   - Call `inspect_student` to get `activeProfileId`.
   - Call `upsert_study` creating one chapter per key round (annotated with the exact round number, opponent, result, and turning-point note).
   - Call `queue_drills` for the top 2–4 missed moments across the event.
4. **Deliver the Tournament Report:**
   - **Event Score & Splits:** Total points (`X / N`), W/D/L, White score vs. Black score, average game length.
   - **Round-by-Round Table:** Round, Color, Opponent, Result, Opening/ECO, Key Moment.
   - **Main Lesson & Drills:** Top takeaway + interactive `present_drill` / `/try` links.

## Strict Verification Rules

- Copy exact round numbers, opponent names, results, and move counts from `tournament_summary.py`.
- Verify every recommended improvement move through `query_opening_truth` / `upsert_study`.
