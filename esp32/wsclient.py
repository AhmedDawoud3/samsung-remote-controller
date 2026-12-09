"""Minimal RFC 6455 client: masked text frames out; text/ping/close frames in."""
import binascii
import os
import struct

import net

try:
    import asyncio
except ImportError:  # very old MicroPython
    import uasyncio as asyncio

TEXT, CLOSE, PING, PONG = 1, 8, 9, 10
MAX_FRAME = 8192


def handshake(host, path):
    key = binascii.b2a_base64(os.urandom(16)).strip().decode()
    return (
        'GET %s HTTP/1.1\r\nHost: %s\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n'
        'Sec-WebSocket-Key: %s\r\nSec-WebSocket-Version: 13\r\n\r\n' % (path, host, key)
    ).encode()


def encode(opcode, payload):
    n = len(payload)
    if n < 126:
        head = bytes([0x80 | opcode, 0x80 | n])
    elif n < 65536:
        head = bytes([0x80 | opcode, 0x80 | 126]) + struct.pack('>H', n)
    else:
        raise ValueError('frame too large')
    mask = os.urandom(4)
    return head + mask + bytes(b ^ mask[i & 3] for i, b in enumerate(payload))


async def read_frame(reader):
    """Returns (opcode, payload). Server frames are unmasked."""
    b0, b1 = await reader.readexactly(2)
    n = b1 & 0x7F
    if n == 126:
        n = struct.unpack('>H', await reader.readexactly(2))[0]
    elif n == 127:
        n = struct.unpack('>Q', await reader.readexactly(8))[0]
    if n > MAX_FRAME:
        raise ValueError('frame too large')
    payload = await reader.readexactly(n) if n else b''
    return b0 & 0x0F, payload


async def connect(host, port, path, tls=False, timeout=3):
    if tls:
        import ssl
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        ctx.verify_mode = ssl.CERT_NONE  # the TV's certificate is self-signed
        # ponytail: stock connect can leak a socket if cancelled; only reached when :8001 refuses.
        reader, writer = await asyncio.open_connection(host, port, ssl=ctx)
    else:
        reader, writer = await net.open_connection(host, port, timeout)
    try:
        writer.write(handshake(host, path))
        await writer.drain()
        if b' 101 ' not in await reader.readline():
            raise OSError('websocket upgrade refused')
        while await reader.readline() not in (b'\r\n', b''):
            pass
    except BaseException:
        net.close(writer)
        raise
    return reader, writer
