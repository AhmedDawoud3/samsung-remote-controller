import { readFile } from 'node:fs/promises';
import { KEYS } from './keys.js';

const STATIC = {
  '/': ['index.html', 'text/html; charset=utf-8'],
  '/manifest.webmanifest': ['manifest.webmanifest', 'application/manifest+json'],
  '/icon-192.png': ['icon-192.png', 'image/png'],
  '/icon-512.png': ['icon-512.png', 'image/png'],
  '/apple-touch-icon.png': ['apple-touch-icon.png', 'image/png'],
};

function reply(res, status, body) {
  res.writeHead(status, { 'content-type': 'application/json' });
  res.end(JSON.stringify(body));
}

const MAX_TEXT = 200;

async function readJson(req) {
  let raw = '';
  for await (const chunk of req) {
    raw += chunk;
    if (raw.length > 2000) throw new Error('body too large');
  }
  return JSON.parse(raw || '{}');
}

async function run(res, action) {
  try {
    await action();
    reply(res, 200, { ok: true });
  } catch (err) {
    reply(res, 502, { ok: false, error: err.message });
  }
}

/** Request handler. `tv` (sendKey, sendText, debug) and `quit` are injected so tests need no network. */
export function createApp({ tv, quit }) {
  return async (req, res) => {
    const { pathname } = new URL(req.url, 'http://x');
    const asset = req.method === 'GET' && STATIC[pathname];
    if (asset) {
      res.writeHead(200, { 'content-type': asset[1] });
      return res.end(await readFile(new URL(`../public/${asset[0]}`, import.meta.url)));
    }
    if (req.method === 'GET' && pathname === '/api/info') return reply(res, 200, { quit: true });
    if (req.method === 'GET' && pathname === '/api/debug') return reply(res, 200, tv.debug());
    if (req.method !== 'POST') return reply(res, 404, { ok: false, error: 'not found' });
    if (pathname === '/api/quit') {
      reply(res, 200, { ok: true });
      return setTimeout(quit, 100);
    }
    if (pathname === '/api/text') {
      const { text } = await readJson(req).catch(() => ({}));
      if (typeof text !== 'string' || !text || text.length > MAX_TEXT) {
        return reply(res, 400, { ok: false, error: `text must be 1-${MAX_TEXT} characters` });
      }
      return run(res, () => tv.sendText(text));
    }
    const key = /^\/api\/key\/(\w+)$/.exec(pathname)?.[1];
    if (key && KEYS.has(key)) return run(res, () => tv.sendKey(key));
    return reply(res, 404, { ok: false, error: 'unknown key' });
  };
}
