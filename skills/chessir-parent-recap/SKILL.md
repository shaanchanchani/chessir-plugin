---
name: chessir-parent-recap
description: Explain a child's chess game in warm, encouraging, jargon-free English for a parent who may not play chess—highlighting one bright moment, one turning point, one simple habit to practice, and creating a kid-friendly interactive /try puzzle link.
---

# Help Your Child After a Game

Translate a finished chess game into plain, supportive parent-friendly language with zero engine clutter and one fun interactive puzzle to play together.

## Workflow

1. **Fetch & verify the game:**
   - Read the pasted PGN, call Slice 5 `fetch_games` / `analyze_game` if available, or fetch via `fetch_games.py` in a coding agent.
   - Verify the opening phase and key turning-point moves using `query_opening_truth` so every move you mention is 100% legal and accurate.
2. **Write in warm, jargon-free English:**
   - **Never print centipawns (`+1.4`, `-320 cp`), win percentages, or unexplained algebraic notation.** When naming a move, pair it immediately with plain action (e.g., *"moved the knight onto the center on move 6 (6. Nf3)"* or *"forgot the queen was undefended"*).
   - Structure the recap in three short parts:
     1. **How the game went:** A 3-sentence story (opening start, middle battle, finish).
     2. **One moment to celebrate:** A genuinely good move, safe king, or smart trade the child made.
     3. **One moment to learn from + one habit:** The turning point, what the safer move was, and one concrete takeaway (e.g., *"check if your piece has a defender before moving forward"*).
3. **Create a 1-tap puzzle for your child:**
   - Call `queue_drills` for the single clearest positive or corrective moment (`lossCp <= 50` for the target answer).
   - Give the parent the direct `/try` link so the child can play that exact moment on a phone or tablet immediately.

## Strict Verification Rules

- Every move or alternative mentioned must come directly from the game PGN or `query_opening_truth` / `queue_drills`.
- Keep tone encouraging, concrete, and accessible to a non-chess-playing parent.
