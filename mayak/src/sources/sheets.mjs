// Google-таблицы через мост на Apps Script (apps-script/Code.gs), развёрнутый от имени Насти.
// Мост сам отдаёт только разрешённые колонки: телефонов и почт сюда не приходит.
// Секреты: SHEETS_URL (адрес веб-приложения), SHEETS_KEY (ключ доступа).
import { norm, num, log } from '../lib.mjs';

export async function fetchSheets() {
  // ручной прогон: тот же ответ моста, сохранённый в файл (SHEETS_FILE=путь.json)
  if (process.env.SHEETS_FILE) { const { readFileSync } = await import('node:fs'); return { status: 'ok', data: JSON.parse(readFileSync(process.env.SHEETS_FILE, 'utf8')) }; }
  const url = process.env.SHEETS_URL, key = process.env.SHEETS_KEY;
  if (!url || !key) return { status: 'off', note: 'мост к таблицам не подключён (нет SHEETS_URL / SHEETS_KEY)' };
  const r = await fetch(url + (url.includes('?') ? '&' : '?') + 'key=' + encodeURIComponent(key), { redirect: 'follow' });
  if (!r.ok) throw new Error('таблицы: HTTP ' + r.status);
  const j = await r.json();
  if (!j.ok) throw new Error('таблицы: ' + (j.error || 'ошибка моста'));
  return { status: 'ok', data: j };
}

const find = (hdr, ...keys) => hdr.findIndex(h => keys.some(k => norm(h).includes(k)));

// Лист «Продления»: Капитан | Команда | Должно продлиться | Продлилось | Слилось
export function parseRenewals(rows) {
  const out = [];
  if (!rows?.length) return out;
  const hi = rows.findIndex(r => r.some(c => norm(c) === 'капитан'));
  if (hi < 0) return out;
  const h = rows[hi], iC = find(h, 'капитан'), iT = find(h, 'команда'), iR = find(h, 'продлилось', 'не слил'), iX = find(h, 'слилось', 'слились');
  for (const r of rows.slice(hi + 1)) {
    const cap = String(r[iC] ?? '').trim(); if (!cap) continue;
    out.push({ cap, team: String(r[iT] ?? '').trim(), ren: num(r[iR]) ?? 0, chu: num(r[iX]) ?? 0 });
  }
  return out;
}

// Листы команд: имя | ТГ ник | команда | дошёл до чата | дата окончания | тариф | количество роликов
export function parseMembers(rows) {
  if (!rows?.length) return [];
  const hi = rows.findIndex(r => r.some(c => norm(c) === 'имя'));
  if (hi < 0) return [];
  const h = rows[hi], g = k => find(h, k);
  const I = { name: g('имя'), nick: g('ник'), team: g('команда'), end: g('дата окончания'), plan: g('тариф'), vids: g('количество роликов'), chat: g('дошел до чата') };
  return rows.slice(hi + 1).filter(r => String(r[I.name] ?? '').trim()).map(r => ({
    name: String(r[I.name]).trim(),
    nick: (() => { const n = String(r[I.nick] ?? '').trim(); return n && n !== 'None' ? (n.startsWith('@') ? n : '@' + n) : ''; })(),
    team: String(r[I.team] ?? '').trim(),
    end: String(r[I.end] ?? '').slice(0, 10),
    plan: String(r[I.plan] ?? '').trim(),
    vids: num(r[I.vids]) ?? 0,
    inChat: /да/i.test(String(r[I.chat] ?? '')),
  }));
}

// Лист пульта «Цифры капитанов»: заполненная ячейка заменяет прежнее значение
export const MANUAL_COLS = [
  ['Людей', 4], ['Норма видео %', 5], ['Молчат 7+ дней', 6], ['В чате', 7], ['Роликов за неделю', 8],
  ['Кейсы', 9], ['Не слились', 10], ['Слились', 11], ['Рилсы капитана за неделю', 12], ['Подписчики капитана', 13], ['Лучший Reels', 14],
];
export function parseManual(rows) {
  if (!rows?.length) return [];
  const h = rows[0], iC = find(h, 'капитан'), iT = find(h, 'команда');
  const idx = MANUAL_COLS.map(([name, col]) => [h.findIndex(x => norm(x) === norm(name)), col]);
  return rows.slice(1).filter(r => String(r[iC] ?? '').trim()).map(r => ({
    cap: String(r[iC]).trim(), team: iT >= 0 ? String(r[iT] ?? '').trim() : '',
    set: Object.fromEntries(idx.filter(([i]) => i >= 0 && r[i] !== '' && r[i] != null).map(([i, col]) => [col, num(r[i])]).filter(([, v]) => v != null)),
  }));
}

// Лист пульта «Клуб»: Дата | Людей в клубе — берём последнюю заполненную строку
export function parseClub(rows) {
  const ok = (rows || []).slice(1).filter(r => num(r[1]) != null);
  if (!ok.length) return null;
  const r = ok[ok.length - 1];
  return { date: String(r[0]).slice(0, 10), now: num(r[1]) };
}

export function summarize(j) {
  log('таблицы:', (j.sources || []).map(s => `${s.type} «${s.title}» (${Object.keys(s.tabs || {}).length} листов)`).join(', ') || 'нет источников');
}
