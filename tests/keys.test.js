import assert from 'node:assert/strict';
import test from 'node:test';
import { KEYS } from '../src/keys.js';
import { parseLocationIp } from '../src/ssdp.js';

test('KEYS whitelists remote keys only', () => {
  assert.ok(KEYS.has('KEY_POWER') && KEYS.has('KEY_7'));
  assert.ok(!KEYS.has('KEY_HACK'));
});

test('parseLocationIp reads SSDP LOCATION', () => {
  const resp = 'HTTP/1.1 200 OK\r\nLOCATION: http://192.168.1.50:7676/smp_7_\r\n\r\n';
  assert.equal(parseLocationIp(resp), '192.168.1.50');
  assert.equal(parseLocationIp('HTTP/1.1 200 OK\r\n\r\n'), null);
});

test('subnetHosts expands only private /24 IPv4 NICs', async () => {
  const { subnetHosts } = await import('../src/locate.js');
  const hosts = subnetHosts({
    eth: [{ family: 'IPv4', internal: false, address: '192.168.1.4', netmask: '255.255.255.0' }],
    lo: [{ family: 'IPv4', internal: true, address: '127.0.0.1', netmask: '255.0.0.0' }],
    vpn: [{ family: 'IPv4', internal: false, address: '26.1.2.3', netmask: '255.0.0.0' }],
  });
  assert.equal(hosts.length, 254);
  assert.equal(hosts[0], '192.168.1.1');
});
