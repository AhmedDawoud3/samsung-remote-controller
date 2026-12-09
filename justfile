set windows-shell := ["pwsh", "-NoLogo", "-Command"]

default:
    @just --list

install:
    npm ci

run:
    node src/main.js

test:
    npm test

# Everything CI runs.
check: lint test esp-test

lint:
    node --check src/main.js
    node --check src/app.js
    node --check src/tv.js
    node --check src/locate.js
    node --check src/ssdp.js
    node --check src/tray.js
    node --check src/state.js
    node --check src/keys.js

# ESP32 firmware: host-side tests, plus compile-check of the hardware-only files.
esp-test:
    python -m unittest discover -s esp32/tests
    python -m py_compile esp32/wifi.py esp32/main.py esp32/deploy.py

# Copy firmware and phone page to the board (MicroPython already flashed): just esp-flash COM5
esp-flash port="COM5":
    python esp32/deploy.py {{port}}
