"""Pure helpers for the setup portal form (no hardware imports, testable on a PC)."""


def unquote(s):
    s = s.replace('+', ' ')
    out, i = bytearray(), 0
    raw = s.encode()
    while i < len(raw):
        if raw[i] == 0x25 and i + 2 < len(raw):
            out.append(int(raw[i + 1:i + 3], 16))
            i += 3
        else:
            out.append(raw[i])
            i += 1
    return out.decode()


def parse_form(body):
    fields = {}
    for pair in body.decode().split('&'):
        key, _, value = pair.partition('=')
        fields[unquote(key)] = unquote(value)
    return fields


def escape(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')
