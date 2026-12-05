#!/usr/bin/env node
import { execFileSync } from 'node:child_process';
import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs';
import { extname, join, relative, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = resolve(fileURLToPath(new URL('../', import.meta.url)));

export const EXPECTED_SKILLS = Object.freeze([
  'chessir-repertoire',
  'chessir-opening-drill',
  'chessir-position',
  'chessir-trap-finder',
  'chessir-game-review',
  'chessir-opponent-prep',
  'chessir-patterns',
  'chessir-parent-recap',
  'chessir-coach-lesson',
  'chessir-coach-monitor',
  'chessir-homework',
  'chessir-creator-video',
  'chessir-tournament-review',
]);

const REQUIRED_FILES = [
  '.claude-plugin/plugin.json',
  '.claude-plugin/marketplace.json',
  '.mcp.json',
  'LICENSE',
  'README.md',
  'CHANGELOG.md',
  'package.json',
  'docs/llms.txt',
  'docs/setup.md',
  'docs/use-cases.json',
];

const FORBIDDEN_PATTERNS = [
  { label: 'legacy chessir.ski domain', regex: /chessir\.ski/i },
  { label: 'cloudflare access domain', regex: /cloudflareaccess\.com/i },
  { label: 'legacy access subdomain', regex: /sparkling-snow/i },
  { label: 'google client secret prefix', regex: /GOCSPX-/ },
  { label: 'private GTM reference (pleometric)', regex: /pleometric/i },
  { label: 'private brand anthem reference', regex: /chief\s+keef|\bsosa\b/i },
  { label: 'private logo placement tactic', regex: /stake\.com/i },
  { label: 'private emote reference', regex: /future\s+\$200k/i },
  { label: 'internal cloudflare account ID', regex: /bec2eb50426b23f3995d86be3a2d7256/i },
];

const TEXT_EXTENSIONS = new Set(['.json', '.md', '.txt', '.py', '.mjs', '.js', '.html', '.css']);

function walkFiles(dir, out = []) {
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    if (entry.name === '.git' || entry.name === 'dist' || entry.name === 'node_modules' || entry.name === '__pycache__') {
      continue;
    }
    const full = join(dir, entry.name);
    if (entry.isDirectory()) walkFiles(full, out);
    else if (entry.isFile()) out.push(full);
  }
  return out;
}

