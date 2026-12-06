// Админка клуба (newadmin.airat-reels.com → Клуб → Показатели).
// Ждём от разработчиков адрес, который отдаёт JSON по ключу. Секреты: ADMIN_URL, ADMIN_TOKEN.
// Понимаем ответ вида { club: { members: 4253 }, teams: [ { captain, team, people, norm, cases, videos_week, ... } ] }
// — названия полей сопоставляются по списку ниже; если у разработчиков иначе, правится только FIELDS.
import { norm, num } from '../lib.mjs';

const FIELDS = {          // колонка RT ← возможные названия поля
  4: ['people', 'members', 'members_count', 'participants'],
  5: ['norm', 'norm_pct', 'video_norm_pct', 'norm_percent'],
  8: ['videos_week', 'videos', 'reels_week'],
  9: ['cases', 'cases_count'],
  10: ['renewed', 'not_churned', 'prolonged'],
  11: ['churned', 'left'],
};

export async function fetchAdmin() {
  const url = process.env.ADMIN_URL, token = process.env.ADMIN_TOKEN;
  if (!url || !token) return { status: 'off', note: 'админка не подключена (ждём API от разработчиков: ADMIN_URL / ADMIN_TOKEN)' };
  const r = await fetch(url, { headers: { authorization: 'Bearer ' + token, accept: 'application/json' } });
  if (!r.ok) throw new Error('админка: HTTP ' + r.status);
  const j = await r.json();
  const list = Array.isArray(j) ? j : j.teams || j.captains || j.data || [];
  const teams = list.map(t => {
    const set = {};
    for (const [col, names] of Object.entries(FIELDS)) { const k = names.find(n => t[n] != null); if (k) set[col] = num(t[k]); }
    return { cap: t.captain || t.captain_name || t.name || '', team: t.team || t.team_name || t.title || '', set };
  }).filter(t => t.cap || t.team);
  const members = num(j.club?.members ?? j.members_total ?? j.total_members);
  return { status: 'ok', data: { teams, members } };
}

export const matchTeam = (rt, cap, team) =>
  rt.find(r => cap && norm(r[0]) === norm(cap)) || rt.find(r => team && norm(r[1]).replace(/ вк$/, '') === norm(team).replace(/ вк$/, ''));
