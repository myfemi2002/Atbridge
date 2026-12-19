import {spawn} from 'node:child_process';

const frontendPort = 5173;

async function isHttpServerRunning(port) {
  try {
    const response = await fetch(`http://127.0.0.1:${port}`, {
      signal: AbortSignal.timeout(2500),
    });
    return response.status >= 200 && response.status < 500;
  } catch {
    return false;
  }
}

if (await isHttpServerRunning(frontendPort)) {
  console.log(`Atbridge frontend is already running at http://127.0.0.1:${frontendPort}`);
  process.exit(0);
}

const viteCommand = process.platform === 'win32' ? 'vite.cmd' : 'vite';
const vite = spawn(
  viteCommand,
  ['--host', '127.0.0.1', '--port', String(frontendPort), '--strictPort'],
  {stdio: 'inherit', shell: process.platform === 'win32'},
);

vite.on('error', (error) => {
  console.error(`Unable to start Vite: ${error.message}`);
  process.exit(1);
});

vite.on('exit', (code, signal) => {
  process.exit(code ?? (signal ? 1 : 0));
});
