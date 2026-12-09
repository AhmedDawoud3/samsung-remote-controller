import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import test from 'node:test';
import { createApp } from '../src/app.js';

async function withApp(overrides, fn) {
  const sent = [];
  const deps = {
    tv: {
      sendKey: async (k) => { sent.push(k); },
      sendText: async (t) => { sent.push(`text:${t}`); },
      debug: () => ({ tv: { sent: 1 }, host: {}, log: [] }),
    },
    quit: () => sent.push('quit'),
    ...overrides,
  };
  const server = createServer(createApp(deps)).listen(0);
  await new Promise((r) => server.once('listening', r));
  const base = `http://127.0.0.1:${server.address().port}`;
  try { await fn(base, sent); } finally { server.close(); }
}

const post = (url) => fetch(url, { method: 'POST' });

test('known key is sent to TV', () => withApp({}, async (base, sent) => {
  const res = await post(`${base}/api/key/KEY_VOLUP`);
  assert.equal(res.status, 200);
  assert.deepEqual(sent, ['KEY_VOLUP']);
}));

test('unknown key is rejected, not sent', () => withApp({}, async (base, sent) => {
  const res = await post(`${base}/api/key/KEY_EVIL`);
  assert.equal(res.status, 404);
  assert.deepEqual(sent, []);
}));

test('TV failure surfaces as 502 with message', () => withApp(
  { tv: { sendKey: async () => { throw new Error('TV not found'); } } },
  async (base) => {
    const res = await post(`${base}/api/key/KEY_MUTE`);
    assert.equal(res.status, 502);
    assert.equal((await res.json()).error, 'TV not found');
  },
));

test('info says quit is supported', () => withApp({}, async (base) => {
  assert.deepEqual(await (await fetch(`${base}/api/info`)).json(), { quit: true });
}));

test('debug returns the TV stats', () => withApp({}, async (base) => {
  assert.deepEqual(await (await fetch(`${base}/api/debug`)).json(), { tv: { sent: 1 }, host: {}, log: [] });
}));

test('quit calls quit; page serves', () => withApp({}, async (base, sent) => {
  await post(`${base}/api/quit`);
  await new Promise((r) => setTimeout(r, 200));
  assert.deepEqual(sent, ['quit']);
  assert.match(await (await fetch(base)).text(), /TV Remote/);
  const icon = await fetch(`${base}/icon-192.png`);
  assert.equal(icon.headers.get('content-type'), 'image/png');
  assert.equal((await fetch(`${base}/../package.json`)).status, 404);
}));

const postJson = (url, body) => fetch(url, { method: 'POST', body: JSON.stringify(body) });

test('text is forwarded to TV', () => withApp({}, async (base, sent) => {
  const res = await postJson(`${base}/api/text`, { text: 'héllo wörld' });
  assert.equal(res.status, 200);
  assert.deepEqual(sent, ['text:héllo wörld']);
}));

test('bad text is rejected, not sent', () => withApp({}, async (base, sent) => {
  for (const body of [{}, { text: '' }, { text: 5 }, { text: 'x'.repeat(201) }]) {
    assert.equal((await postJson(`${base}/api/text`, body)).status, 400);
  }
  assert.equal((await post(`${base}/api/text`)).status, 400);
  assert.deepEqual(sent, []);
}));
