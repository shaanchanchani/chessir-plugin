import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';
import { packagePluginZip } from '../scripts/package-zip.mjs';
import { EXPECTED_SKILLS, validatePlugin } from '../scripts/validate-plugin.mjs';

const ROOT = resolve(fileURLToPath(new URL('../', import.meta.url)));

const SAMPLE_TOURNAMENT_PGN = `[Event "Chicago Fall Open"]
[Round "1"]
[White "Alice"]
[Black "Bob"]
[Result "1-0"]
[ECO "B01"]
[Termination "Normal"]

1. e4 {[%clk 0:05:00]} d5 {[%clk 0:05:00]} 2. exd5 Qxd5 3. Nc3 Qa5 4. d4 Nf6 5. Nf3 Nc6 6. Bb5 Bg4 7. h3 Bh5 8. g4 Bg6 9. Ne5 1-0

[Event "Chicago Fall Open"]
[Round "2"]
[White "Carol"]
[Black "Alice"]
[Result "1-0"]
[ECO "C50"]
[Termination "Time forfeit"]

1. e4 {[%clk 0:03:00]} e5 {[%clk 0:02:58]} 2. Nf3 Nc6 3. Bc4 Bc5 4. d3 Nf6 5. Nc3 d6 6. Bg5 h6 7. Bh4 g5 8. Bg3 {[%clk 0:00:12]} a6 9. h4 g4 10. Nh2 {[%clk 0:00:08]} 1-0

[Event "Chicago Fall Open"]
[Round "3"]
[White "Alice"]
[Black "Dave"]
[Result "1/2-1/2"]
[ECO "D00"]
[Termination "Agreement"]

1. d4 d5 2. Bf4 Nf6 3. e3 c5 4. c3 Nc6 5. Nd2 e6 6. Ngf3 Bd6 7. Bg3 O-O 1/2-1/2

[Event "Chicago Fall Open"]
[Round "4"]
[White "Eve"]
[Black "Alice"]
[Result "1-0"]
[ECO "C50"]
[Termination "Normal"]

1. e4 {[%clk 0:03:00]} e5 {[%clk 0:02:50]} 2. Nf3 Nc6 3. Bc4 Bc5 4. c3 Nf6 5. d4 exd4 6. cxd4 Bb4+ 7. Bd2 Bxd2+ 8. Nbxd2 d5 9. exd5 Nxd5 10. Qb3 Na5 11. Qa4+ Nc6 {[%clk 0:00:15]} 12. O-O 1-0
`;

test('validatePlugin passes cleanly with 13 skills and 5 Python scripts', () => {
  const res = validatePlugin(ROOT);
  assert.equal(res.ok, true, res.errors.join('\n'));
  assert.equal(res.skillCount, 13);
  assert.equal(res.pythonCount, 5);
});

