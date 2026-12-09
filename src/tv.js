import WebSocket from 'ws';

const NAME = Buffer.from('PhoneRemote').toString('base64');
const CONNECT_TIMEOUT_MS = 20000; // covers the on-screen "Allow" prompt

function socketUrl(ip, token) {
  const auth = token ? `&token=${token}` : '';
  return `wss://${ip}:8002/api/v2/channels/samsung.remote.control?name=${NAME}${auth}`;
}

function keyMessage(key) {
  return JSON.stringify({
    method: 'ms.remote.control',
    params: { Cmd: 'Click', DataOfCmd: key, Option: 'false', TypeOfRemote: 'SendRemoteKey' },
  });
}

function open(ip, token, onToken) {
  return new Promise((resolve, reject) => {
    const ws = new WebSocket(socketUrl(ip, token), { rejectUnauthorized: false });
    const timer = setTimeout(() => ws.terminate(), CONNECT_TIMEOUT_MS);
    ws.on('error', reject);
    ws.on('close', () => reject(new Error('TV closed the connection')));
    ws.on('message', (raw) => {
      const msg = JSON.parse(raw);
      if (msg.event === 'ms.channel.connect') {
        clearTimeout(timer);
        if (msg.data?.token) onToken(msg.data.token);
        ws.removeAllListeners('close');
        resolve(ws);
      } else if (msg.event === 'ms.channel.unauthorized') {
        reject(new Error('TV refused: accept the prompt on screen'));
      }
    });
  });
}

function textMessage(text) {
  return JSON.stringify({
    method: 'ms.remote.control',
    params: {
      Cmd: Buffer.from(text).toString('base64'),
      DataOfCmd: 'base64',
      Option: 'false',
      TypeOfRemote: 'SendInputString',
    },
  });
}

/** Lazy, reconnecting key sender. `locate()` -> { ip } | null; `store` persists the TV ip and pairing token. */
export function createTv({ locate, store }) {
  let ws = null;
  const started = Date.now();
  const events = [];
  const stats = { sent: 0, failed: 0, connects: 0, lastMs: null, totalMs: 0, lastError: null };

  function log(line) {
    console.log(line);
    events.push([Math.round((Date.now() - started) / 1000), line]);
    if (events.length > 20) events.shift();
  }

  async function timed(message) {
    const start = Date.now();
    try {
      (await connection()).send(message);
    } catch (err) {
      stats.failed += 1;
      stats.lastError = err.message;
      log(`TV: send failed: ${err.message}`);
      throw err;
    }
    stats.lastMs = Date.now() - start;
    stats.sent += 1;
    stats.totalMs += stats.lastMs;
  }

  async function connection() {
    if (ws?.readyState === WebSocket.OPEN) return ws;
    const found = await locate();
    if (!found) throw new Error('TV not found (is it on?)');
    const state = store.get();
    log(`TV: connecting to ${found.ip}:8002`);
    const next = await open(found.ip, state.token, (token) => store.set({ token }));
    store.set({ ip: found.ip });
    next.on('close', () => {
      if (ws === next) ws = null;
      log('TV: closed the connection');
    });
    stats.connects += 1;
    ws = next;
    return ws;
  }

  return {
    sendKey: (key) => timed(keyMessage(key)),
    sendText: (text) => timed(textMessage(text)),
    isConnected: () => ws?.readyState === WebSocket.OPEN,
    debug: () => ({
      tv: {
        ip: store.get().ip ?? null, port: 8002, connected: ws?.readyState === WebSocket.OPEN,
        connects: stats.connects, sent: stats.sent, failed: stats.failed, last_ms: stats.lastMs,
        avg_ms: stats.sent ? Math.round(stats.totalMs / stats.sent) : null, last_error: stats.lastError,
      },
      host: {
        uptime_s: Math.round(process.uptime()), memory_mb: Math.round(process.memoryUsage().rss / 2 ** 20),
        node: process.version, platform: process.platform,
      },
      log: events,
    }),
  };
}
