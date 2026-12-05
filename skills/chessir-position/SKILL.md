---
name: chessir-position
description: Explain any chess position (FEN or PGN + ply) in plain language with who stands better, pawn structure and plans, verified top lines, competitive alternatives within 40 cp, and real rating-calibrated move frequencies. Use when a user asks "who is better here", "explain this position", "what should I play", or shares a FEN. Use the interactive practice mode when the player asks to be quizzed or coached through a position without spoilers.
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


## Interactive practice

Use this mode when the player asks to work through the position themselves. Answer direct requests for an assessment or best move using the workflow above.

1. Confirm whose turn it is and show the position. Prefer a live board staged without arrows or hints. In text, describe the pieces and relevant squares or include the board when it helps. The player can answer in plain language.
2. Ask the player to identify one threat, choose a candidate move, or predict the opponent’s strongest reply. Ask one question per turn and wait for their answer.
3. Check their move and reasoning against the position. Accept verified competitive alternatives. When they are stuck, point to a piece or tactical relationship and let them try again. Reveal the move and explanation when the player asks, or after a couple of attempts if they want to move on.
4. Check transfer in a different position. Change a defender or pawn structure, or return to an earlier idea later in the session. Mark it as independent practice only after the player applies it correctly without a hint. Offer to queue a review drill if they want spaced practice.

Keep the assessment and answer out of the initial board note, arrows, and public drill links. When engine coverage is missing, assess legality and explain the known tactical facts. A cohort’s favorite move can illustrate what the player is likely to face.

The guided-question approach draws on [Jane Street’s Socratic Tutor](https://github.com/janestreet/agent_skills/blob/master/socratic-tutor/SKILL.md).

## Strict Verification Rules

- Name only legal moves verified by `query_opening_truth` (or engine tools).
- If D1 has no cached eval for a deep middlegame/endgame FEN, state clearly that opening cache coverage ended and offer to open the position on `https://chessir.app` (where local Stockfish 19 WASM runs) or stage it with `stage_live_board`.
