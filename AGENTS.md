# Samsung Remote Controller

Phone-browser remote for a Samsung Tizen TV (tested: 2016 K-series). Node server on an always-on PC serves one web page on the LAN and relays keys to the TV.

## Commands
- `just install` / `just check` (`lint` syntax checks + `test`, the gate) / `just run`
- `scripts/install-startup.ps1` registers start-at-login on Windows.

## Architecture (src/)
- `app.js` HTTP routes and a fixed static-asset table; deps injected (tv, quit) so tests need no network.
- `tv.js` lazy wss client to TV :8002 (`ws` dep, self-signed cert accepted).
- `locate.js` TV discovery: cached IP, SSDP (`ssdp.js`), then /24 scan.
- `tray.js` + `tray.ps1` Windows tray via PowerShell NotifyIcon (no dep).
- `keys.js` whitelist of allowed `KEY_*` names. Never forward arbitrary input to the TV.
- `public/index.html` phone UI; inline Lucide icon sprite (see THIRD_PARTY.md); hold-to-repeat guards every timer with a per-press `active` flag. Selection and callout are blocked with `-webkit-` prefixed CSS (iOS ignores the unprefixed property), except in the text box.
- `/api/text` forwards typed text (max 200 chars) as base64 `SendInputString`.
- State (TV ip, token) in `data/state.json`, gitignored. Optional `.env` (see `.env.example`).

## Rules
- Open on LAN, no auth by design (home network). Never expose beyond the LAN.
- Keep files under ~300 lines, functions small and flat. Add a dependency only if a few lines cannot do it.
- No secrets, IPs, MACs or passwords in the repo, docs, or commits. Real values live in `.env` or `data/`.
- Conventional Commits, Why/What/Proof body, no AI attribution lines.
