import machine
import network
import os
import time

import asyncio
import config
import samsung
import web
import wifi

BOOT_PIN = 0          # hold the BOOT button during power-up for 3 s to forget Wi-Fi
WDT_MS = 30000
DOWN_RESET_S = 300    # reboot if Wi-Fi stays down this long


def held_boot_button():
    pin = machine.Pin(BOOT_PIN, machine.Pin.IN, machine.Pin.PULL_UP)
    for _ in range(30):
        if pin.value():
            return False
        time.sleep_ms(100)
    return True


async def watchdog():
    """Feed the hardware watchdog; reboot if Wi-Fi has been gone too long."""
    wdt = machine.WDT(timeout=WDT_MS)
    sta = network.WLAN(network.STA_IF)
    down_since = None
    while True:
        wdt.feed()
        if sta.isconnected():
            down_since = None
        elif down_since is None:
            down_since = time.time()
        elif time.time() - down_since > DOWN_RESET_S:
            machine.reset()
        await asyncio.sleep(5)


async def main():
    if held_boot_button():
        try:
            os.remove(config.PATH)
        except OSError:
            pass
    cfg = config.load()
    if not wifi.connect(cfg):
        await wifi.portal(cfg, failed=bool(cfg.get('ssid')))  # never returns: saving the form reboots the board
    my_ip = network.WLAN(network.STA_IF).ifconfig()[0]
    print('TV remote on http://%s.local  (http://%s)' % (wifi.HOSTNAME, my_ip))
    tv = samsung.Tv(cfg, my_ip)
    await asyncio.start_server(web.server(tv), '0.0.0.0', 80)
    await watchdog()


asyncio.run(main())
