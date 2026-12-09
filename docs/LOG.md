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

## ESP32 version
- MicroPython firmware serving the same page and API; captive-portal Wi-Fi setup, mDNS `tvremote.local`, watchdog, BOOT-button reset.
- Plain ws :8001 confirmed on the 2016 TV (no TLS needed); wss :8002 kept as fallback.
- Bug: board stopped answering after a few requests. Cause: MicroPython `Stream.close()` frees nothing and cancelled `open_connection` leaks its socket; the subnet scan exhausted ~10 sockets. Fixed with `net.py`. Proof on the real board: 10 presses against a dead IP fail cleanly (3.5 s each) and the page still loads; scan finds the TV and 30 presses succeed after it.
- Portal fixes from real use: typed SSID with suggestions (scan was empty after a failed join), show-password, failed-join notice.

## Status LED, debug panel, TV USB power
- GPIO2 LED: slow blink Wi-Fi, fast blink setup, steady ready (off after 1 min idle), flicker per key, 3 blinks on TV error. `wifi.connect` became async so the LED blinks while joining.
- `?` button on the page opens a live debug panel (`/api/debug`) on both hosts: phone round trip, server-to-TV time, link, health, last 20 events.
- Powering from the TV's USB: the board loses power in standby, so `config.save` is now temp-file + rename. Proof on the board: rename over an existing file works on its LittleFS, no temp file left.
