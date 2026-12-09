import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const SCRIPT = fileURLToPath(new URL('./tray.ps1', import.meta.url));

/** Windows tray icon via PowerShell NotifyIcon (no deps). Calls onQuit when the user picks Quit. */
export function startTray(url, onQuit) {
  const child = spawn(
    'powershell.exe',
    ['-NoProfile', '-WindowStyle', 'Hidden', '-ExecutionPolicy', 'Bypass', '-File', SCRIPT, '-Url', url],
    { stdio: 'ignore', windowsHide: true },
  );
  child.on('exit', onQuit);
  return () => child.kill();
}
