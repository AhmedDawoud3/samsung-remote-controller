import dgram from 'node:dgram';

const ST = 'urn:samsung.com:device:RemoteControlReceiver:1';
const SEARCH = [
  'M-SEARCH * HTTP/1.1',
  'HOST: 239.255.255.250:1900',
  'MAN: "ssdp:discover"',
  'MX: 2',
  `ST: ${ST}`,
  '', '',
].join('\r\n');

export function parseLocationIp(response) {
  const match = /^location:\s*https?:\/\/([\d.]+)/im.exec(response);
  return match ? match[1] : null;
}

export function discoverTv(timeoutMs = 3000) {
  const socket = dgram.createSocket('udp4');
  return new Promise((resolve) => {
    const done = (ip) => {
      clearTimeout(timer);
      socket.close();
      resolve(ip);
    };
    const timer = setTimeout(() => done(null), timeoutMs);
    socket.on('error', () => done(null));
    socket.on('message', (msg) => {
      const ip = parseLocationIp(msg.toString());
      if (ip) done(ip);
    });
    socket.send(SEARCH, 1900, '239.255.255.250');
  });
}
