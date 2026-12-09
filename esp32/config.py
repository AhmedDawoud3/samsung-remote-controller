import json

PATH = 'config.json'


def load():
    try:
        with open(PATH) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save(cfg):
    with open(PATH, 'w') as f:
        json.dump(cfg, f)
