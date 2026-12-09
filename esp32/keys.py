# Must match src/keys.js (checked by tests/test_keys.py).
NAMED = [
    'POWER', 'VOLUP', 'VOLDOWN', 'MUTE', 'CHUP', 'CHDOWN', 'UP', 'DOWN', 'LEFT',
    'RIGHT', 'ENTER', 'RETURN', 'HOME', 'MENU', 'SOURCE', 'INFO', 'GUIDE', 'EXIT',
    'TOOLS', 'PLAY', 'PAUSE', 'STOP', 'REWIND', 'FF', 'CH_LIST',
]
DIGITS = [str(i) for i in range(10)]

KEYS = frozenset('KEY_' + k for k in NAMED + DIGITS)
