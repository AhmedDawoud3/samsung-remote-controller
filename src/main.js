import { createServer } from 'node:http';
import { networkInterfaces } from 'node:os';
import { fileURLToPath } from 'node:url';
import { createApp } from './app.js';
import { locateTv } from './locate.js';
import { loadState, saveState } from './state.js';
import { startTray } from './tray.js';
import { createTv } from './tv.js';

try { process.loadEnvFile(); } catch { /* .env is optional */ }

const PORT = Number(process.env.PORT ?? 8080);
const STATE_PATH = process.env.STATE_PATH
  ?? fileURLToPath(new URL('../data/state.json', import.meta.url));

let state = loadState(STATE_PATH);
const store = {
  get: () => state,
  set: (patch) => { state = { ...state, ...patch }; saveState(STATE_PATH, state); },
};

const tv = createTv({ locate: () => locateTv(state), store });
const server = createServer(createApp({ tv, quit: () => shutdown() }));
const PRIVATE_LAN = /^(192\.168|10|172\.(1[6-9]|2\d|3[01]))\./;
const lanIp = Object.values(networkInterfaces()).flat()
  .find((i) => i.family === 'IPv4' && PRIVATE_LAN.test(i.address))?.address ?? 'localhost';
const url = `http://${lanIp}:${PORT}`;

let stopTray = () => {};
function shutdown() {
  stopTray();
  server.close();
  process.exit(0);
}

server.listen(PORT, '0.0.0.0', () => {
  console.log(`TV remote on ${url}`);
  if (process.platform === 'win32' && !process.env.NO_TRAY) stopTray = startTray(url, shutdown);
});
process.on('SIGINT', shutdown);
