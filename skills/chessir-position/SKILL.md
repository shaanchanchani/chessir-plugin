---
name: chessir-position
description: Explain any chess position (FEN or PGN + ply) in plain language with who stands better, pawn structure and plans, verified top lines, <=40 cp competitive alternatives, and real rating-calibrated move frequencies. Use when a user asks "who is better here", "explain this position", "what should I play", or shares a FEN.
---

# Understand Any Chess Position

Give a clear, grounded, rating-aware explanation of any position and let the player test moves interactively.

## Workflow

1. **Query empirical & engine truth:**
   - Call `query_opening_truth` with `fen` (or `moves` from start) and the user's `speed` + `ratingMin`/`ratingMax` (default `blitz` `1400–1600`).
   - If Slice 5 `analyze_game` / deep engine fallback is available and the position is out of D1 opening coverage, use it for deeper middlegame/endgame evaluation. Never invent centipawns if no eval was returned.
2. **Explain in plain chess prose:**
   - **Assessment:** Who stands better (translate eval honestly into words; mention numbers only if helpful).
   - **Plans for both sides:** Key pawn breaks, piece targets, king safety, and structural imbalances grounded in the verified `topMoves` continuations.
   - **Competitive alternatives (`<= 40 cp`):** List all sound choices from `competitiveAlternatives` so the player does not think only one computer move works.
   - **What your rating band actually plays:** Compare top human moves (`cohortGames`, percentages) and highlight any high-frequency blunder (`>= 100 cp` loss).
3. **Offer interactive play-out:**
   - Call `present_drill` (or `stage_live_board` if a live `chessir.app` tab is connected) so the user can try candidate moves on a real board.

## Strict Verification Rules

- Name only legal moves verified by `query_opening_truth` (or engine tools).
- If D1 has no cached eval for a deep middlegame/endgame FEN, state clearly that opening cache coverage ended and offer to open the position on `https://chessir.app` (where local Stockfish 19 WASM runs) or stage it with `stage_live_board`.
