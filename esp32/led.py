"""Onboard LED (GPIO2) status.
slow blink = joining Wi-Fi, fast blink = setup portal, steady = ready (off after
IDLE_OFF_S without keys), flicker = key sent, 3 blinks = TV did not answer."""
import time

import asyncio

PIN = 2
IDLE_OFF_S = 60
HALF_PERIOD_MS = {'wifi': 500, 'setup': 100}

mode = 'wifi'
_steps = []  # pending (value, ms) pulses; they override the mode
_active = time.time()


def set_mode(new):
    global mode
    if new != mode:
        mode = new
        wake()


def wake():
    global _active
    _active = time.time()


def key_sent():
    wake()
    _steps[:] = [(0, 60), (1, 60)]


def error():
    wake()
    _steps[:] = [(1, 120), (0, 120)] * 3 + [(0, 300)]


async def run():
    import machine
    pin = machine.Pin(PIN, machine.Pin.OUT)
    while True:
        if _steps:
            value, ms = _steps.pop(0)
            pin.value(value)
            await asyncio.sleep_ms(ms)
        elif mode == 'ready':
            pin.value(time.time() - _active < IDLE_OFF_S)
            await asyncio.sleep_ms(50)
        else:
            pin.value((time.ticks_ms() // HALF_PERIOD_MS[mode]) & 1)
            await asyncio.sleep_ms(50)
