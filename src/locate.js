import { networkInterfaces } from 'node:os';
import { discoverTv } from './ssdp.js';

const INFO_TIMEOUT_MS = 1500;

export async function fetchInfo(ip) {
  try {
    const res = await fetch(`http://${ip}:8001/api/v2/`, {
      signal: AbortSignal.timeout(INFO_TIMEOUT_MS),
    });
    const { device } = await res.json();
    return device?.type === 'Samsung SmartTV' ? { ip } : null;
  } catch {
    return null;
  }
}

/** Every host on each local /24, so discovery survives SSDP being routed out the wrong NIC. */
export function subnetHosts(interfaces = networkInterfaces()) {
  return Object.values(interfaces).flat()
    .filter((i) => i.family === 'IPv4' && !i.internal && i.netmask === '255.255.255.0')
    .flatMap((i) => {
      const base = i.address.split('.').slice(0, 3).join('.');
      return Array.from({ length: 254 }, (_, n) => `${base}.${n + 1}`);
    });
}

async function scanSubnets() {
  const found = await Promise.all(subnetHosts().map(fetchInfo));
  return found.find(Boolean) ?? null;
}

/** Cached IP, then SSDP, then /24 scan. Returns { ip } or null (TV off/unreachable). */
export async function locateTv(state) {
  const cached = state.ip ? await fetchInfo(state.ip) : null;
  if (cached) return cached;
  const ip = await discoverTv();
  return (ip ? await fetchInfo(ip) : null) ?? scanSubnets();
}