test('packagePluginZip generates valid dist/chessir.zip with all skills and manifests', () => {
  const dir = mkdtempSync(join(tmpdir(), 'chessir-zip-'));
  try {
    const outZip = join(dir, 'chessir.zip');
    const pkg = packagePluginZip(ROOT, outZip);
    assert.ok(pkg.bytes > 5000);
    const listing = execFileSync('unzip', ['-Z1', outZip], { encoding: 'utf8' });
    assert.ok(listing.includes('.claude-plugin/plugin.json'));
    assert.ok(listing.includes('.claude-plugin/marketplace.json'));
    assert.ok(listing.includes('.mcp.json'));
    for (const skill of EXPECTED_SKILLS) {
      assert.ok(listing.includes(`skills/${skill}/SKILL.md`), `Missing ${skill} in zip`);
    }
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test('pgn_scout.py aggregates White/Black openings and weak lines', () => {
  const dir = mkdtempSync(join(tmpdir(), 'chessir-scout-'));
  try {
    const pgnPath = join(dir, 'games.pgn');
    writeFileSync(pgnPath, SAMPLE_TOURNAMENT_PGN, 'utf8');
    const raw = execFileSync(
      'python3',
      [
        join(ROOT, 'skills/chessir-opponent-prep/scripts/pgn_scout.py'),
        '--pgn', pgnPath,
        '--player', 'Alice',
        '--max-ply', '6',
        '--json',
      ],
      { encoding: 'utf8' },
    );
    const report = JSON.parse(raw);
    assert.equal(report.player, 'Alice');
    assert.equal(report.matchedGames, 4);
    assert.equal(report.white.games, 2);
    assert.equal(report.white.scorePct, 75.0);
    assert.equal(report.black.games, 2);
    assert.equal(report.black.scorePct, 0.0);
    assert.equal(report.black.topLines[0].eco, 'C50');
    assert.equal(report.black.weakestLines.length, 1);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test('pgn_patterns.py detects short losses, clock trouble, and recurring weak openings', () => {
  const dir = mkdtempSync(join(tmpdir(), 'chessir-patterns-'));
  try {
    const pgnPath = join(dir, 'games.pgn');
    writeFileSync(pgnPath, SAMPLE_TOURNAMENT_PGN, 'utf8');
    const raw = execFileSync(
      'python3',
      [
        join(ROOT, 'skills/chessir-patterns/scripts/pgn_patterns.py'),
        '--pgn', pgnPath,
        '--player', 'Alice',
        '--json',
      ],
      { encoding: 'utf8' },
    );
    const data = JSON.parse(raw);
    assert.equal(data.totals.games, 4);
    assert.equal(data.totals.losses, 2);
    assert.equal(data.shortLossCount, 2);
    assert.equal(data.clockTroubleLossCount, 1);
    assert.equal(data.recurringWeakOpenings[0].color, 'black');
    assert.equal(data.recurringWeakOpenings[0].scorePct, 0.0);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test('tournament_summary.py computes round-by-round scores and color splits', () => {
  const dir = mkdtempSync(join(tmpdir(), 'chessir-tourney-'));
  try {
    const pgnPath = join(dir, 'event.pgn');
    writeFileSync(pgnPath, SAMPLE_TOURNAMENT_PGN, 'utf8');
    const raw = execFileSync(
      'python3',
      [
        join(ROOT, 'skills/chessir-tournament-review/scripts/tournament_summary.py'),
        '--pgn', pgnPath,
        '--player', 'Alice',
        '--json',
      ],
      { encoding: 'utf8' },
    );
    const summary = JSON.parse(raw);
    assert.equal(summary.totals.games, 4);
    assert.equal(summary.totals.points, 1.5);
    assert.equal(summary.splits.white.points, 1.5);
    assert.equal(summary.splits.black.points, 0.0);
    assert.equal(summary.rounds.length, 4);
    assert.equal(summary.rounds[0].round, '1');
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test('render_worksheet.py builds XSS-safe printable HTML with SVG boards and Answer Key page break', () => {
  const dir = mkdtempSync(join(tmpdir(), 'chessir-hw-'));
  try {
    const specPath = join(dir, 'hw.json');
    const outPath = join(dir, 'worksheet.html');
    writeFileSync(specPath, JSON.stringify({
      title: 'Lesson <Homework> & Drills',
      student: 'Alex <script>alert(1)</script>',
      items: [
        {
          title: 'Scandinavian Strike',
          fen: 'r1b1kbnr/ppp1pppp/2n3q1/8/8/2N2N2/PPPPBPPP/R1BQK2R w KQkq - 0 1',
          color: 'white',
          prompt: 'Find the strongest developing move.',
          solution: '6. Nb5!',
          note: 'Threatens Nxc7+.',
          tryUrl: 'https://chessir.app/try?drill=demo123',
        },
      ],
    }), 'utf8');

    execFileSync(
      'python3',
      [
        join(ROOT, 'skills/chessir-homework/scripts/render_worksheet.py'),
        '--input', specPath,
        '--out', outPath,
      ],
      { stdio: 'pipe' },
    );
    const html = readFileSync(outPath, 'utf8');
    assert.ok(html.includes('<svg xmlns="http://www.w3.org/2000/svg"'));
    assert.ok(html.includes('break-before: page'));
    assert.ok(html.includes('6. Nb5!'));
    assert.ok(html.includes('https://chessir.app/try?drill=demo123'));
    assert.ok(html.includes('Made with Chessir'));
    assert.ok(!html.includes('<script>alert(1)</script>'));
    assert.ok(html.includes('&lt;script&gt;alert(1)&lt;/script&gt;'));
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});
