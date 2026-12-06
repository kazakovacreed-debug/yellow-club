// Общие помощники: пути, шифрование (совместимо со страницей), чтение/запись .enc
import { webcrypto as wc } from 'node:crypto';
import { readFileSync, writeFileSync, existsSync, mkdirSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

export const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');      // mayak/
export const REPO = join(ROOT, '..');                                         // yellow-club/
export const P = {
  app: join(ROOT, 'page/app.enc'),        // шаблон страницы (код без данных), зашифрован
  gate: join(ROOT, 'page/gate.html'),     // внешняя страница с паролем
  base: join(ROOT, 'data/base.enc'),      // постоянные данные (люди, тексты, фото), зашифрованы
  live: join(ROOT, 'data/live.enc'),      // живые данные + история по дням, зашифрованы
  stamp: join(ROOT, 'data/stamp.txt'),    // отпечаток собранной версии (без данных)
  local: join(ROOT, '.local'),            // расшифрованные копии для правки (в .gitignore)
  out: join(REPO, 'mk-f10440b722/index.html'),
};

export function password() {
  const pw = process.env.MAYAK_PW || (existsSync(join(ROOT, '.local/pw')) ? readFileSync(join(ROOT, '.local/pw'), 'utf8').trim() : '');
  if (!pw) throw new Error('Нет пароля: задай MAYAK_PW (секрет в GitHub) или положи его в mayak/.local/pw');
  return pw;
}

const te = new TextEncoder(), td = new TextDecoder();
async function key(pw, salt, use) {
  const k = await wc.subtle.importKey('raw', te.encode(pw), 'PBKDF2', false, ['deriveKey']);
  return wc.subtle.deriveKey({ name: 'PBKDF2', salt, iterations: 250000, hash: 'SHA-256' }, k, { name: 'AES-GCM', length: 256 }, false, use);
}
export async function encrypt(bytes, pw) {
  const salt = wc.getRandomValues(new Uint8Array(16)), iv = wc.getRandomValues(new Uint8Array(12));
  const ct = new Uint8Array(await wc.subtle.encrypt({ name: 'AES-GCM', iv }, await key(pw, salt, ['encrypt']), bytes));
  return { salt, iv, ct };
}
export async function decrypt({ salt, iv, ct }, pw) {
  return new Uint8Array(await wc.subtle.decrypt({ name: 'AES-GCM', iv }, await key(pw, salt, ['decrypt']), ct));
}
const b64 = u => Buffer.from(u).toString('base64'), unb64 = s => new Uint8Array(Buffer.from(s, 'base64'));
// .enc = base64( salt16 | iv12 | шифртекст )
export async function sealText(text, pw) {
  const { salt, iv, ct } = await encrypt(te.encode(text), pw);
  return b64(Buffer.concat([salt, iv, ct]));
}
export async function openText(s, pw) {
  const u = unb64(s.trim());
  return td.decode(await decrypt({ salt: u.slice(0, 16), iv: u.slice(16, 28), ct: u.slice(28) }, pw));
}
export async function readEnc(path, pw, fallback) {
  if (!existsSync(path)) { if (fallback !== undefined) return fallback; throw new Error('Нет файла ' + path); }
  return JSON.parse(await openText(readFileSync(path, 'utf8'), pw));
}
export async function readEncText(path, pw) { return openText(readFileSync(path, 'utf8'), pw); }
export async function writeEnc(path, obj, pw) {
  mkdirSync(dirname(path), { recursive: true });
  writeFileSync(path, await sealText(typeof obj === 'string' ? obj : JSON.stringify(obj), pw) + '\n');
}
export { b64 };

// Отпечаток содержимого с паролем (HMAC) — чтобы не перешифровывать и не коммитить без изменений.
export async function stampOf(text, pw) {
  const k = await wc.subtle.importKey('raw', te.encode(pw), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']);
  return Buffer.from(await wc.subtle.sign('HMAC', k, te.encode(text))).toString('hex').slice(0, 32);
}

// Сравнение имён: регистр, ё/е, лишние пробелы, эмодзи
export const norm = s => String(s ?? '').toLowerCase().replace(/ё/g, 'е').replace(/[^a-zа-я0-9@_ ]+/gi, ' ').replace(/\s+/g, ' ').trim();
export const num = v => { if (v == null || v === '') return null; if (typeof v === 'number') return v; const m = String(v).replace(/\s/g, '').replace(',', '.').match(/-?\d+(\.\d+)?/); return m ? +m[0] : null; };
export const today = (d = new Date()) => new Date(d.getTime() + 3 * 3600e3).toISOString().slice(0, 10); // по Москве
export const ruDate = iso => iso.slice(8, 10) + '.' + iso.slice(5, 7) + '.' + iso.slice(0, 4);
export const log = (...a) => console.log('·', ...a);
