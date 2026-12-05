#!/usr/bin/env python3
"""Render a self-contained printable HTML worksheet with SVG boards and Answer Key (Python 3.9+ stdlib)."""

from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

PIECE_GLYPHS = {
    "K": "♔", "Q": "♕", "R": "♖", "B": "♗", "N": "♘", "P": "♙",
    "k": "♚", "q": "♛", "r": "♜", "b": "♝", "n": "♞", "p": "♟",
}


def parse_fen_board(fen: str) -> List[List[str]]:
    placement = (fen or "").strip().split()[0]
    ranks = placement.split("/")
    if len(ranks) != 8:
        raise ValueError(f"Invalid FEN placement: {fen}")
    grid: List[List[str]] = []
    for r in ranks:
        row: List[str] = []
        for ch in r:
            if ch.isdigit():
                row.extend([""] * int(ch))
            elif ch in PIECE_GLYPHS:
                row.append(ch)
            else:
                raise ValueError(f"Unexpected FEN symbol '{ch}' in {fen}")
        if len(row) != 8:
            raise ValueError(f"Invalid FEN rank width in {fen}")
        grid.append(row)
    return grid


def render_svg_board(fen: str, orientation: str = "white", size: int = 240) -> str:
    grid = parse_fen_board(fen)
    sq = size / 8.0
    flipped = orientation.lower() == "black"
    parts: List[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" width="{size}" height="{size}" role="img" aria-label="Chess diagram">'
    ]
    for vr in range(8):
        for vf in range(8):
            r = 7 - vr if flipped else vr
            f = 7 - vf if flipped else vf
            is_light = (r + f) % 2 == 0
            fill = "#f1f5f9" if is_light else "#64748b"
            x = vf * sq
            y = vr * sq
            parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{sq:.1f}" height="{sq:.1f}" fill="{fill}"/>')
            piece = grid[r][f]
            if piece:
                glyph = PIECE_GLYPHS[piece]
                is_white_piece = piece.isupper()
                text_fill = "#ffffff" if is_white_piece else "#0f172a"
                stroke = "#0f172a" if is_white_piece else "#f8fafc"
                parts.append(
                    f'<text x="{x + sq / 2:.1f}" y="{y + sq * 0.74:.1f}" '
                    f'text-anchor="middle" font-size="{sq * 0.74:.1f}" '
                    f'font-family="Apple Symbols, Segoe UI Symbol, Noto Sans Symbols, sans-serif" '
                    f'fill="{text_fill}" stroke="{stroke}" stroke-width="0.9" paint-order="stroke">{glyph}</text>'
                )
    parts.append(f'<rect x="0.5" y="0.5" width="{size - 1}" height="{size - 1}" fill="none" stroke="#334155" stroke-width="1"/>')
    parts.append("</svg>")
    return "".join(parts)


