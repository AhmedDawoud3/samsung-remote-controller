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

  async function connection() {
    if (ws?.readyState === WebSocket.OPEN) return ws;
    const found = await locate();
    if (!found) throw new Error('TV not found (is it on?)');
    const state = store.get();
    const next = await open(found.ip, state.token, (token) => store.set({ token }));
    store.set({ ip: found.ip });
    next.on('close', () => { if (ws === next) ws = null; });
    ws = next;
    return ws;
  }

  return {
    async sendKey(key) {
      const socket = await connection();
      socket.send(keyMessage(key));
    },
    async sendText(text) {
      const socket = await connection();
      socket.send(textMessage(text));
    },
    isConnected: () => ws?.readyState === WebSocket.OPEN,
  };
}
