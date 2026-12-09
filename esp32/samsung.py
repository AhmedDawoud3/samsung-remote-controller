"""Samsung Tizen remote: lazy, self-healing websocket session plus TV discovery."""
import binascii
import json
import time

import asyncio
import config
import net
import wsclient

NAME = binascii.b2a_base64(b'EspRemote').strip().decode()
READY_TIMEOUT = 20  # covers the on-screen Allow prompt
CONNECT_TIMEOUT = 3
RESCAN_EVERY = 300
SCAN_BATCH = 8
LOG_SIZE = 20
BOOT = time.time()


def _b64(text):
    return binascii.b2a_base64(text.encode()).strip().decode()


def key_message(key):
    return json.dumps({'method': 'ms.remote.control', 'params': {
        'Cmd': 'Click', 'DataOfCmd': key, 'Option': 'false', 'TypeOfRemote': 'SendRemoteKey'}})


def text_message(text):
    return json.dumps({'method': 'ms.remote.control', 'params': {
        'Cmd': _b64(text), 'DataOfCmd': 'base64', 'Option': 'false', 'TypeOfRemote': 'SendInputString'}})


async def probe(ip):
    """Return ip if it answers like a Samsung TV on :8001."""
    try:
        reader, writer = await net.open_connection(ip, 8001, 0.7)
    except (OSError, asyncio.TimeoutError):
        return None
    try:
        writer.write(b'GET /api/v2/ HTTP/1.0\r\nHost: tv\r\n\r\n')
        await writer.drain()
        body = await asyncio.wait_for(reader.read(1024), 2)
        return ip if b'Samsung' in body else None
    except (OSError, asyncio.TimeoutError):
        return None
    finally:
        net.close(writer)


async def scan(my_ip):
    """Probe every host on our /24 in small batches (lwIP has few sockets)."""
    base = '.'.join(my_ip.split('.')[:3])
    hosts = ['%s.%d' % (base, n) for n in range(1, 255) if '%s.%d' % (base, n) != my_ip]
    for i in range(0, len(hosts), SCAN_BATCH):
        found = await asyncio.gather(*(probe(h) for h in hosts[i:i + SCAN_BATCH]))
        for ip in found:
            if ip:
                return ip
    return None


