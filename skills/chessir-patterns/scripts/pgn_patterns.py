#!/usr/bin/env python3
"""Scan a PGN archive for recurring opening leaks, fast losses, and clock collapses (Python 3.9+ stdlib)."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional

HEADER_RE = re.compile(r'^\[([A-Za-z0-9_]+)\s+"((?:[^"\\]|\\.)*)"\]\s*$')
CLK_RE = re.compile(r"\[%clk\s+(\d+):(\d+):(\d+(?:\.\d+)?)\]")
RESULT_TOKENS = {"1-0", "0-1", "1/2-1/2", "*"}


def strip_variations_keep_comments(movetext: str) -> str:
    out: List[str] = []
    brace = 0
    paren = 0
    for ch in movetext:
        if ch == "{":
            brace += 1
            if paren == 0:
                out.append(ch)
        elif ch == "}" and brace > 0:
            brace -= 1
            if paren == 0:
                out.append(ch)
        elif brace == 0 and ch == "(":
            paren += 1
        elif brace == 0 and ch == ")" and paren > 0:
            paren -= 1
        elif paren == 0:
            out.append(ch)
    return "".join(out)


def parse_game_details(movetext: str) -> Dict[str, Any]:
    clean = strip_variations_keep_comments(movetext)
    clocks = []
    for m in CLK_RE.finditer(clean):
        secs = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
        clocks.append(secs)
    no_comments = re.sub(r"\{[^}]*\}", " ", clean)
    no_comments = re.sub(r";[^\n]*", " ", no_comments)
    no_comments = re.sub(r"\$\d+", " ", no_comments)
    moves: List[str] = []
    for raw_tok in no_comments.split():
        tok = re.sub(r"^\d+\.{1,3}", "", raw_tok).strip()
        if not tok or tok in RESULT_TOKENS:
            continue
        tok = re.sub(r"[!?]+$", "", tok)
        if tok:
            moves.append(tok)
    return {"moves": moves, "clocks": clocks}


def parse_pgn_games(pgn_text: str) -> List[Dict[str, Any]]:
    games: List[Dict[str, Any]] = []
    headers: Dict[str, str] = {}
    move_lines: List[str] = []
    in_moves = False

    def flush() -> None:
        if headers or move_lines:
            parsed = parse_game_details("\n".join(move_lines))
            games.append({"headers": dict(headers), **parsed})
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


def format_line(moves: List[str]) -> str:
    parts: List[str] = []
    for idx, san in enumerate(moves):
        parts.append(f"{idx // 2 + 1}.{san}" if idx % 2 == 0 else san)
    return " ".join(parts)


def detect_player(games: List[Dict[str, Any]]) -> Optional[str]:
    counts: Counter[str] = Counter()
    for g in games:
        for key in ("White", "Black"):
            val = (g["headers"].get(key) or "").strip()
            if val and val != "?":
                counts[val] += 1
    return counts.most_common(1)[0][0] if counts else None


def analyze_patterns(games: List[Dict[str, Any]], player: Optional[str] = None) -> Dict[str, Any]:
    target = (player or detect_player(games) or "").strip()
    target_lower = target.lower()

    totals = {"games": 0, "wins": 0, "draws": 0, "losses": 0}
    by_color: Dict[str, Dict[str, int]] = {
        "white": {"games": 0, "wins": 0, "draws": 0, "losses": 0},
        "black": {"games": 0, "wins": 0, "draws": 0, "losses": 0},
    }
    terminations: Counter[str] = Counter()
    short_losses: List[Dict[str, Any]] = []
    clock_trouble_losses: List[Dict[str, Any]] = []
    opening_buckets: Dict[str, Dict[str, Any]] = defaultdict(lambda: {"color": "", "line": "", "moves": [], "eco": "", "games": 0, "wins": 0, "draws": 0, "losses": 0, "examples": []})

    for g in games:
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
        outcome = "draw" if res == "1/2-1/2" else ("win" if ((res == "1-0" and color == "white") or (res == "0-1" and color == "black")) else ("loss" if res in ("1-0", "0-1") else "other"))
        totals["games"] += 1
        by_color[color]["games"] += 1
        if outcome == "win":
            totals["wins"] += 1
            by_color[color]["wins"] += 1
        elif outcome == "draw":
            totals["draws"] += 1
            by_color[color]["draws"] += 1
        elif outcome == "loss":
            totals["losses"] += 1
            by_color[color]["losses"] += 1

        term = (h.get("Termination") or "Unknown").strip()
        if outcome == "loss":
            terminations[term] += 1

        plies = len(g["moves"])
        full_moves = (plies + 1) // 2
        if outcome == "loss" and full_moves <= 20:
            short_losses.append({
                "color": color,
                "opponent": opp,
                "fullMoves": full_moves,
                "eco": h.get("ECO", ""),
                "opening": format_line(g["moves"][:8]),
                "date": h.get("Date", ""),
            })

        # Player's clocks are even indices for white, odd for black
        player_clocks = g["clocks"][0::2] if color == "white" else g["clocks"][1::2]
        if outcome == "loss" and player_clocks and min(player_clocks) <= 20.0:
            clock_trouble_losses.append({
                "color": color,
                "opponent": opp,
                "minClockSec": round(min(player_clocks), 1),
                "termination": term,
                "opening": format_line(g["moves"][:6]),
            })

        prefix = g["moves"][:6]
        line_str = format_line(prefix)
        key = f"{color}:{line_str or h.get('ECO', 'Unknown')}"
        ob = opening_buckets[key]
        ob["color"] = color
        ob["line"] = line_str
        ob["moves"] = prefix
        if not ob["eco"] and h.get("ECO"):
            ob["eco"] = h["ECO"]
        ob["games"] += 1
        if outcome == "win":
            ob["wins"] += 1
        elif outcome == "draw":
            ob["draws"] += 1
        elif outcome == "loss":
            ob["losses"] += 1
            if len(ob["examples"]) < 3:
                ob["examples"].append({"opponent": opp, "fullMoves": full_moves, "date": h.get("Date", "")})

    weak_openings = []
    for ob in opening_buckets.values():
        decided = ob["wins"] + ob["draws"] + ob["losses"]
        if ob["games"] >= 2 and decided > 0:
            score_pct = round(((ob["wins"] + 0.5 * ob["draws"]) / decided) * 100, 1)
            if score_pct <= 45.0:
                weak_openings.append({**ob, "scorePct": score_pct})
    weak_openings.sort(key=lambda x: (-x["losses"], x["scorePct"], -x["games"]))

    return {
        "player": target or "Unknown",
        "totals": totals,
        "byColor": by_color,
        "lossTerminations": dict(terminations.most_common(6)),
        "shortLosses": short_losses[:8],
        "shortLossCount": len(short_losses),
        "clockTroubleLosses": clock_trouble_losses[:8],
        "clockTroubleLossCount": len(clock_trouble_losses),
        "recurringWeakOpenings": weak_openings[:8],
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Find recurring mistake patterns in a PGN archive.")
    parser.add_argument("--pgn", required=True, help="Path to PGN file")
    parser.add_argument("--player", help="Player name to analyze")
    parser.add_argument("--json", action="store_true", help="Output JSON")
    args = parser.parse_args(argv)

    path = Path(args.pgn)
    if not path.is_file():
        print(f"PGN file not found: {path}", file=sys.stderr)
        return 1
    games = parse_pgn_games(path.read_text(encoding="utf-8", errors="replace"))
    summary = analyze_patterns(games, player=args.player)

    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        t = summary["totals"]
        print(f"Patterns for {summary['player']}: {t['games']} games ({t['wins']}W/{t['draws']}D/{t['losses']}L)")
        print(f"Short losses (<=20 moves): {summary['shortLossCount']} | Clock-trouble losses (<=20s): {summary['clockTroubleLossCount']}")
        for item in summary["recurringWeakOpenings"][:5]:
            print(f"  - [{item['color']}] {item['line']}: {item['games']}g, score {item['scorePct']}%")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
