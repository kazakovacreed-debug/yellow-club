// Сборка страницы: шаблон (page/app.enc) + постоянные данные (data/base.enc) + живые (data/live.enc)
// → одна страница, зашифрованная паролем → ../mk-f10440b722/index.html
// node src/build.mjs [--plain путь.html]   — ещё и незашифрованная копия (для артефакта; в git не класть)
import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { P, password, readEnc, readEncText, encrypt, b64, stampOf, ruDate, today, log } from './lib.mjs';

const pw = password();
const app = await readEncText(P.app, pw);
const D = await readEnc(P.base, pw);
const L = await readEnc(P.live, pw, null);

if (L) {
  Object.assign(D, { RT: L.RT, REG: L.REG, MEM: L.MEM, MCHAT: L.MCHAT });
  D.CLUB = { ...D.CLUB, now: L.club.now, date: L.club.date?.length === 10 ? ruDate(L.club.date) : L.club.date };
  const ch = new Date((L.changedAt || L.at) + 3 * 3600e3).toISOString();
  D.RACE_DATE = ruDate(ch.slice(0, 10));
  const days = Object.keys(L.hist).sort().slice(-35);
  D.LIVE = {
    at: L.at, changedAt: L.changedAt,
    src: Object.fromEntries(Object.entries(L.src || {}).map(([k, v]) => [k, v.status])),
    days, s: Object.fromEntries(D.REG.map(r => [r[0], days.map(d => L.hist[d].s[r[0]] ?? null)])),
    n: days.map(d => L.hist[d].n ?? null),
  };
  D.DATA_NOTE = `Живые данные · обновлено ${ruDate(ch.slice(0, 10))} в ${ch.slice(11, 16)} МСК`;
}

const json = JSON.stringify(D).replace(/</g, '\\u003c').replace(/[\u2028\u2029]/g, c => '\\u' + c.charCodeAt(0).toString(16));
if (!app.includes('/*@DATA@*/')) throw new Error('в шаблоне нет метки /*@DATA@*/');
const html = app.replace('/*@DATA@*/', () => `const __D=${json};`);

const plainAt = process.argv.indexOf('--plain');
if (plainAt > 0) { writeFileSync(process.argv[plainAt + 1], html); log('незашифрованная копия:', process.argv[plainAt + 1]); }

const stamp = await stampOf(html, pw);
if (existsSync(P.stamp) && readFileSync(P.stamp, 'utf8').trim() === stamp && !process.argv.includes('--force')) { log('страница не изменилась'); process.exit(0); }

const { salt, iv, ct } = await encrypt(new TextEncoder().encode(html), pw);
let gate = readFileSync(P.gate, 'utf8');
const re = /const S="[^"]*",I="[^"]*",C="[^"]*"/;
if (!re.test(gate)) throw new Error('в page/gate.html нет места для шифртекста');
gate = gate.replace(re, () => `const S="${b64(salt)}",I="${b64(iv)}",C="${b64(ct)}"`);
writeFileSync(P.out, gate);
writeFileSync(P.stamp, stamp + '\n');
log(`страница собрана: ${(html.length / 1e6).toFixed(1)} МБ → ${P.out.replace(/.*yellow-club\//, '')}`);
