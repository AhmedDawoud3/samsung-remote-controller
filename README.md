# Samsung Remote Controller

Use your phone as a remote for a Samsung smart TV. A tiny Node server runs on any always-on PC on your home network, serves a remote-control web page, and relays button presses to the TV over its LAN WebSocket API. No cloud, no account, no phone app to install.

Built for the day the physical remote dies.

## Features
- Classic remote: power, volume, mute, channels, d-pad, OK, back, home, menu, source, number pad, media keys.
- Hold to repeat on volume, channel and arrows.
- Finds the TV by itself (remembered IP, then SSDP, then a /24 scan).
- Add it to your phone's home screen and it opens full-screen like an app.
- Windows: tray icon with Quit, and a script to start it at login. Stop it from the phone too.
- One runtime dependency (`ws`).

## Requirements
- Node.js 20.12 or newer, on a PC on the same network as the TV and phone.
- A Samsung Tizen TV with network control enabled. Tested on a 2016 K-series model only. Other Tizen models should work. Newer ones may need token pairing, which is handled but untested.

## Run
```
npm ci
npm start   # or: just run
```
Open the printed URL (for example `http://192.168.1.20:8080`) on your phone. The first key press may show an **Allow** prompt on the TV. Accept it once.

Set `PORT` in the environment or a `.env` file (see `.env.example`).

## Add to home screen
- iOS Safari: Share, then Add to Home Screen. It opens full-screen.
- Android Chrome: menu, then Add to Home screen. Over plain HTTP, Chrome adds a shortcut and may keep the browser bar. A full install needs HTTPS, which this project does not set up.

## Start at login (Windows)
```
powershell -ExecutionPolicy Bypass -File scripts\install-startup.ps1
```
It drops a hidden launcher in your Startup folder. Run it from an admin PowerShell to also open the firewall port (private networks). Otherwise allow `node.exe` when Windows asks, or add an inbound TCP rule for your port.

Stop the server from the tray icon (Quit) or the **Stop remote server** button on the phone page.

## Security
There is no login. Anyone on your network who opens the page can control the TV. Run it only on a network you trust and never expose the port to the internet.

## Power on
The Power key turns the TV on from standby when the TV keeps its network connection in standby. Wake-on-LAN was tried on the tested model and did not work, so it is not included.

## Develop
```
just install
just check   # syntax checks and tests
```

## License
MIT
