"""Socket helpers MicroPython's asyncio lacks.

The board has ~10 sockets, so nothing may leak:
- MicroPython's Stream.close() is a no-op (only wait_closed() frees the socket).
- A cancelled or timed-out asyncio.open_connection() never closes its socket.
"""
import errno
import select
import socket
import time

import asyncio


def close(stream):
    """Close a stream's socket right now."""
    stream.close()
    sock = getattr(stream, 's', None)  # MicroPython Stream keeps the raw socket here
    if sock is not None:
        sock.close()


async def open_connection(host, port, timeout):
    """Plain TCP connect that always releases its socket on error, timeout or cancel."""
    addr = socket.getaddrinfo(host, port)[0][-1]
    sock = socket.socket()
    sock.setblocking(False)
    try:
        try:
            sock.connect(addr)
        except OSError as err:
            if err.errno != errno.EINPROGRESS:
                raise
        poller = select.poll()
        poller.register(sock, select.POLLOUT)
        deadline = time.ticks_add(time.ticks_ms(), int(timeout * 1000))
        while not poller.poll(0):
            if time.ticks_diff(deadline, time.ticks_ms()) <= 0:
                raise asyncio.TimeoutError
            await asyncio.sleep_ms(20)
    except BaseException:
        sock.close()
        raise
    stream = asyncio.StreamReader(sock)
    return stream, stream
