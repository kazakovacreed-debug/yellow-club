// Робот: забирает свежие цифры из всех источников, пересчитывает регату, ведёт историю по дням.
// Результат — data/live.enc (зашифрован). Ошибка одного источника не ломает остальные.
import { P, password, readEnc, writeEnc, stampOf, norm, today, log } from './lib.mjs';
import { regatta } from './score.mjs';
import { fetchSheets, parseRenewals, parseMembers, parseManual, parseClub, summarize } from './sources/sheets.mjs';
import { fetchAdmin, matchTeam } from './sources/admin.mjs';
import { pullTelegram, chatTeams, activity } from './sources/telegram.mjs';

const pw = password();
const base = await readEnc(P.base, pw);
const live = await readEnc(P.live, pw, {});
const core = x => JSON.stringify([x.RT, x.club, x.MEM, x.MCHAT, x.hist, x.tg, x.src]);
const figures = x => JSON.stringify([x.REG, x.club]);
const before = await stampOf(core(live), pw);

const RT = (live.RT || base.RT).map(r => r.slice());
const src = {};
const club = { ...(live.club || { now: base.CLUB.now, date: base.CLUB.date }) };
const MEM = { ...(live.MEM || base.MEM) };
const MCHAT = { ...(live.MCHAT || base.MCHAT || {}) };
let changed = [];
const apply = (row, set, from) => {
  for (const [col, v] of Object.entries(set)) if (v != null && row[col] !== v) { changed.push(`${row[1]}: ${col} ${row[col]}→${v} (${from})`); row[col] = v; }
};

async function step(name, fn) {
  try { src[name] = await fn(); }
  catch (e) { src[name] = { status: 'error', note: String(e.message || e).slice(0, 200) }; console.error('✗', name, e.message); }
  if (src[name]?.note) log(name + ':', src[name].note);
}

// 1. Google-таблицы: продления, состав команд, ручные цифры, численность клуба
let chatOverrides = [];
await step('sheets', async () => {
  const r = await fetchSheets();
  if (r.status !== 'ok') return r;
  const j = r.data; summarize(j);
  for (const s of j.sources || []) {
    if (!s.type.startsWith('продлен')) continue;
    for (const [name, rows] of Object.entries(s.tabs)) {
      if (rows[0]?.some(c => norm(c) === 'капитан')) {
        for (const x of parseRenewals(rows)) { const row = matchTeam(RT, x.cap, x.team); if (row) apply(row, { 10: x.ren, 11: x.chu }, 'продления'); }
      } else {
        const byCap = {};
        for (const m of parseMembers(rows)) {
          const row = matchTeam(RT, '', m.team); if (!row || !(row[0] in base.MEM)) continue;
          (byCap[row[0]] ||= []).push([m.name, m.nick, m.end, m.plan, m.vids]);
        }
        Object.assign(MEM, byCap);
      }
    }
  }
  for (const x of parseManual(j.pult?.['Цифры капитанов'])) { const row = matchTeam(RT, x.cap, x.team); if (row) apply(row, x.set, 'пульт'); }
  const c = parseClub(j.pult?.['Клуб']); if (c && c.now !== club.now) { club.now = c.now; club.date = c.date; }
  chatOverrides = (j.pult?.['Чаты'] || []).slice(1).filter(r => r[0] && r[1]);
  return { status: 'ok', note: `источников: ${(j.sources || []).length}` };
});

// 2. Админка
await step('admin', async () => {
  const r = await fetchAdmin();
  if (r.status !== 'ok') return r;
  for (const t of r.data.teams) { const row = matchTeam(RT, t.cap, t.team); if (row) apply(row, t.set, 'админка'); }
  if (r.data.members) { club.now = r.data.members; club.date = today(); }
  return { status: 'ok', note: `команд: ${r.data.teams.length}` };
});

// 3. Telegram
let tg = live.tg;
await step('telegram', async () => {
  const r = await pullTelegram(tg); tg = r.state;
  if (r.status !== 'ok') return r;
  const map = chatTeams(tg, RT.map(x => x[1]), chatOverrides);
  const a = activity(tg, map);
  for (const [team, v] of Object.entries(a.byTeam)) { const row = RT.find(x => x[1] === team); if (row && v.ready) apply(row, { 7: v.chat, 6: v.sil }, 'telegram'); }
  Object.assign(MCHAT, a.mchat);
  const ready = Object.values(a.byTeam).filter(v => v.ready).length;
  return { status: 'ok', note: `чатов узнано: ${Object.keys(map).length}, считают молчунов: ${ready}` };
});

// 4. Регата и история
const tot = RT.reduce((a, r) => [a[0] + (r[10] || 0), a[1] + (r[10] || 0) + (r[11] || 0)], [0, 0]);
const clubRenew = 0.58;   // среднее по клубу для команд с малым числом решений (сверено с регатой 06.12)
const { RT: rt, REG } = regatta(RT, clubRenew);
const day = today();
const hist = live.hist || {};
hist[day] = { s: Object.fromEntries(REG.map(r => [r[0], r[2]])), n: club.now, r: tot[1] ? +(tot[0] / tot[1]).toFixed(3) : null };
for (const d of Object.keys(hist).sort().slice(0, -120)) delete hist[d];

const next = { RT: rt, REG, club, MEM, MCHAT, hist, tg, src, changed: changed.slice(0, 50) };
if (await stampOf(core(next), pw) === before) { log('изменений нет'); process.exit(0); }
next.at = Date.now();
next.changedAt = figures(next) !== figures(live) ? next.at : live.changedAt || next.at;
await writeEnc(P.live, next, pw);
log(`сохранено: ${changed.length} изменений цифр`, changed.slice(0, 10).join('; '));
