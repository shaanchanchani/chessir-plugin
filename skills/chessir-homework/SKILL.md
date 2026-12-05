---
name: chessir-homework
description: Create chess homework packs with both interactive /try mobile drills and a clean, print-ready HTML/PDF worksheet with SVG board diagrams and a separate Answer Key page. Use when a coach or parent says "set homework", "make a worksheet", or "give 4 puzzles to practice".
---

# Set Interactive & Printable Homework

Give students interactive `/try` phone drills AND a print/PDF worksheet with diagrams and a separate answer key page.

## Workflow

1. **Verify every puzzle position & solution:**
   - For each proposed position (`fen`, `color`, `moves`), verify legality and soundness (`<= 50 cp` loss for the winning/target move) via `query_opening_truth` (or `queue_drills` / `verifyDrillAndClaims`).
   - Check `competitiveAlternatives` (`<= 40 cp`) so you either accept multiple equal moves or clarify why the chosen move is clearest.
2. **Queue interactive `/try` drills in Chessir:**
   - Call `queue_drills` (or Slice 5 `create_homework_pack` when present) to persist the homework into the student's Chessir profile and obtain playable `/try` URLs.
3. **Generate printable HTML/PDF worksheet (in coding agents with Python `3.9+`):**
   - Write a JSON spec file in `/tmp/chessir_homework.json`:
     ```json
     {
       "title": "Week 3 Opening & Tactical Homework",
       "student": "Alex",
       "subtitle": "Solve before Thursday's lesson — scan or open /try links to test moves.",
       "items": [
         {
           "title": "1. Scandinavian Punishment",
           "fen": "r1b1kbnr/ppp1pppp/2n3q1/8/8/2N2N2/PPPPBPPP/R1BQK2R w KQkq - 0 1",
           "color": "white",
           "prompt": "White to move. Find the strongest developing strike.",
           "solution": "6. Nb5!",
           "note": "Attacks c7 and prepares d4; 66.5% of 1400-1600 Blitz players miss this.",
           "tryUrl": "https://chessir.app/try?drill=..."
         }
       ]
     }
     ```
   - Run:
     ```bash
     python3 <this-skill>/scripts/render_worksheet.py --input /tmp/chessir_homework.json --out ./chessir_homework.html
     ```
   - Tell the user they can open the HTML in any browser and use **Print → Save as PDF** (the Answer Key automatically breaks onto its own page).
   - If in a chat-only host without local file output, present the clean numbered prompts, the `/try` links, and a collapsible/separated Answer Key at the bottom.

## Strict Verification Rules

- Never place the solution move inside the student-facing `prompt`; keep answers strictly in `solution` / `note` on the Answer Key page.
- Never fabricate `/try` URLs—only include URLs returned by `queue_drills` / `create_homework_pack`.
