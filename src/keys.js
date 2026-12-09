const named = [
  'POWER', 'VOLUP', 'VOLDOWN', 'MUTE', 'CHUP', 'CHDOWN', 'UP', 'DOWN', 'LEFT',
  'RIGHT', 'ENTER', 'RETURN', 'HOME', 'MENU', 'SOURCE', 'INFO', 'GUIDE', 'EXIT',
  'TOOLS', 'PLAY', 'PAUSE', 'STOP', 'REWIND', 'FF', 'CH_LIST',
];
const digits = Array.from({ length: 10 }, (_, i) => String(i));

export const KEYS = new Set([...named, ...digits].map((k) => `KEY_${k}`));
