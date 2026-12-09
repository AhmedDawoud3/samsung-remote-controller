set windows-shell := ["pwsh", "-NoLogo", "-Command"]

default:
    @just --list

install:
    npm ci

start:
    npm start

test:
    npm test

# Syntax-check every source file, then run tests. CI runs this.
check:
    node --check src/main.js
    node --check src/app.js
    node --check src/tv.js
    node --check src/locate.js
    node --check src/ssdp.js
    node --check src/tray.js
    node --check src/state.js
    node --check src/keys.js
    npm test
