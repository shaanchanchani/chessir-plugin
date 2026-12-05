#!/usr/bin/env node
import { execFileSync } from 'node:child_process';
import { existsSync, mkdirSync, rmSync, statSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { validatePlugin } from './validate-plugin.mjs';

const ROOT = resolve(fileURLToPath(new URL('../', import.meta.url)));

export function packagePluginZip(rootDir = ROOT, outPath = join(rootDir, 'dist', 'chessir.zip')) {
  const validation = validatePlugin(rootDir);
  if (!validation.ok) {
    throw new Error(`Validation failed before packaging:\n${validation.errors.join('\n')}`);
  }

  const outDir = resolve(outPath, '..');
  mkdirSync(outDir, { recursive: true });
  if (existsSync(outPath)) rmSync(outPath);

  const includeItems = [
    '.claude-plugin',
    '.mcp.json',
    'README.md',
    'LICENSE',
    'CHANGELOG.md',
    'skills',
  ];

  execFileSync(
    'zip',
    [
      '-rq',
      outPath,
      ...includeItems,
      '-x',
      '*/__pycache__/*',
      '*.pyc',
      '*.DS_Store',
      '*/.DS_Store',
    ],
    { cwd: rootDir, stdio: 'pipe' },
  );

  const stats = statSync(outPath);
  return { outPath, bytes: stats.size };
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const res = packagePluginZip(ROOT);
  console.log(`Packaged ${res.outPath} (${res.bytes} bytes)`);
}
