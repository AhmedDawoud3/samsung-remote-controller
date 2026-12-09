"""Tiny asyncio HTTP server: static page, key/text API. Same routes as the Node server."""
import json
import os

import asyncio
import led
import net
from keys import KEYS

WWW = 'www'
MAX_TEXT = 200
MAX_BODY = 2000
STATIC = {
    '/': ('index.html', 'text/html; charset=utf-8'),
    '/manifest.webmanifest': ('manifest.webmanifest', 'application/manifest+json'),
    '/icon-192.png': ('icon-192.png', 'image/png'),
    '/icon-512.png': ('icon-512.png', 'image/png'),
    '/apple-touch-icon.png': ('apple-touch-icon.png', 'image/png'),
}
REASONS = {200: 'OK', 400: 'Bad Request', 404: 'Not Found', 502: 'Bad Gateway'}
JSON = 'application/json'


async def read_request(reader):
    """Returns (method, path, body bytes)."""
    line = await asyncio.wait_for(reader.readline(), 10)
    method, path = line.decode().split(' ')[:2]
    length = 0
    while True:
        header = await reader.readline()
        if header in (b'\r\n', b''):
            break
        if header.lower().startswith(b'content-length:'):
            length = int(header.split(b':')[1])
    body = await reader.readexactly(length) if 0 < length <= MAX_BODY else b''
    return method, path.split('?')[0], body


def _json(status, **fields):
    return status, JSON, json.dumps(fields).encode(), None


async def _run(action):
    try:
        await action()
        led.key_sent()
        return _json(200, ok=True)
    except Exception as err:
        led.error()
        return _json(502, ok=False, error=str(err))


async def dispatch(method, path, body, tv):
    """Returns (status, content_type, body_bytes, file_name_or_None)."""
    if method == 'GET' and path in STATIC:
        name, ctype = STATIC[path]
        return 200, ctype, None, name
    if method == 'GET' and path == '/api/info':
        return _json(200, quit=False)
    if method == 'GET' and path == '/api/debug':
        return 200, JSON, json.dumps(tv.debug()).encode(), None
    if method != 'POST':
        return _json(404, ok=False, error='not found')
    if path == '/api/text':
        try:
            text = json.loads(body).get('text')
        except (ValueError, AttributeError):
            text = None
        if not isinstance(text, str) or not text or len(text) > MAX_TEXT:
            return _json(400, ok=False, error='text must be 1-%d characters' % MAX_TEXT)
        return await _run(lambda: tv.send_text(text))
    if path.startswith('/api/key/') and path[9:] in KEYS:
        return await _run(lambda: tv.send_key(path[9:]))
    return _json(404, ok=False, error='unknown key')


async def send(writer, status, ctype, body, file_name):
    size = os.stat(WWW + '/' + file_name)[6] if file_name else len(body)
    writer.write(('HTTP/1.1 %d %s\r\nContent-Type: %s\r\nContent-Length: %d\r\nConnection: close\r\n\r\n'
                  % (status, REASONS.get(status, ''), ctype, size)).encode())
    if file_name:
        with open(WWW + '/' + file_name, 'rb') as f:
            while True:
                chunk = f.read(1024)
                if not chunk:
                    break
                writer.write(chunk)
                await writer.drain()
    else:
        writer.write(body)
    await writer.drain()


def server(tv):
    async def handle(reader, writer):
        try:
            method, path, body = await read_request(reader)
            await send(writer, *await dispatch(method, path, body, tv))
        except Exception as err:  # a bad client must never take the server down
            print('http error:', err)
        finally:
            net.close(writer)
    return handle
