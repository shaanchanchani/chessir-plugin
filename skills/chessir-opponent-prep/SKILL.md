---
name: chessir-opponent-prep
description: Prepare for an upcoming opponent from their Chess.com or Lichess username or PGN archive. Fetches their recent games, aggregates White/Black opening tendencies and scores, cross-references D1 cached traps to expose recurring leaks, and builds a Spar vs. Opponent study and FSRS drills.
---

# Prepare for Tomorrow's Opponent

Turn an opponent's recent games into a verified gameplan, target trap leaks, and a playable `"Spar vs. <opponent>"` study in Chessir.

## Workflow

1. **Fetch & aggregate opponent games:**
   - If Slice 5 `scout_opponent` / `fetch_games` MCP tools are available, call `scout_opponent` directly.
   - Otherwise, in a coding agent with Python `3.9+` (zero external dependencies):
     ```bash
     python3 <this-skill>/scripts/fetch_games.py --source <chesscom|lichess> --user <opponent> --max 100 --out /tmp/opp_games.pgn
     python3 <this-skill>/scripts/pgn_scout.py --pgn /tmp/opp_games.pgn --player <opponent> --json
     ```
     If the user attached a local PGN file, run `pgn_scout.py` directly on it. (In a chat-only app without `scout_opponent` or code execution, ask the user to paste/attach the opponent's PGN.)
2. **Find verified trap leaks & weak lines:**
   - For the opponent's top 3 White and top 3 Black opening positions (and lowest-scoring lines from `pgn_scout.py`), call `query_opening_truth` (or `run_chessir_program` with `rank_candidates`) using the opponent's rating band and speed.
   - Identify:
     - Their **most predictable line** (high % share) where they score poorly (`<= 45%`).
     - Any **verified trap leak** where they played a `>= 100 cp` mistake or frequently walk into a sound refutation (`<= 50 cp` self-loss for you).
3. **Deliver the prep brief + live sparring deck:**
   - Call `inspect_student` to get `activeProfileId`.
   - Call `upsert_study` (title: `"Prep vs <opponent>"`, `replyMode: "cohort"` or opponent-weighted lines) and `queue_drills` for the top 2–5 prep triggers.
   - Present a crisp brief:
     - **Against your Black / White:** Top 3 openings (`games`, `%` frequency, `score%`).
     - **Where they leak:** Verified mistakes and best practical aim.
     - **Playable drills:** `present_drill` inline + `/try` links.

## Strict Verification Rules

- Only report game counts, W/D/L scores, and lines observed in `pgn_scout.py` / `scout_opponent`.
- Every recommended response or trap punishment must pass `query_opening_truth` / `upsert_study` verification (`lossCp <= 50`).
