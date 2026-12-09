# Samsung Remote Controller

Phone-browser remote for a Samsung Tizen TV (tested: 2016 K-series). Two hosts serve the same `public/` page and API: a Node server on an always-on PC, or MicroPython firmware on a bare ESP32 (`esp32/`).

## Commands
- `just install` / `just check` (`lint` + `test` + `esp-test`, the gate) / `just run`
- `scripts/install-startup.ps1` registers start-at-login on Windows.
- `just esp-test` (CPython host tests for firmware) / `just esp-flash COM5` (copy firmware + page to a board running MicroPython).

## Architecture (src/)
- `app.js` HTTP routes and a fixed static-asset table; deps injected (tv, quit) so tests need no network.
- `tv.js` lazy wss client to TV :8002 (`ws` dep, self-signed cert accepted).
- `locate.js` TV discovery: cached IP, SSDP (`ssdp.js`), then /24 scan.
- `tray.js` + `tray.ps1` Windows tray via PowerShell NotifyIcon (no dep).
- `keys.js` whitelist of allowed `KEY_*` names. Never forward arbitrary input to the TV.
- `public/index.html` phone UI; inline Lucide icon sprite (see THIRD_PARTY.md); hold-to-repeat guards every timer with a per-press `active` flag. Selection and callout are blocked with `-webkit-` prefixed CSS (iOS ignores the unprefixed property), except in the text box.
- `GET /api/debug` returns `{tv, host, log}` (latency, link, health, last 20 events) for the page's `?` panel; same shape on both hosts.
- `/api/text` forwards typed text (max 200 chars) as base64 `SendInputString`.
- State (TV ip, token) in `data/state.json`, gitignored. Optional `.env` (see `.env.example`).

## ESP32 firmware (esp32/)
- Same routes as `app.js`; `GET /api/info` returns `quit:false` so the page hides the Stop button.
- `samsung.py` plain ws :8001 first (no TLS), wss :8002 + token fallback; TV found by cached IP then /24 scan.
- `net.py`: never use bare `asyncio.open_connection` with timeouts or `writer.close()` alone. On MicroPython, `Stream.close()` does not free the socket and a cancelled connect leaks it; the board has ~10 sockets. Use `net.open_connection` / `net.close`.
- `led.py` drives the GPIO2 LED from one async task: `set_mode('wifi'|'setup'|'ready')`, `key_sent()`, `error()`.
- `config.save` writes a temp file then renames (TV USB power can cut mid-write).
- `keys.py` must equal `src/keys.js` (a test enforces it). Pure logic stays importable on CPython (no `machine`/`network` at module top) so `esp32/tests` runs in CI.
- Wi-Fi credentials and TV IP live only in the board's `config.json`, written by the setup portal.

## Rules
- Open on LAN, no auth by design (home network). Never expose beyond the LAN.
- Keep files under ~300 lines, functions small and flat. Add a dependency only if a few lines cannot do it.
- No secrets, IPs, MACs or passwords in the repo, docs, or commits. Real values live in `.env` or `data/`.
- Conventional Commits, Why/What/Proof body, no AI attribution lines.