class Tv:
    def __init__(self, cfg, my_ip):
        self.cfg = cfg
        self.my_ip = my_ip
        self.reader = self.writer = None
        self.last_scan = 0
        self.port = None
        self.events = []
        self.stats = {'sent': 0, 'failed': 0, 'connects': 0, 'last_ms': None, 'total_ms': 0, 'last_error': None}

    def log(self, *parts):
        line = ' '.join(str(p) for p in parts)
        print(line)
        self.events = self.events[-(LOG_SIZE - 1):] + [[time.time() - BOOT, line]]

    def debug(self):
        import gc
        import machine
        import network
        s = self.stats
        causes = {getattr(machine, n, -1): n for n in ('PWRON_RESET', 'HARD_RESET', 'WDT_RESET', 'DEEPSLEEP_RESET', 'SOFT_RESET')}
        try:
            with open('version.txt') as f:
                version = f.read().strip()
        except OSError:
            version = '?'
        gc.collect()
        sta = network.WLAN(network.STA_IF)
        return {
            'tv': {'ip': self.cfg.get('tv_ip') or self.cfg.get('ip'), 'port': self.port, 'connected': bool(self.writer),
                   'connects': s['connects'], 'sent': s['sent'], 'failed': s['failed'], 'last_ms': s['last_ms'],
                   'avg_ms': s['total_ms'] // s['sent'] if s['sent'] else None, 'last_error': s['last_error']},
            'host': {'uptime_s': time.time() - BOOT, 'free_mem_kb': gc.mem_free() // 1024,
                     'wifi_rssi_dbm': sta.status('rssi') if sta.isconnected() else None,
                     'reset': causes.get(machine.reset_cause(), '?'), 'firmware': version},
            'log': self.events,
        }

    def _path(self):
        token = self.cfg.get('token')
        return '/api/v2/channels/samsung.remote.control?name=%s%s' % (
            NAME, '&token=' + token if token else '')

    async def send_key(self, key):
        await self._send(key_message(key))

    async def send_text(self, text):
        await self._send(text_message(text))

    async def _send(self, message):
        start = time.ticks_ms()
        try:
            await self._send_once(message)
        except Exception as err:
            self.stats['failed'] += 1
            self.stats['last_error'] = str(err)
            self.log('TV: send failed:', err)
            raise
        ms = time.ticks_diff(time.ticks_ms(), start)
        self.stats['sent'] += 1
        self.stats['last_ms'] = ms
        self.stats['total_ms'] += ms

    async def _send_once(self, message):
        for _ in range(2):  # one retry: the TV drops idle sockets
            if not self.writer:
                await self._open()
            try:
                self.writer.write(wsclient.encode(wsclient.TEXT, message.encode()))
                await self.writer.drain()
                return
            except OSError:
                self.log('TV: socket dead, reconnecting')
                self._drop()
        raise OSError('TV connection lost')

    def _drop(self):
        if self.writer:
            net.close(self.writer)
        self.reader = self.writer = None

    async def _open(self):
        ip = self.cfg.get('tv_ip') or self.cfg.get('ip')
        if not ip:
            ip = await self._rescan()
        if not ip:
            raise OSError('TV not found (is it on?)')
        for port, tls in ((8001, False), (8002, True)):
            self.log('TV: connecting to %s:%d' % (ip, port))
            try:
                await self._handshake(ip, port, tls)
                self.port = port
                self.stats['connects'] += 1
                return
            except asyncio.TimeoutError:
                break  # nothing listening at all: the TV is off
            except (OSError, ValueError) as err:
                self.log('TV: port %d failed: %s' % (port, err))
                continue  # refused or wrong protocol: try the TLS port
        if not self.cfg.get('tv_ip') and time.time() - self.last_scan > RESCAN_EVERY:
            asyncio.create_task(self._rescan())  # IP may have changed
        raise OSError('TV not reachable (is it on?)')

    async def _handshake(self, ip, port, tls):
        reader, writer = await wsclient.connect(ip, port, self._path(), tls, CONNECT_TIMEOUT)
        try:
            await asyncio.wait_for(self._await_ready(reader, writer), READY_TIMEOUT)
        except BaseException:
            net.close(writer)
            raise
        self.reader, self.writer = reader, writer
        asyncio.create_task(self._pump(reader, writer))

    async def _await_ready(self, reader, writer):
        while True:
            op, payload = await wsclient.read_frame(reader)
            if op != wsclient.TEXT:
                continue
            msg = json.loads(payload)
            if msg.get('event') == 'ms.channel.connect':
                token = (msg.get('data') or {}).get('token')
                if token and token != self.cfg.get('token'):
                    self.cfg['token'] = token
                    config.save(self.cfg)
                return
            if msg.get('event') == 'ms.channel.unauthorized':
                raise OSError('TV refused: accept the prompt on screen')

    async def _pump(self, reader, writer):
        """Answer pings and notice when the TV closes the socket."""
        try:
            while True:
                op, payload = await wsclient.read_frame(reader)
                if op == wsclient.PING:
                    writer.write(wsclient.encode(wsclient.PONG, payload))
                    await writer.drain()
                elif op == wsclient.CLOSE:
                    break
        except (OSError, ValueError):
            pass
        if self.writer is writer:
            self.log('TV: closed the connection')
            self._drop()

    async def _rescan(self):
        self.last_scan = time.time()
        ip = await scan(self.my_ip)
        self.log('TV: scan found', ip)
        if ip and ip != self.cfg.get('ip'):
            self.cfg['ip'] = ip
            config.save(self.cfg)
        return ip
