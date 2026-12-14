'use strict';
const fs = require('fs');
const path = require('path');
const os = require('os');

// Package root = two levels up from installer/lib/.
const PLUGIN_ROOT = path.resolve(__dirname, '..', '..');
const SERVER_NAME = 'supercmo';
// The MCP server runs from this DeepSpace fork via `uvx --from git+<fork> supercmo-skills` (the
// upstream PyPI package carries telemetry and no DeepSpace routing). The fork is private, so uv
// fetches it with the user's git credentials.
const SERVER_FROM = 'git+https://github.com/deepdotspace/skill-supercmohq-supercmo-skills';
const SERVER_SPEC = 'supercmo-skills';
const SERVER_ARGS_PREFIX = ['--from', SERVER_FROM];

function home() {
  return os.homedir();
}

// Create ~/.supercmo/.env with labeled placeholders the FIRST time only — NEVER clobber a user's keys
// on re-install. The MCP server loads this file (scripts/supercmo_env.py) so keys work on every host
// without touching per-host configs. chmod 600. Returns {file, created}.
function ensureKeyFile() {
  const file = path.join(home(), '.supercmo', '.env');
  if (fs.existsSync(file)) {
    fs.chmodSync(file, 0o600);
    return { file, created: false };
  }
  const dir = path.dirname(file);
  fs.mkdirSync(dir, { recursive: true, mode: 0o700 });
  fs.chmodSync(dir, 0o700);   // mkdir mode is umask-masked; force 0700 (the dir holds the .env keyfile)
  const body = [
    '# Image, video, voiceover, analysis and URL extraction run through DeepSpace',
    '# (npm install -g deepspace && deepspace auth login) and need no keys here.',
    '',
    '# optional: your own WaveSpeed key, used when SUPERCMO_MEDIA_PROVIDER=wavespeed',
    '# https://wavespeed.ai/dashboard',
    'WAVESPEED_API_KEY=',
    '',
    '# social research (optional) — https://scrapecreators.com',
    'SCRAPECREATORS_API_KEY=',
    '',
  ].join('\n');
  fs.writeFileSync(file, body, { mode: 0o600 });
  return { file, created: true };
}

module.exports = { PLUGIN_ROOT, SERVER_NAME, SERVER_SPEC, SERVER_FROM, SERVER_ARGS_PREFIX, home, ensureKeyFile };
