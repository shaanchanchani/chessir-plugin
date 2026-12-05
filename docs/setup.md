# Set up Chessir

> Official agent-readable setup guide for **Chessir** (`https://chessir.app`). Published at `https://chessir.app/setup.md`.

Your user asked you to connect **Chessir**—a verified chess opening trainer, repertoire compiler, opponent scout, and FSRS coach backed by 407,680 Lichess human opening positions and Stockfish evaluations.

Run non-interactive commands yourself. Any step marked **Your person's step** requires browser OAuth sign-in or restarting an app outside your shell—ask the user cleanly and wait before continuing. Every command below is idempotent and safe to re-run.

**Prerequisites for local PGN/worksheet helpers (optional):** Python `3.9+` standard library (`python3 --version`). No `pip install` or third-party Python packages are required. Remote MCP works in chat apps (Claude.ai, ChatGPT) with zero local tools.

---

## 1. Choose Your Client Setup

### Claude Code

Install the Chessir plugin (includes the Remote MCP connector at `https://chessir.app/mcp` and all 13 Skills):

```bash
claude plugin marketplace add shaanchanchani/chessir-plugin
claude plugin install chessir@chessir
```

Check: `claude plugin list | grep -A3 'chessir'` shows it installed and enabled. If disabled, run `claude plugin enable chessir@chessir`.

> **Your person's step.** Ask them to run `/reload-plugins` in Claude Code (or restart Claude Code), then complete the browser Google OAuth sign-in when Claude connects to `https://chessir.app/mcp`.

---

### Claude.ai / Claude Desktop

1. **Connector (required):**
   > **Your person's step.** Open **Settings → Connectors → Add custom connector**, enter `https://chessir.app/mcp`, and complete Google OAuth sign-in.
2. **Skills (optional in Desktop/Code):** Add `shaanchanchani/chessir-plugin` under **Customize → Plugins → Add marketplace**, or upload `https://chessir.app/plugin/chessir.zip`.

---

### ChatGPT

> **Your person's step.** Enable **Developer Mode** (or Apps/Connectors) in ChatGPT settings, add `https://chessir.app/mcp` as a custom MCP server/app, and authorize via OAuth 2.1 when prompted. Interactive drills render inline via the SEP-1865 board widget.

---

### Codex

1. Download and install the 13 Chessir Skills into `~/.codex/skills` (or your project's `.codex/skills`):

```bash
mkdir -p ~/.codex/skills
curl -fsSL https://chessir.app/plugin/chessir.zip -o /tmp/chessir-plugin.zip
unzip -qo /tmp/chessir-plugin.zip 'skills/*' -d /tmp/chessir-extract
cp -R /tmp/chessir-extract/skills/. ~/.codex/skills/
rm -rf /tmp/chessir-plugin.zip /tmp/chessir-extract
```

2. Add the remote MCP server in `~/.codex/config.toml` (skip if `[mcp_servers.chessir]` already exists):

```toml
[mcp_servers.chessir]
url = "https://chessir.app/mcp"
```

Check: `codex mcp list` lists `chessir`.

> **Your person's step.** Ask them to restart Codex (fully quit and reopen Codex Desktop) and complete the OAuth browser login when prompted.

---

### Cursor

1. Install the 13 Skills into `~/.cursor/skills`:

```bash
mkdir -p ~/.cursor/skills
curl -fsSL https://chessir.app/plugin/chessir.zip -o /tmp/chessir-plugin.zip
unzip -qo /tmp/chessir-plugin.zip 'skills/*' -d /tmp/chessir-extract
cp -R /tmp/chessir-extract/skills/. ~/.cursor/skills/
rm -rf /tmp/chessir-plugin.zip /tmp/chessir-extract
```

2. Merge the `chessir` server into `~/.cursor/mcp.json` (preserving existing entries):

```json
{
  "mcpServers": {
    "chessir": {
      "type": "http",
      "url": "https://chessir.app/mcp"
    }
  }
}
```

> **Your person's step.** Ask them to restart Cursor and complete the browser OAuth prompt for `https://chessir.app/mcp`.

---

### Gemini CLI & Antigravity

1. Install the 13 Skills into your skills directory (`~/.gemini/antigravity/skills/` or `~/.agents/skills/`):

```bash
mkdir -p ~/.agents/skills
curl -fsSL https://chessir.app/plugin/chessir.zip -o /tmp/chessir-plugin.zip
unzip -qo /tmp/chessir-plugin.zip 'skills/*' -d /tmp/chessir-extract
cp -R /tmp/chessir-extract/skills/. ~/.agents/skills/
rm -rf /tmp/chessir-plugin.zip /tmp/chessir-extract
```

2. Add the remote MCP entry to your MCP settings (`~/.gemini/settings.json` for Gemini CLI, or Antigravity MCP config):

```json
{
  "mcpServers": {
    "chessir": {
      "type": "http",
      "url": "https://chessir.app/mcp"
    }
  }
}
```

> **Your person's step.** Authorize `https://chessir.app/mcp` via OAuth when prompted and reload MCP servers if needed.

---

## 2. Verify & Report Status

Report only checks you directly verified:

```text
┌─ Chessir setup ──────────────────────────────────────────┐
│  ✓ Skills      13 chess skills installed                 │
│  ✓ MCP         https://chessir.app/mcp configured        │
│  ⚠ Auth        waiting for Google OAuth sign-in / reload │
└──────────────────────────────────────────────────────────┘
```

Once connected, call `inspect_student` to verify the account and active training profile.

---

## 3. Ready-to-Send Starter Prompts

Offer these based on who the user is:

- **Repertoire (1 turn):** *"Build me a verified White opening trap repertoire for 1400–1600 Blitz and save it to my Chessir drills."*
- **Opponent Prep:** *"Prep me for my next game against `<username>` on Chess.com/Lichess and build a sparring study."*
- **Leak Review:** *"Inspect my Chessir mistakes and recent games, group the mistakes I keep making, and queue 5 drills."*
- **Creator Brief:** *"Turn this game/opening into an annotated Lichess PGN, 4 peer-stat talking points, and a `/try` viewer drill."*
- **Coach Homework:** *"Build a 4-position tactical & opening homework pack with a printable worksheet and `/try` links."*
