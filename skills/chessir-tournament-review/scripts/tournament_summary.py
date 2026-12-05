#!/usr/bin/env python3
"""Parse a multi-round tournament PGN into round-by-round scores and opening prefixes (Python 3.9+ stdlib)."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional

HEADER_RE = re.compile(r'^\[([A-Za-z0-9_]+)\s+"((?:[^"\\]|\\.)*)"\]\s*$')
RESULT_TOKENS = {"1-0", "0-1", "1/2-1/2", "*"}


def strip_comments_and_variations(movetext: str) -> str:
    out: List[str] = []
    brace = 0
    paren = 0
    for ch in movetext:
        if ch == "{":
            brace += 1
            out.append(" ")
        elif ch == "}" and brace > 0:
            brace -= 1
            out.append(" ")
        elif brace == 0:
            if ch == "(":
                paren += 1
                out.append(" ")
            elif ch == ")" and paren > 0:
                paren -= 1
                out.append(" ")
            elif paren == 0:
                out.append(ch)
    return "".join(out)


def parse_moves(movetext: str) -> List[str]:
    clean = strip_comments_and_variations(movetext)
    clean = re.sub(r";[^\n]*", " ", clean)
    clean = re.sub(r"\$\d+", " ", clean)
    moves: List[str] = []
    for raw_tok in clean.split():
        tok = re.sub(r"^\d+\.{1,3}", "", raw_tok).strip()
        if not tok or tok in RESULT_TOKENS:
            continue
        tok = re.sub(r"[!?]+$", "", tok)
        if tok:
            moves.append(tok)
    return moves


def parse_pgn_games(pgn_text: str) -> List[Dict[str, Any]]:
    games: List[Dict[str, Any]] = []
    headers: Dict[str, str] = {}
    move_lines: List[str] = []
    in_moves = False

    def flush() -> None:
        if headers or move_lines:
            games.append({"headers": dict(headers), "moves": parse_moves("\n".join(move_lines))})
            headers.clear()
            move_lines.clear()

    for raw_line in pgn_text.splitlines():
        line = raw_line.strip()
        hm = HEADER_RE.match(line)
        if hm:
            if in_moves:
                flush()
                in_moves = False
            headers[hm.group(1)] = hm.group(2).replace('\\"', '"')
        elif line:
            in_moves = True
            move_lines.append(line)
    flush()
    return [g for g in games if g["headers"] or g["moves"]]


def summarize_tournament(games: List[Dict[str, Any]], player: Optional[str] = None) -> Dict[str, Any]:
    players: Counter[str] = Counter()
    for g in games:
        for k in ("White", "Black"):
            name = (g["headers"].get(k) or "").strip()
            if name and name != "?":
                players[name] += 1

    target = (player or (players.most_common(1)[0][0] if players else "")).strip()
    target_lower = target.lower()

    rounds: List[Dict[str, Any]] = []
    totals = {"games": 0, "points": 0.0, "wins": 0, "draws": 0, "losses": 0}
    splits = {
        "white": {"games": 0, "points": 0.0, "wins": 0, "draws": 0, "losses": 0},
        "black": {"games": 0, "points": 0.0, "wins": 0, "draws": 0, "losses": 0},
    }

    for idx, g in enumerate(games, start=1):
        h = g["headers"]
        w = (h.get("White") or "").strip()
        b = (h.get("Black") or "").strip()
        if target_lower:
            if w.lower() == target_lower:
                color = "white"
                opp = b
            elif b.lower() == target_lower:
                color = "black"
                opp = w
            else:
                continue
        else:
            color = "white"
            opp = b

        res = (h.get("Result") or "*").strip()
        pts = 0.5 if res == "1/2-1/2" else (1.0 if ((res == "1-0" and color == "white") or (res == "0-1" and color == "black")) else (0.0 if res in ("1-0", "0-1") else None))
        totals["games"] += 1
        splits[color]["games"] += 1
        if pts is not None:
            totals["points"] += pts
            splits[color]["points"] += pts
            if pts == 1.0:
                totals["wins"] += 1
                splits[color]["wins"] += 1
            elif pts == 0.5:
                totals["draws"] += 1
                splits[color]["draws"] += 1
            else:
                totals["losses"] += 1
                splits[color]["losses"] += 1

        rounds.append({
            "round": (h.get("Round") or str(idx)).strip(),
            "event": (h.get("Event") or "").strip(),
            "color": color,
            "opponent": opp,
            "result": res,
            "points": pts,
            "eco": (h.get("ECO") or "").strip(),
            "opening": (h.get("Opening") or "").strip(),
            "fullMoves": (len(g["moves"]) + 1) // 2,
            "openingMoves": g["moves"][:16],
        })

    return {
        "player": target or "Unknown",
        "detectedPlayers": [name for name, _ in players.most_common(10)],
        "totals": totals,
        "splits": splits,
        "rounds": rounds,
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Summarize a multi-round tournament PGN file.")
    parser.add_argument("--pgn", required=True, help="Path to tournament PGN file")
    parser.add_argument("--player", help="Target player name (defaults to most frequent player)")
    parser.add_argument("--json", action="store_true", help="Output JSON")
    args = parser.parse_args(argv)

    path = Path(args.pgn)
    if not path.is_file():
        print(f"PGN file not found: {path}", file=sys.stderr)
        return 1
    games = parse_pgn_games(path.read_text(encoding="utf-8", errors="replace"))
    summary = summarize_tournament(games, player=args.player)

    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        t = summary["totals"]
        print(f"Tournament summary for {summary['player']}: {t['points']} / {t['games']} ({t['wins']}W-{t['draws']}D-{t['losses']}L)")
        for r in summary["rounds"]:
            print(f"  R{r['round']} ({r['color']} vs {r['opponent']}): {r['result']} [{r['eco'] or r['opening']}] ({r['fullMoves']} moves)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
