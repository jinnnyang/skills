#!/usr/bin/env node
// Capture matching network requests (URL + POST body) from a CDP-attached page.
// Usage: node capture-network.mjs <targetIdPrefix> <portFile> <urlRegex> [durationS=60]
// Output: one JSON object per captured request on stdout; redirect to a file.
// Windows-safe: writes nothing to disk; port file must be a real Windows path.
import { readFileSync } from 'fs';

const [targetId, portFile, urlPattern, durationS = '60'] = process.argv.slice(2);
if (!targetId || !portFile || !urlPattern) {
  console.error('usage: node capture-network.mjs <targetIdPrefix> <portFile> <urlRegex> [durationS]');
  process.exit(1);
}
const re = new RegExp(urlPattern);
const lines = readFileSync(portFile, 'utf8').trim().split('\n');
const port = lines[0].trim();

const res = await fetch(`http://127.0.0.1:${port}/json`);
const targets = await res.json();
const t = targets.find(x => x.id.startsWith(targetId.toUpperCase()));
if (!t) { console.error('no target matching ' + targetId); process.exit(1); }

const ws = new WebSocket(t.webSocketDebuggerUrl);
let id = 0;
const pending = new Map();
function send(method, params = {}) {
  return new Promise((res2, rej) => {
    const msg = { id: ++id, method, params };
    pending.set(msg.id, { res2, rej });
    ws.send(JSON.stringify(msg));
  });
}
ws.onmessage = (ev) => {
  const m = JSON.parse(ev.data);
  if (m.id && pending.has(m.id)) {
    const { res2, rej } = pending.get(m.id);
    pending.delete(m.id);
    m.error ? rej(new Error(JSON.stringify(m.error))) : res2(m.result);
  } else if (m.method === 'Network.requestWillBeSent') {
    const { url, method, headers, postData } = m.params.request;
    if (re.test(url)) {
      console.log(JSON.stringify({ url, method, headers, postData: postData || null, ts: Date.now() }));
    }
  }
};
await new Promise(r => ws.onopen = r);
await send('Network.enable', { maxPostDataSize: 65536 });
await new Promise(r => setTimeout(r, Number(durationS) * 1000));
process.exit(0);
