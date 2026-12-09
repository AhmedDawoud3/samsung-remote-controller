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


def stop_app(port):
    """Ctrl-C the running app without resetting the board (DTR/RTS low), so mpremote gets the REPL."""
    import serial  # installed with mpremote
    link = serial.Serial()
    link.port, link.baudrate, link.dtr, link.rts = port, 115200, False, False
    link.open()
    link.write(b'\x03\x03')
    time.sleep(0.5)
    link.close()


def main(port):
    stop_app(port)
    py = [str(HERE / f) for f in ('keys.py', 'config.py', 'led.py', 'net.py', 'wsclient.py', 'samsung.py', 'web.py', 'wifi_form.py', 'wifi.py')]
    mpremote(port, 'exec', MAKE_WWW)
    mpremote(port, 'fs', 'cp', *py, ':')
    mpremote(port, 'fs', 'cp', *[str(HERE.parent / 'public' / f) for f in PAGE_FILES], ':www/')
    version = subprocess.run(['git', 'describe', '--always', '--dirty'], capture_output=True, text=True, cwd=HERE).stdout.strip()
    mpremote(port, 'exec', "open('version.txt','w').write(%r)" % version)
    mpremote(port, 'fs', 'cp', str(HERE / 'main.py'), ':')  # last: main.py starts the app on reset
    mpremote(port, 'reset')


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'COM5')
