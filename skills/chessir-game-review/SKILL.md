---
name: chessir-game-review
description: Review a finished chess game from a PGN, Chess.com/Lichess link, or username—pinpointing the exact first opening deviation against Chessir's 407k corpus, explaining turning points at the player's level, and queuing the worst mistakes into FSRS drills.
---

# Review a Finished Game (Closed-Loop to FSRS)

Walk a completed game from opening departure through its decisive turning points and turn the worst 1–3 mistakes into spaced-repetition drills.

## Workflow

1. **Acquire the game:**
   - If the user pasted a PGN, use it directly.
   - If Slice 5 `fetch_games` / `analyze_game` tools are available on the MCP server, call them with the username or game URL.
   - Otherwise, in a coding agent with Python `3.9+`, run:
     ```bash
     python3 <this-skill>/../chessir-opponent-prep/scripts/fetch_games.py --source <chesscom|lichess> --user <username> --max 5 --out /tmp/chessir_last_games.pgn
     ```
     (or pass `--url <game_url>`). If in a chat-only app without `fetch_games` tool or shell, ask the user to paste the PGN.
2. **Audit the opening phase against D1 ground truth:**
   - Walk the opening moves (up to ply 20–24) with `query_opening_truth` at the player's actual rating band & speed.
   - Identify the **first book/repertoire departure** and whether players at their rating normally find the best move (`cohortGames` / `%` share).
3. **Break down the turning points (level-aware):**
   - Highlight **1–3 moments that decided the game** (plus at least 1 strong move the player found).
   - Explain *why* each mistake lost ground in plain language (hanging piece, king safety, missed fork/pin, premature push) and show the verified improvement—never scolding a 1200 for missing a complex 8-move computer line when a practical `<= 40 cp` move existed.
4. **Close the loop into FSRS:**
   - Call `inspect_student` to get `activeProfileId`.
   - Call `queue_drills` for the 1–3 highest-value verified mistake positions (`maxSelfLossCp <= 50` for the target answer).
   - Call `present_drill` so the user can replay their own mistake immediately, and include the `/try` link.

## Strict Verification Rules

- Every move cited must come directly from the game PGN, `analyze_game`, or `query_opening_truth`.
- Do not fabricate middlegame centipawn numbers if no engine analyzed that position; state opening coverage vs. practical tactical observation honestly.
