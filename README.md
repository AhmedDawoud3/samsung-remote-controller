<div align="center">

# Samsung Remote Controller

**Use your phone as a remote for a Samsung smart TV.**
A tiny Node server on any PC in your home serves the remote and relays button presses to the TV. No cloud, no account, no app store.

[![CI](https://github.com/AhmedDawoud3/samsung-remote-controller/actions/workflows/ci.yml/badge.svg)](https://github.com/AhmedDawoud3/samsung-remote-controller/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Node](https://img.shields.io/badge/node-%E2%89%A520.12-339933)

<img src="docs/screenshot.png" alt="The remote on a phone" width="260"> &nbsp; <img src="docs/screenshot-typing.png" alt="Typing into the TV" width="260">

</div>

Built for the day the physical remote dies.

Two ways to run it:
- **PC version** (Node): runs on any always-on PC. Windows gets a tray icon and start-at-login.
- **ESP32 version** (MicroPython): a bare ESP32 board on a USB charger. No PC needed. See [ESP32 version](#esp32-version-no-pc).

## Features
- Full remote: power, volume, mute, channels, d-pad, OK, back, home, menu, source, number pad, media keys.
- Hold to repeat on volume, channel and arrows.
- **Type on your phone's keyboard** into TV search boxes (experimental, see below).
- Finds the TV by itself: remembered IP, then SSDP, then a subnet scan.
- Add it to the home screen and it opens full-screen like an app.
- Windows extras: tray icon with Quit, and a script that starts it at login. You can also stop it from the phone.
- One runtime dependency ([`ws`](https://github.com/websockets/ws)).

## How it works
```
phone browser  --HTTP-->  Node server (your PC)  --wss :8002-->  Samsung TV
   (this page)             serves page, relays keys             (Tizen remote API)
```

## Requirements
- Node.js 20.12 or newer on a PC that shares a network with the TV and your phone.
- A Samsung Tizen TV (2016 or newer) with network remote control allowed.
- Tested on one 2016 K-series TV only. Newer models need token pairing; that is handled but untested.

## Quick start
```
git clone https://github.com/AhmedDawoud3/samsung-remote-controller.git
cd samsung-remote-controller
npm ci
npm start        # or: just run
```
Open the printed URL (for example `http://192.168.1.20:8080`) on your phone. The first key press can show an **Allow** prompt on the TV. Accept it once.

Configuration is optional. Copy `.env.example` to `.env` to change `PORT`.

## Add to home screen
- **iOS Safari:** Share, then Add to Home Screen. Opens full-screen.
- **Android Chrome:** menu, then Add to Home screen. Over plain HTTP, Chrome adds a shortcut and may keep the browser bar. A true install needs HTTPS, which this project does not set up.

## Start at login (Windows)
```
powershell -ExecutionPolicy Bypass -File scripts\install-startup.ps1
```
This puts a hidden launcher in your Startup folder. Run it from an admin PowerShell to also open the firewall port on private networks. Otherwise allow `node.exe` when Windows asks, or add an inbound TCP rule for your port.

Stop the server from the tray icon (Quit) or the **Stop remote server** button on the page.

On Linux or macOS, run `npm start` under systemd or launchd. The tray icon is Windows-only; everything else works.

## ESP32 version (no PC)
A plain ESP32 dev board (classic ESP32, 4 MB flash) does the whole job on about 1 W. Tested on an ESP32-D0WD-V3 DevKit with MicroPython 1.29.

**Flash it once** (from any PC with Python, board on USB; replace `COM5` with your port, e.g. `/dev/ttyUSB0`):
```
pip install esptool mpremote
# download ESP32_GENERIC firmware from https://micropython.org/download/ESP32_GENERIC/
python -m esptool --port COM5 erase-flash
python -m esptool --port COM5 --baud 460800 write-flash 0x1000 ESP32_GENERIC-<version>.bin
python esp32/deploy.py COM5      # or: just esp-flash COM5
```
**Set it up:** on your phone, join the Wi-Fi **TV-Remote-Setup**, pick your network and enter its password (2.4 GHz only). The board restarts and joins your network. Then open **http://tvremote.local** (iPhone, PC and Mac resolve `.local`; on Android use the board's IP from your router).

- The TV is found automatically. If not, enter its IP in the setup page.
- Hold the **BOOT** button while plugging in (3 s) to forget the Wi-Fi and get the setup network back.
- Power: the TV's USB port is fine if your TV's own remote or power button turns it on. Most TVs cut USB power in standby, so the board boots about 10 s after the TV comes on, and it can't turn the TV on. A USB charger keeps it always ready. Config writes are atomic, so a power cut never corrupts the saved Wi-Fi.
- Blue LED: slow blink = joining Wi-Fi, fast blink = setup mode, steady = ready (goes dark after 1 min idle, wakes on the next key), quick flicker = key sent, 3 blinks = the TV did not answer.
- A watchdog reboots it if it hangs or loses Wi-Fi for 5 minutes.

## Debug panel

Tap the small **?** at the bottom of the remote. It shows round-trip time from the phone, server-to-TV time, the TV link (IP, port, connects, last error), host health (uptime, memory, Wi-Fi signal and reset reason on the ESP32) and the last 20 events. It refreshes every 2 s while open. Same panel on both hosts (`GET /api/debug`).

## Typing into the TV
Tap **Type**, enter text, press send. It uses the TV's text-input message, so it only works while a text field is focused on the TV (a search box, for example). This is experimental: support differs between Samsung models.

## Security
There is no login. Anyone on your network who opens the page can control the TV. Use it only on a network you trust and never expose the port to the internet.

## Troubleshooting
- **"TV not found (is it on?)"**: the TV is fully off or on another subnet. Turn it on and try again.
- **Nothing happens on the first press**: look at the TV for the Allow prompt.
- **Page won't open from the phone**: the PC firewall is blocking the port; see the Windows section above.
- **The TV won't turn on from the phone**: the Power key only wakes TVs that keep their network on in standby. Wake-on-LAN was tried on the test TV and did not work, so it is not included.

## Develop
```
just install
just check       # lint + Node tests + ESP32 host tests
just esp-flash COM5
```
Rules for contributors and coding agents are in [AGENTS.md](AGENTS.md).

## Credits
Icons by [Lucide](https://lucide.dev) (ISC), see [THIRD_PARTY.md](THIRD_PARTY.md).

## License
[MIT](LICENSE)
