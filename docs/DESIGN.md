# Design

Goal: replace a dead physical remote. Phone opens `http://<pc>:8080`, taps keys; the PC sends them to the TV over its LAN WebSocket API.

Decisions
- PC relay: the always-on PC hosts the page and tray control; phones need no app.
- Node + `ws`: only runtime dep. Tray via PowerShell to avoid a native tray package.
- Discovery chain (cached IP, SSDP, /24 scan): SSDP alone failed on a multi-NIC dev PC.
- 2016 models return no pairing token; first connect may need an on-screen Allow.
- No Wake-on-LAN: it failed on the tested Wi-Fi model; the Power key already wakes the TV from standby.
- Home-screen app = manifest + iOS meta, no service worker, no HTTPS (Android install needs HTTPS; skipped to avoid certificate setup).
- Hold-to-repeat: each press owns its timers behind an `active` flag; one hold at a time; no overlapping requests.
- Stop: tray Quit, or the Stop button in the phone UI.
- Start: hidden VBS in the user's Startup folder.
