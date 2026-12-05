#!/usr/bin/env python3
"""Fetch public Chess.com or Lichess games as PGN using Python 3.9+ stdlib only."""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional

USER_AGENT = "ChessirPlugin/1.0 (+https://chessir.app)"
LICHESS_GAME_URL_RE = re.compile(r"https?://(?:www\.)?lichess\.org/([A-Za-z0-9]{8})(?:[A-Za-z0-9]{4})?(?:[/?#].*)?$")
CHESSCOM_GAME_URL_RE = re.compile(r"https?://(?:www\.)?chess\.com/game/(?:live|daily)/(\d+)")


def _http_get(url: str, accept: str = "application/json", timeout: int = 20) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": accept})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def fetch_lichess_user_pgn(username: str, max_games: int = 50, perf_type: Optional[str] = None) -> str:
    params: Dict[str, str] = {
        "max": str(max(1, min(max_games, 200))),
        "pgnInJson": "false",
        "clocks": "true",
        "opening": "true",
    }
    if perf_type:
        params["perfType"] = perf_type
    qs = urllib.parse.urlencode(params)
    url = f"https://lichess.org/api/games/user/{urllib.parse.quote(username)}?{qs}"
    raw = _http_get(url, accept="application/x-chess-pgn")
    return raw.decode("utf-8", errors="replace").strip()


def fetch_lichess_single_game(game_id: str) -> str:
    url = f"https://lichess.org/game/export/{urllib.parse.quote(game_id)}?clocks=true&evals=false&opening=true"
    raw = _http_get(url, accept="application/x-chess-pgn")
    return raw.decode("utf-8", errors="replace").strip()


def fetch_chesscom_user_pgn(username: str, max_games: int = 50) -> str:
    handle = username.strip().lower()
    archives_url = f"https://api.chess.com/pub/player/{urllib.parse.quote(handle)}/games/archives"
    archives_data: Dict[str, Any] = json.loads(_http_get(archives_url).decode("utf-8"))
    archive_urls: List[str] = list(archives_data.get("archives") or [])
    collected: List[str] = []
    for month_url in reversed(archive_urls):
        if len(collected) >= max_games:
            break
        month_data: Dict[str, Any] = json.loads(_http_get(month_url).decode("utf-8"))
        games = list(month_data.get("games") or [])
        for g in reversed(games):
            pgn = (g.get("pgn") or "").strip()
            if pgn:
                collected.append(pgn)
            if len(collected) >= max_games:
                break
    return "\n\n".join(collected)


def fetch_chesscom_single_game(game_url: str, username: Optional[str]) -> str:
    m = CHESSCOM_GAME_URL_RE.match(game_url.strip())
    if not m:
        raise ValueError(f"Unrecognized Chess.com game URL: {game_url}")
    target_id = m.group(1)
    if not username:
        raise ValueError("Chess.com game URL lookup requires --user <one-of-the-players>.")
    handle = username.strip().lower()
    archives_url = f"https://api.chess.com/pub/player/{urllib.parse.quote(handle)}/games/archives"
    archives_data: Dict[str, Any] = json.loads(_http_get(archives_url).decode("utf-8"))
    for month_url in reversed(list(archives_data.get("archives") or [])):
        month_data: Dict[str, Any] = json.loads(_http_get(month_url).decode("utf-8"))
        for g in reversed(list(month_data.get("games") or [])):
            url = str(g.get("url") or "")
            if target_id in url:
                pgn = (g.get("pgn") or "").strip()
                if pgn:
                    return pgn
    raise LookupError(f"Game {target_id} not found in recent archives for {username}.")


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Fetch public Chess.com or Lichess games as PGN.")
    parser.add_argument("--source", choices=["chesscom", "lichess"], help="Platform for username lookup")
    parser.add_argument("--user", help="Chess.com or Lichess username")
    parser.add_argument("--url", help="Single Lichess or Chess.com game URL")
    parser.add_argument("--max", type=int, default=50, help="Maximum games to fetch (1..200)")
    parser.add_argument("--perf", help="Optional Lichess perfType filter (e.g. blitz,rapid)")
    parser.add_argument("--out", help="Output PGN file path (defaults to stdout)")
    parser.add_argument("--json", action="store_true", help="Print JSON metadata summary to stdout")
    args = parser.parse_args(argv)

    try:
        if args.url:
            lm = LICHESS_GAME_URL_RE.match(args.url.strip())
            if lm:
                pgn_text = fetch_lichess_single_game(lm.group(1))
            elif CHESSCOM_GAME_URL_RE.match(args.url.strip()):
                pgn_text = fetch_chesscom_single_game(args.url, args.user)
            else:
                raise ValueError(f"Unsupported game URL: {args.url}")
        elif args.source and args.user:
            if args.source == "lichess":
                pgn_text = fetch_lichess_user_pgn(args.user, max_games=args.max, perf_type=args.perf)
            else:
                pgn_text = fetch_chesscom_user_pgn(args.user, max_games=args.max)
        else:
            parser.error("Provide either --url or both --source and --user.")
            return 2
    except (urllib.error.URLError, urllib.error.HTTPError, ValueError, LookupError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    game_count = len(re.findall(r'^\[Event\s+"', pgn_text, flags=re.M)) if pgn_text else 0
    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(pgn_text + ("\n" if pgn_text else ""), encoding="utf-8")
        if args.json:
            print(json.dumps({"ok": True, "games": game_count, "out": str(out_path)}, indent=2))
        else:
            print(f"Wrote {game_count} game(s) to {out_path}")
    elif args.json:
        print(json.dumps({"ok": True, "games": game_count, "pgn": pgn_text}, indent=2))
    else:
        print(pgn_text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