function parseFrontmatter(text) {
  const match = text.match(/^---\r?\n([\s\S]*?)\r?\n---\r?\n/);
  if (!match) return null;
  const meta = {};
  for (const rawLine of match[1].split(/\r?\n/)) {
    const idx = rawLine.indexOf(':');
    if (idx === -1) continue;
    const key = rawLine.slice(0, idx).trim();
    const val = rawLine.slice(idx + 1).trim().replace(/^["']|["']$/g, '');
    if (key) meta[key] = val;
  }
  return meta;
}

export function validatePlugin(rootDir = ROOT) {
  const errors = [];

  for (const rel of REQUIRED_FILES) {
    if (!existsSync(join(rootDir, rel))) {
      errors.push(`Missing required file: ${rel}`);
    }
  }

  // Validate JSON manifests
  const readJson = (rel) => {
    const p = join(rootDir, rel);
    if (!existsSync(p)) return null;
    try {
      return JSON.parse(readFileSync(p, 'utf8'));
    } catch (err) {
      errors.push(`Invalid JSON in ${rel}: ${err.message}`);
      return null;
    }
  };

  const pluginJson = readJson('.claude-plugin/plugin.json');
  if (pluginJson) {
    if (pluginJson.name !== 'chessir') errors.push('plugin.json name must be "chessir"');
    if (pluginJson.license !== 'MIT') errors.push('plugin.json license must be "MIT"');
    if (pluginJson.homepage !== 'https://chessir.app/skills') errors.push('plugin.json homepage mismatch');
  }

  const marketplaceJson = readJson('.claude-plugin/marketplace.json');
  if (marketplaceJson) {
    const entry = marketplaceJson.plugins?.[0];
    if (!entry || entry.name !== 'chessir' || entry.source !== './') {
      errors.push('marketplace.json must register plugin "chessir" with source "./"');
    }
  }

  const mcpJson = readJson('.mcp.json');
  if (mcpJson) {
    const srv = mcpJson.mcpServers?.chessir;
    if (!srv || srv.type !== 'http' || srv.url !== 'https://chessir.app/mcp') {
      errors.push('.mcp.json must point chessir HTTP MCP server to https://chessir.app/mcp');
    }
  }

  const useCases = readJson('docs/use-cases.json');
  if (useCases) {
    if (!Array.isArray(useCases) || useCases.length !== 16) {
      errors.push(`docs/use-cases.json must contain 16 use cases (found ${Array.isArray(useCases) ? useCases.length : 'non-array'})`);
    } else {
      const personas = new Set();
      const goals = new Set();
      const slugs = new Set();
      for (const uc of useCases) {
        if (!uc.id || !uc.slug || !uc.title || !uc.skill || !uc.samplePrompt) {
          errors.push(`Incomplete use-case entry: ${JSON.stringify(uc)}`);
        }
        if (slugs.has(uc.slug)) errors.push(`Duplicate use-case slug: ${uc.slug}`);
        slugs.add(uc.slug);
        for (const p of uc.personas ?? []) personas.add(p);
        for (const g of uc.goals ?? []) goals.add(g);
        if (!EXPECTED_SKILLS.includes(uc.skill)) {
          errors.push(`Use case ${uc.id} references unknown skill "${uc.skill}"`);
        }
      }
      for (const reqPersona of ['player', 'coach', 'parent', 'creator']) {
        if (!personas.has(reqPersona)) errors.push(`Missing persona coverage in use-cases.json: ${reqPersona}`);
      }
      for (const reqGoal of ['understand', 'get_better', 'prepare', 'teach', 'create']) {
        if (!goals.has(reqGoal)) errors.push(`Missing goal coverage in use-cases.json: ${reqGoal}`);
      }
    }
  }

  // Validate 13 Skills
  const skillsDir = join(rootDir, 'skills');
  if (!existsSync(skillsDir)) {
    errors.push('Missing skills/ directory');
  } else {
    const actualDirs = readdirSync(skillsDir, { withFileTypes: true })
      .filter((d) => d.isDirectory())
      .map((d) => d.name)
      .sort();
    for (const expected of EXPECTED_SKILLS) {
      if (!actualDirs.includes(expected)) {
        errors.push(`Missing expected skill directory: skills/${expected}`);
      }
    }
    for (const dirName of actualDirs) {
      if (!EXPECTED_SKILLS.includes(dirName)) {
        errors.push(`Unexpected skill directory: skills/${dirName}`);
      }
      const skillMd = join(skillsDir, dirName, 'SKILL.md');
      if (!existsSync(skillMd)) {
        errors.push(`Missing SKILL.md in skills/${dirName}`);
        continue;
      }
      const text = readFileSync(skillMd, 'utf8');
      const fm = parseFrontmatter(text);
      if (!fm) {
        errors.push(`Missing YAML frontmatter in skills/${dirName}/SKILL.md`);
      } else {
        if (fm.name !== dirName) {
          errors.push(`Frontmatter name "${fm.name}" does not match folder "${dirName}"`);
        }
        if (!fm.description || fm.description.length < 30) {
          errors.push(`Frontmatter description too short in skills/${dirName}/SKILL.md`);
        }
      }
    }
  }

  // Scan files for forbidden strings and compile Python scripts
  const allFiles = walkFiles(rootDir);
  const pyFiles = [];
  for (const filePath of allFiles) {
    const rel = relative(rootDir, filePath);
    if (rel === 'scripts/validate-plugin.mjs') continue;
    const ext = extname(filePath);
    if (ext === '.py') pyFiles.push(filePath);
    if (TEXT_EXTENSIONS.has(ext) || filePath.endsWith('LICENSE')) {
      const info = statSync(filePath);
      if (info.size > 2 * 1024 * 1024) continue;
      const content = readFileSync(filePath, 'utf8');
      for (const rule of FORBIDDEN_PATTERNS) {
        if (rule.regex.test(content)) {
          errors.push(`Forbidden pattern (${rule.label}) found in ${rel}`);
        }
      }
    }
  }

  for (const pyFile of pyFiles) {
    try {
      execFileSync('python3', ['-m', 'py_compile', pyFile], { stdio: 'pipe' });
    } catch (err) {
      errors.push(`Python syntax compile failed for ${relative(rootDir, pyFile)}: ${err.stderr?.toString() || err.message}`);
    }
  }

  return {
    ok: errors.length === 0,
    errors,
    skillCount: EXPECTED_SKILLS.length,
    pythonCount: pyFiles.length,
    scannedFiles: allFiles.length,
  };
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const result = validatePlugin(ROOT);
  if (!result.ok) {
    console.error(`Plugin validation failed (${result.errors.length} error(s)):`);
    for (const err of result.errors) console.error(`  - ${err}`);
    process.exit(1);
  }
  console.log(
    `OK: ${result.skillCount} skills, ${result.pythonCount} Python helpers, ${result.scannedFiles} files scanned, 0 violations.`,
  );
}
