// Правка шаблона и постоянных данных.
//   node src/vault.mjs open   → расшифровать в mayak/.local/ (app.html, base.json, live.json)
//   node src/vault.mjs seal   → зашифровать обратно app.html и base.json
import { readFileSync, writeFileSync, mkdirSync, existsSync } from 'node:fs';
import { join } from 'node:path';
import { P, password, readEnc, readEncText, writeEnc, log } from './lib.mjs';

const pw = password(), cmd = process.argv[2];
mkdirSync(P.local, { recursive: true });
const f = n => join(P.local, n);
if (cmd === 'open') {
  writeFileSync(f('app.html'), await readEncText(P.app, pw));
  writeFileSync(f('base.json'), JSON.stringify(await readEnc(P.base, pw), null, 1));
  if (existsSync(P.live)) writeFileSync(f('live.json'), JSON.stringify(await readEnc(P.live, pw), null, 1));
  log('расшифровано в mayak/.local/ — правь app.html (код) и base.json (данные), потом npm run seal');
} else if (cmd === 'seal') {
  const app = readFileSync(f('app.html'), 'utf8');
  if (!app.includes('/*@DATA@*/')) throw new Error('в app.html пропала метка /*@DATA@*/');
  await writeEnc(P.app, app, pw);
  await writeEnc(P.base, JSON.parse(readFileSync(f('base.json'), 'utf8')), pw);
  log('зашифровано: page/app.enc, data/base.enc. Дальше: npm run build');
} else console.log('node src/vault.mjs open|seal');
