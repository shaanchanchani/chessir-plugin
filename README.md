# Chessir Plugin (`chessir-plugin`)

Official open-source MIT plugin, 13 agent skills, pure-Python 3.9+ local PGN/worksheet helpers, and Remote MCP configuration for **Chessir** (`https://chessir.app`).

Connect Claude, ChatGPT, Codex, Cursor, Gemini CLI, or Antigravity to your Chessir account so your AI assistant can inspect your FSRS drill queue, verify opening moves against **407,680 Lichess human opening positions** and Stockfish evaluations, scout opponents, review games, compile verified studies in one turn via Code Mode, and sync interactive drills straight back to your iPhone PWA and browser tab.

---

## Quick Connect (Remote MCP)

- **Streamable HTTP MCP endpoint:** `https://chessir.app/mcp`
- **Auth:** OAuth 2.1 PKCE (`S256`) with your Chessir Google account (`/.well-known/oauth-protected-resource`)
- **Agent discovery & installer:** `https://chessir.app/llms.txt` and `https://chessir.app/setup.md`

### Claude Code
```bash
claude plugin marketplace add shaanchanchani/chessir-plugin
claude plugin install chessir@chessir
```
Then run `/reload-plugins` (or restart Claude Code) and authenticate on first MCP tool call.

### Claude.ai / Claude Desktop
1. Open **Settings → Connectors → Add custom connector** and enter `https://chessir.app/mcp` (or add `shaanchanchani/chessir-plugin` via **Customize → Plugins**).
2. Sign in with your Chessir account.

### ChatGPT
Add `https://chessir.app/mcp` as a custom MCP App / Connector in Developer Mode and sign in with OAuth.

### Codex, Cursor, Gemini CLI & Antigravity
Download `https://chessir.app/plugin/chessir.zip`, copy `skills/*` into your agent's skills directory, and add `https://chessir.app/mcp` as an HTTP MCP server (see [`docs/setup.md`](./docs/setup.md) for copy-paste configs per client).

---

## Included Skills (13)

| Skill | Persona | Runs In | Helper Script |
|---|---|---|---|
| `chessir-repertoire` | Player | Any MCP host (Code Mode) | — |
| `chessir-opening-drill` | Player | Any MCP host | — |
| `chessir-position` | Player | Any MCP host | — |
| `chessir-trap-finder` | Player / Creator | Any MCP host (Code Mode) | — |
| `chessir-game-review` | Player | Any MCP host (local `fetch_games.py` optional) | — |
| `chessir-opponent-prep` | Player | Any MCP host + local PGN/fetch scripts | `scripts/fetch_games.py`, `scripts/pgn_scout.py` |
| `chessir-patterns` | Player | Any MCP host + local PGN analyzer | `scripts/pgn_patterns.py` |
| `chessir-parent-recap` | Parent | Any MCP host | — |
| `chessir-coach-lesson` | Coach | Any MCP host | — |
| `chessir-coach-monitor` | Coach | Any MCP host + live Coach DO | — |
| `chessir-homework` | Coach | Coding agent (HTML worksheet) + MCP `/try` | `scripts/render_worksheet.py` |
| `chessir-creator-video` | Creator | Any MCP host + `/cast` & `/try` | — |
| `chessir-tournament-review` | Coach / Player | Coding agent (multi-round PGN) + MCP | `scripts/tournament_summary.py` |

All local helper scripts use **pure Python 3.9+ standard library only** (`pip install` not required).

---

## Why Closed-Loop MCP Beats Disposable Chat Output

1. **No hallucinated lines:** Every persisted study and drill passes server-side legal-move + Stockfish soundness verification (`lossCp <= 50`) and surfaces competitive `<= 40 cp` alternatives.
2. **Real club-level probabilities:** Opening frequency and trap fall rates come from 407,680 real Lichess positions segmented by exact speed and rating band (`600–2500+`).
3. **Zero-latency in-chat drilling:** `present_drill` renders the interactive `ui://chessir/drill.html` MCP App widget, grading moves via app-only `grade_drill_move` with zero extra LLM turns.
4. **Synced to your pocket:** Studies, FSRS spaced-repetition drills, and live board staging (`stage_live_board`) persist directly to your Chessir account at `https://chessir.app`.

---

## Development & Validation

Requires Node.js >= 20 and Python 3.9+.

```bash
npm run validate   # Validate manifests, 13 SKILL.md frontmatters, safety scan, and Python syntax
npm test           # Run validator, packager, and Python script fixture tests
npm run package    # Build dist/chessir.zip
```

## License

MIT — see [`LICENSE`](./LICENSE).
