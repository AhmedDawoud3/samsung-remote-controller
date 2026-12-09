import json
import os

PATH = 'config.json'


def load():
    try:
        with open(PATH) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save(cfg):
    """Write a temp file then rename: a power cut (TV standby) leaves the old or new file, never half of one."""
    with open(PATH + '.tmp', 'w') as f:
        json.dump(cfg, f)
    os.rename(PATH + '.tmp', PATH)  # LittleFS rename replaces the target atomically