def render_worksheet_html(spec: Dict[str, Any]) -> str:
    title = html.escape(str(spec.get("title") or "Chessir Homework Worksheet"))
    student = html.escape(str(spec.get("student") or ""))
    subtitle = html.escape(str(spec.get("subtitle") or "Solve each position, then check your answers or play them interactively on Chessir."))
    items: List[Dict[str, Any]] = list(spec.get("items") or [])
    if not items:
        raise ValueError("Worksheet spec must include at least one item.")

    puzzle_cards: List[str] = []
    answer_rows: List[str] = []
    for idx, item in enumerate(items, start=1):
        item_title = html.escape(str(item.get("title") or f"Puzzle {idx}"))
        fen = str(item.get("fen") or "").strip()
        color = "black" if str(item.get("color") or "white").lower() == "black" else "white"
        prompt = html.escape(str(item.get("prompt") or f"{color.title()} to move."))
        solution = html.escape(str(item.get("solution") or ""))
        note = html.escape(str(item.get("note") or ""))
        try_url = str(item.get("tryUrl") or "").strip()
        svg = render_svg_board(fen, orientation=color)

        link_html = ""
        if try_url.startswith(("https://", "http://", "/")):
            safe_url = html.escape(try_url, quote=True)
            link_html = f'<div class="try-link">Interactive drill: <a href="{safe_url}">{safe_url}</a></div>'

        puzzle_cards.append(
            f"""<article class="card">
  <div class="board">{svg}</div>
  <div class="meta">
    <h2>{item_title}</h2>
    <p class="side">{color.title()} to move</p>
    <p class="prompt">{prompt}</p>
    <div class="write-line">Your move: ____________________________</div>
    {link_html}
  </div>
</article>"""
        )

        answer_rows.append(
            f"""<li class="answer-item">
  <strong>{item_title}</strong> — <span class="sol">{solution}</span>
  {f'<p class="note">{note}</p>' if note else ''}
</li>"""
        )

    student_line = f'<div class="student">Student: <strong>{student}</strong></div>' if student else ""
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<style>
  :root {{ color-scheme: light; }}
  body {{ margin: 0; padding: 24px; font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; color: #0f172a; background: #ffffff; line-height: 1.45; }}
  .wrap {{ max-width: 900px; margin: 0 auto; }}
  header {{ border-bottom: 2px solid #0f172a; padding-bottom: 12px; margin-bottom: 20px; display: flex; justify-content: space-between; gap: 16px; align-items: flex-end; flex-wrap: wrap; }}
  h1 {{ margin: 0; font-size: 1.5rem; }}
  .subtitle {{ margin: 4px 0 0; color: #475569; font-size: 0.92rem; }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(380px, 1fr)); gap: 16px; }}
  .card {{ border: 1px solid #cbd5e1; border-radius: 10px; padding: 14px; display: flex; gap: 14px; align-items: flex-start; break-inside: avoid; }}
  .board {{ flex: 0 0 auto; }}
  .meta h2 {{ margin: 0 0 4px; font-size: 1.05rem; }}
  .side {{ margin: 0 0 6px; font-size: 0.82rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.04em; color: #334155; }}
  .prompt {{ margin: 0 0 12px; font-size: 0.94rem; }}
  .write-line {{ font-size: 0.88rem; color: #475569; margin-bottom: 8px; }}
  .try-link {{ font-size: 0.76rem; color: #0f172a; word-break: break-all; }}
  .answer-key {{ page-break-before: always; break-before: page; margin-top: 32px; border-top: 2px solid #0f172a; padding-top: 16px; }}
  .answer-list {{ padding-left: 20px; }}
  .answer-item {{ margin-bottom: 12px; break-inside: avoid; }}
  .sol {{ font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-weight: 700; }}
  .note {{ margin: 4px 0 0; color: #334155; font-size: 0.92rem; }}
  footer {{ margin-top: 28px; padding-top: 10px; border-top: 1px solid #e2e8f0; font-size: 0.8rem; color: #64748b; display: flex; justify-content: space-between; }}
  @media print {{
    body {{ padding: 12px; }}
    .no-print {{ display: none; }}
  }}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div>
      <h1>{title}</h1>
      <p class="subtitle">{subtitle}</p>
    </div>
    {student_line}
  </header>
  <section class="grid">
    {"".join(puzzle_cards)}
  </section>
  <section class="answer-key">
    <h2>Answer Key</h2>
    <ol class="answer-list">
      {"".join(answer_rows)}
    </ol>
  </section>
  <footer>
    <span>Made with Chessir · <a href="https://chessir.app">https://chessir.app</a></span>
    <span>Print or Save as PDF</span>
  </footer>
</div>
</body>
</html>
"""


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Generate a printable HTML/PDF chess homework worksheet.")
    parser.add_argument("--input", required=True, help="JSON worksheet specification path")
    parser.add_argument("--out", required=True, help="Output HTML file path")
    args = parser.parse_args(argv)

    in_path = Path(args.input)
    if not in_path.is_file():
        print(f"Input JSON not found: {in_path}", file=sys.stderr)
        return 1
    try:
        spec = json.loads(in_path.read_text(encoding="utf-8"))
        rendered = render_worksheet_html(spec)
    except (ValueError, json.JSONDecodeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(rendered, encoding="utf-8")
    print(f"Wrote worksheet ({len(spec.get('items', []))} item(s)) to {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
