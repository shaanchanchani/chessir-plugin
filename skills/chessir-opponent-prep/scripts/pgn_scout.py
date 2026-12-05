#!/usr/bin/env python3
"""Aggregate a player's White/Black opening tendencies and scores from a PGN file (Python 3.9+ stdlib)."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

HEADER_RE = re.compile(r'^\[([A-Za-z0-9_]+)\s+"((?:[^"\\]|\\.)*)"\]\s*$')
RESULT_TOKENS = {"1-0", "0-1", "1/2-1/2", "*"}


def strip_comments_and_variations(movetext: str) -> str:
    out: List[str] = []
    brace_depth = 0
    paren_depth = 0
    i = 0
    n = len(movetext)
    while i < n:
        ch = movetext[i]
        if ch == "{":
            brace_depth += 1
            out.append(" ")
        elif ch == "}" and brace_depth > 0:
            brace_depth -= 1
            out.append(" ")
        elif brace_depth == 0:
            if ch == "(":
                paren_depth += 1
                out.append(" ")
            elif ch == ")" and paren_depth > 0:
                paren_depth -= 1
                out.append(" ")
            elif paren_depth == 0:
                out.append(ch)
        i += 1
    return "".join(out)


def parse_san_moves(movetext: str, max_plies: int = 20) -> List[str]:
    clean = strip_comments_and_variations(movetext)
    clean = re.sub(r";[^\n]*", " ", clean)
    clean = re.sub(r"\$\d+", " ", clean)
    moves: List[str] = []
    for raw_tok in clean.split():
        tok = re.sub(r"^\d+\.{1,3}", "", raw_tok).strip()
        if not tok or tok in RESULT_TOKENS:
            continue
        tok = re.sub(r"[!?]+$", "", tok)
        if not tok:
            continue
        moves.append(tok)
        if len(moves) >= max_plies:
            break
    return moves


def parse_pgn_games(pgn_text: str, max_plies: int = 20) -> List[Dict[str, Any]]:
    games: List[Dict[str, Any]] = []
    headers: Dict[str, str] = {}
    move_lines: List[str] = []
    in_moves = False

    def flush() -> None:
        if headers or move_lines:
            games.append({
                "headers": dict(headers),
                "moves": parse_san_moves("\n".join(move_lines), max_plies=max_plies),
            })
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


def score_for_color(result: str, color: str) -> Optional[float]:
    if result == "1-0":
        return 1.0 if color == "white" else 0.0
    if result == "0-1":
        return 0.0 if color == "white" else 1.0
    if result == "1/2-1/2":
        return 0.5
    return None


def format_line(moves: List[str]) -> str:
    parts: List[str] = []
    for idx, san in enumerate(moves):
        if idx % 2 == 0:
            parts.append(f"{idx // 2 + 1}.{san}")
        else:
            parts.append(san)
    return " ".join(parts)


def detect_primary_player(games: List[Dict[str, Any]]) -> Optional[str]:
    counts: Counter[str] = Counter()
    for g in games:
        for key in ("White", "Black"):
            name = (g["headers"].get(key) or "").strip()
            if name and name != "?":
                counts[name] += 1
    return counts.most_common(1)[0][0] if counts else None


def scout_player(games: List[Dict[str, Any]], player: Optional[str] = None, prefix_plies: int = 8) -> Dict[str, Any]:
    target = (player or detect_primary_player(games) or "").strip()
    target_lower = target.lower()

    sides: Dict[str, Dict[str, Any]] = {
        "white": {"games": 0, "wins": 0, "draws": 0, "losses": 0, "scoreSum": 0.0, "openings": defaultdict(lambda: {"games": 0, "wins": 0, "draws": 0, "losses": 0, "scoreSum": 0.0, "eco": "", "name": "", "line": "", "sampleMoves": []})},
        "black": {"games": 0, "wins": 0, "draws": 0, "losses": 0, "scoreSum": 0.0, "openings": defaultdict(lambda: {"games": 0, "wins": 0, "draws": 0, "losses": 0, "scoreSum": 0.0, "eco": "", "name": "", "line": "", "sampleMoves": []})},
    }

    matched_games = 0
    for g in games:
        h = g["headers"]
        w = (h.get("White") or "").strip()
        b = (h.get("Black") or "").strip()
        if target_lower:
            if w.lower() == target_lower:
                color = "white"
            elif b.lower() == target_lower:
                color = "black"
            else:
                continue
        else:
            color = "white"
        matched_games += 1
        result = (h.get("Result") or "*").strip()
        pts = score_for_color(result, color)
        side = sides[color]
        side["games"] += 1
        if pts is not None:
            side["scoreSum"] += pts
            if pts == 1.0:
                side["wins"] += 1
            elif pts == 0.5:
                side["draws"] += 1
            else:
                side["losses"] += 1

        prefix = g["moves"][:prefix_plies]
        line_str = format_line(prefix)
        eco = (h.get("ECO") or "").strip()
        op_name = (h.get("Opening") or "").strip() or (eco if eco else line_str or "Unknown")
        bucket_key = line_str or op_name
        bucket = side["openings"][bucket_key]
        bucket["games"] += 1
        if not bucket["eco"] and eco:
            bucket["eco"] = eco
        if not bucket["name"]:
            bucket["name"] = op_name
        if not bucket["line"]:
            bucket["line"] = line_str
        if not bucket["sampleMoves"]:
            bucket["sampleMoves"] = prefix
        if pts is not None:
            bucket["scoreSum"] += pts
            if pts == 1.0:
                bucket["wins"] += 1
            elif pts == 0.5:
                bucket["draws"] += 1
            else:
                bucket["losses"] += 1

    report: Dict[str, Any] = {"player": target or "Unknown", "totalGamesParsed": len(games), "matchedGames": matched_games}
    for color in ("white", "black"):
        s = sides[color]
        total = s["games"]
        decided = s["wins"] + s["draws"] + s["losses"]
        rows = []
        for entry in s["openings"].values():
            g_cnt = entry["games"]
            d_cnt = entry["wins"] + entry["draws"] + entry["losses"]
            rows.append({
                "name": entry["name"],
                "eco": entry["eco"],
                "line": entry["line"],
                "moves": entry["sampleMoves"],
                "games": g_cnt,
                "sharePct": round((g_cnt / total) * 100, 1) if total else 0.0,
                "wins": entry["wins"],
                "draws": entry["draws"],
                "losses": entry["losses"],
                "scorePct": round((entry["scoreSum"] / d_cnt) * 100, 1) if d_cnt else None,
            })
        rows.sort(key=lambda r: (-r["games"], (r["scorePct"] if r["scorePct"] is not None else 101.0), r["line"]))
        report[color] = {
            "games": total,
            "wins": s["wins"],
            "draws": s["draws"],
            "losses": s["losses"],
            "scorePct": round((s["scoreSum"] / decided) * 100, 1) if decided else None,
            "topLines": rows[:8],
            "weakestLines": sorted([r for r in rows if r["games"] >= 2 and r["scorePct"] is not None], key=lambda r: (r["scorePct"], -r["games"]))[:5],
        }
    return report


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Scout a player's White/Black opening tendencies from PGN.")
    parser.add_argument("--pgn", required=True, help="Input PGN file path")
    parser.add_argument("--player", help="Target player name (defaults to most frequent player)")
    parser.add_argument("--max-ply", type=int, default=8, help="Opening prefix plies to group (default 8)")
    parser.add_argument("--json", action="store_true", help="Output JSON")
    args = parser.parse_args(argv)

    path = Path(args.pgn)
    if not path.is_file():
        print(f"PGN file not found: {path}", file=sys.stderr)
        return 1
    games = parse_pgn_games(path.read_text(encoding="utf-8", errors="replace"), max_plies=max(args.max_ply, 16))
    report = scout_player(games, player=args.player, prefix_plies=max(2, min(args.max_ply, 16)))

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"Scout report for {report['player']} ({report['matchedGames']} games)")
        for color in ("white", "black"):
            s = report[color]
            print(f"\n[{color.upper()}] {s['games']} games (score {s['scorePct']}%)")
            for row in s["topLines"][:5]:
                print(f"  - {row['line'] or row['name']}: {row['games']} games ({row['sharePct']}%), score {row['scorePct']}%")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
