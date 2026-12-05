---
name: chessir-patterns
description: Find the recurring mistakes a player keeps making across 30-200 recent games and their Chessir FSRS telemetry. Groups repeated opening leaks, fast losses, and clock collapses into plain-language categories and queues a targeted FSRS repair pack.
---

# Find the Mistakes You Keep Making

Combine Chessir's synced FSRS mistake history with a batch scan of recent Chess.com/Lichess games or local PGNs to pinpoint recurring leaks and build a targeted drill plan.

## Workflow

1. **Pull synced Chessir history first:**
   - Call `inspect_student` (`recentLimit: 50`) to retrieve `fsrsSummary`, `recentMistakes` (`move_graded` events), and existing drills.
2. **Scan recent games:**
   - If Slice 5 `analyze_player_patterns` / `fetch_games` MCP tools are available, call `analyze_player_patterns`.
   - Otherwise, in a coding agent with Python `3.9+`:
     ```bash
     python3 <this-skill>/../chessir-opponent-prep/scripts/fetch_games.py --source <chesscom|lichess> --user <username> --max 80 --out /tmp/player_games.pgn
     python3 <this-skill>/scripts/pgn_patterns.py --pgn /tmp/player_games.pgn --player <username> --json
     ```
     Or pass `--pgn <local_file.pgn>` directly for a local archive.
3. **Verify recurring problem positions (`query_opening_truth`):**
   - For the top recurring low-score opening positions and repeated mistake FENs (from `inspect_student` + `pgn_patterns.py`), call `query_opening_truth` to verify the sound fix (`<= 40 cp`) and check how peers handle the position.
4. **Group & enforce pattern honesty:**
   - Report up to **3–4 plain-language recurring leak groups** (e.g., *"Dropping early score in Sicilian c3 lines"*, *"Quick <20-move tactical collapses as Black"*, *"Clock-trouble blunders under 30s"*), backed by exact counts and 2–3 concrete examples per group.
   - Only name a group if most of its cited examples genuinely share that pattern; if fewer than 3 strong groups exist, report fewer honestly.
5. **Queue the repair deck:**
   - Call `queue_drills` for the top 3–5 verified fix positions and start the first rep with `present_drill`.

## Strict Verification Rules

- Never invent game counts, win rates, or clock numbers—report exact counts from `inspect_student` and `pgn_patterns.py`.
- Verify every proposed fix move via `query_opening_truth` / `queue_drills` before presenting it.
