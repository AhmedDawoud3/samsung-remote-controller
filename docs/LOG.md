# Log

## Bootstrap
Built server, phone UI, tray, startup installer. Proved: `just check` green; real TV accepted a key.

## Hold-to-repeat bug, home-screen app, open-source prep
- Bug: a quick tap then a hold left a repeat timer running forever (late response from the first press overwrote the shared timer handles). Reproduced in an emulated browser with delayed responses: 12 stray keys after release. Fixed with per-press `active` guard; 0 stray keys, normal hold still repeats.
- Removed Wake-on-LAN (did not work; Power key wakes the TV).
- Added manifest, icons, iOS tags, `.env` support, README, MIT license.

## Text input, icons, iOS long-press, README polish
- Added `/api/text` (SendInputString) and a Type box. Unit-tested; not yet proven on the real TV (needs a focused text field).
- iOS selected text on long-press: Safari needs `-webkit-user-select` and `-webkit-touch-callout`; added both plus a `selectstart` block outside the input.
- Replaced text glyphs with Lucide icons (inline sprite), round d-pad, screenshots, badges, troubleshooting.
