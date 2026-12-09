"""Copy the firmware and the phone page onto the board: python esp32/deploy.py COM5"""
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).parent
PAGE_FILES = ['index.html', 'manifest.webmanifest', 'icon-192.png', 'icon-512.png', 'apple-touch-icon.png']
MAKE_WWW = "import os\ntry:\n os.mkdir('www')\nexcept OSError:\n pass"


def mpremote(port, *args, tries=3):
    # Opening the port can reset the board, and the running app may win the race
    # for the REPL; a retry gets in once the app is up and Ctrl-C can stop it.
    for attempt in range(tries):
        cmd = [sys.executable, '-m', 'mpremote', 'connect', port, *args]
        if subprocess.run(cmd).returncode == 0:
            return
        time.sleep(2)
    raise SystemExit('mpremote failed: ' + ' '.join(args[:2]))


def main(port):
    py = [str(HERE / f) for f in ('keys.py', 'config.py', 'net.py', 'wsclient.py', 'samsung.py', 'web.py', 'wifi_form.py', 'wifi.py')]
    mpremote(port, 'exec', MAKE_WWW)
    mpremote(port, 'fs', 'cp', *py, ':')
    mpremote(port, 'fs', 'cp', *[str(HERE.parent / 'public' / f) for f in PAGE_FILES], ':www/')
    mpremote(port, 'fs', 'cp', str(HERE / 'main.py'), ':')  # last: main.py starts the app on reset
    mpremote(port, 'reset')


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'COM5')
