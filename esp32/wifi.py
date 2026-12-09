"""Wi-Fi: join the saved network, or open a captive-portal setup AP."""
import machine
import network
import socket

import asyncio
import config
import net
import web
from wifi_form import escape, parse_form

HOSTNAME = 'tvremote'
AP_NAME = 'TV-Remote-Setup'
AP_IP = '192.168.4.1'

PAGE = """<!doctype html><meta name=viewport content="width=device-width,initial-scale=1">
<title>TV Remote setup</title>
<style>body{font:16px system-ui;background:#0e0f13;color:#eee;max-width:380px;margin:auto;padding:16px}
input,select,button{width:100%%;box-sizing:border-box;padding:12px;margin:6px 0 14px;font:inherit;border-radius:10px;border:1px solid #333;background:#1c1e26;color:#eee}
button{background:#3b82f6;border:0;font-weight:600}</style>
<h2>TV Remote setup</h2>%s<form method=post action=/save>
Wi-Fi network<input name=ssid list=nets value="%s" autocomplete=off autocapitalize=off autocorrect=off spellcheck=false placeholder="pick or type the name"><datalist id=nets>%s</datalist>
Password<input id=pw name=password type=password autocomplete=off autocapitalize=off autocorrect=off spellcheck=false>
<label><input type=checkbox style="width:auto;margin:0 8px 0 0" onclick="pw.type=this.checked?'text':'password'">Show password</label><br><br>
TV IP (optional, leave empty to auto-find)<input name=tv_ip placeholder="192.168.1.50">
<button>Save and restart</button></form>"""


async def connect(cfg, timeout_s=20):
    sta = network.WLAN(network.STA_IF)
    sta.active(True)
    network.hostname(HOSTNAME)
    if not cfg.get('ssid'):
        return False
    sta.connect(cfg['ssid'], cfg.get('password', ''))
    for _ in range(timeout_s * 10):
        if sta.isconnected():
            return True
        await asyncio.sleep_ms(100)  # let the LED task blink meanwhile
    return False


async def _dns():
    """Answer every DNS query with the AP address so phones open the setup page."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setblocking(False)
    sock.bind(('0.0.0.0', 53))
    ip = bytes(int(p) for p in AP_IP.split('.'))
    while True:
        try:
            data, addr = sock.recvfrom(256)
        except OSError:
            await asyncio.sleep_ms(50)
            continue
        answer = (data[:2] + b'\x81\x80' + data[4:6] * 2 + b'\x00\x00\x00\x00' + data[12:]
                  + b'\xc0\x0c\x00\x01\x00\x01\x00\x00\x00\x3c\x00\x04' + ip)
        sock.sendto(answer, addr)


async def portal(cfg, failed=False):
    sta = network.WLAN(network.STA_IF)
    sta.active(True)
    sta.disconnect()  # a half-finished join makes scan() return nothing
    names = set()
    for _ in range(3):
        await asyncio.sleep(1)
        names = {n[0].decode() for n in sta.scan() if n[0]}
        if names:
            break
    names = sorted(names)
    options = ''.join('<option>%s</option>' % escape(n) for n in names)
    note = ('<p style="color:#fbbf24">Could not join "%s" (wrong password?). Try again.</p>' % escape(cfg['ssid'])) if failed else ''
    ap = network.WLAN(network.AP_IF)
    ap.active(True)
    ap.config(essid=AP_NAME, authmode=0)
    print('Setup portal: join "%s", open http://%s' % (AP_NAME, AP_IP))

    async def handle(reader, writer):
        try:
            method, path, body = await web.read_request(reader)
            if method == 'POST' and path == '/save':
                form = parse_form(body)
                cfg.update(ssid=form.get('ssid', ''), password=form.get('password', ''),
                           tv_ip=form.get('tv_ip', '').strip())
                config.save(cfg)
                await web.send(writer, 200, 'text/html', b'<meta name=viewport content="width=device-width">Saved. Restarting...', None)
                net.close(writer)
                await asyncio.sleep(1)
                machine.reset()
            await web.send(writer, 200, 'text/html', (PAGE % (note, escape(cfg.get('ssid', '')), options)).encode(), None)
        except Exception as err:
            print('portal error:', err)
        finally:
            net.close(writer)

    asyncio.create_task(_dns())
    await asyncio.start_server(handle, '0.0.0.0', 80)
    while True:
        await asyncio.sleep(3600)
