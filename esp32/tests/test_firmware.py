"""Host-side tests (plain CPython) for the pure parts of the firmware."""
import asyncio
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'esp32'))

import keys  # noqa: E402
import samsung  # noqa: E402
import web  # noqa: E402
import wifi_form  # noqa: E402
import wsclient  # noqa: E402


class FakeReader:
    def __init__(self, data):
        self.data = data

    async def readexactly(self, n):
        chunk, self.data = self.data[:n], self.data[n:]
        if len(chunk) < n:
            raise EOFError
        return chunk


class FakeTv:
    def __init__(self):
        self.sent = []

    async def send_key(self, key):
        self.sent.append(key)

    async def send_text(self, text):
        self.sent.append('text:' + text)

    def debug(self):
        return {'tv': {'sent': len(self.sent)}, 'host': {}, 'log': []}


def call(method, path, body=b'', tv=None):
    return asyncio.run(web.dispatch(method, path, body, tv or FakeTv()))


class KeysTest(unittest.TestCase):
    def test_matches_node_whitelist(self):
        js = (ROOT / 'src' / 'keys.js').read_text()
        named = re.findall(r"'([A-Z_]+)'", js.split('const digits')[0])
        self.assertEqual(set('KEY_' + k for k in named + [str(i) for i in range(10)]), set(keys.KEYS))


class WsClientTest(unittest.TestCase):
    def test_encode_is_masked_and_roundtrips(self):
        frame = wsclient.encode(wsclient.TEXT, b'hello')
        self.assertEqual(frame[0], 0x81)
        self.assertTrue(frame[1] & 0x80)
        mask, body = frame[2:6], frame[6:]
        self.assertEqual(bytes(b ^ mask[i & 3] for i, b in enumerate(body)), b'hello')

    def test_read_frame_short_and_16bit(self):
        op, payload = asyncio.run(wsclient.read_frame(FakeReader(b'\x81\x02hi')))
        self.assertEqual((op, payload), (1, b'hi'))
        big = b'x' * 300
        op, payload = asyncio.run(wsclient.read_frame(FakeReader(b'\x81\x7e\x01\x2c' + big)))
        self.assertEqual(payload, big)

    def test_oversized_frame_rejected(self):
        with self.assertRaises(ValueError):
            asyncio.run(wsclient.read_frame(FakeReader(b'\x81\x7f' + (10 ** 6).to_bytes(8, 'big'))))


class MessageTest(unittest.TestCase):
    def test_key_message(self):
        params = json.loads(samsung.key_message('KEY_MUTE'))['params']
        self.assertEqual((params['DataOfCmd'], params['TypeOfRemote']), ('KEY_MUTE', 'SendRemoteKey'))

    def test_text_message_is_base64_utf8(self):
        params = json.loads(samsung.text_message('héllo'))['params']
        self.assertEqual(params['Cmd'], 'aMOpbGxv')
        self.assertEqual(params['TypeOfRemote'], 'SendInputString')


class WebTest(unittest.TestCase):
    def test_known_key_sent_unknown_rejected(self):
        tv = FakeTv()
        self.assertEqual(call('POST', '/api/key/KEY_VOLUP', tv=tv)[0], 200)
        self.assertEqual(call('POST', '/api/key/KEY_EVIL', tv=tv)[0], 404)
        self.assertEqual(tv.sent, ['KEY_VOLUP'])

    def test_text_validation(self):
        tv = FakeTv()
        self.assertEqual(call('POST', '/api/text', b'{"text":"abc"}', tv)[0], 200)
        for bad in (b'', b'{}', b'{"text":""}', b'{"text":5}', b'{"text":"' + b'x' * 201 + b'"}'):
            self.assertEqual(call('POST', '/api/text', bad, tv)[0], 400)
        self.assertEqual(tv.sent, ['text:abc'])

    def test_tv_error_is_502_and_page_routes(self):
        class Broken(FakeTv):
            async def send_key(self, key):
                raise OSError('TV not found')
        status, _, body, _ = call('POST', '/api/key/KEY_MUTE', tv=Broken())
        self.assertEqual((status, json.loads(body)['error']), (502, 'TV not found'))
        self.assertEqual(call('GET', '/')[3], 'index.html')
        self.assertEqual(json.loads(call('GET', '/api/info')[2]), {'quit': False})
        self.assertEqual(json.loads(call('GET', '/api/debug')[2])['tv'], {'sent': 0})


class FormTest(unittest.TestCase):
    def test_parse_form_decodes(self):
        form = wifi_form.parse_form(b'ssid=My+Home%21&password=p%40ss%26x&tv_ip=')
        self.assertEqual(form, {'ssid': 'My Home!', 'password': 'p@ss&x', 'tv_ip': ''})


if __name__ == '__main__':
    unittest.main()
