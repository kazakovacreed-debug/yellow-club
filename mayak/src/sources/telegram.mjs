// Telegram: бот, добавленный в чаты команд, видит, кто и когда пишет.
// Отсюда — молчуны (не пишут 7+ дней), «писали в чат за неделю» и дата последнего сообщения по нику.
// Секрет: TG_BOT_TOKEN. В @BotFather у бота: /setprivacy → Disable (иначе он не видит сообщения).
// Бот хранит обновления 24 часа, поэтому робот забирает их каждый час.
import { norm, log } from '../lib.mjs';

const DAY = 864e5;

async function api(token, method, params = {}) {
  const r = await fetch(`https://api.telegram.org/bot${token}/${method}`, {
    method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(params),
  });
  const j = await r.json();
  if (!j.ok) throw new Error(`telegram ${method}: ${j.description || r.status}`);
  return j.result;
}

// state = { offset, since, chats: { [id]: { title, count, countAt, seen: { [uid]: { u, last } } } } }
export async function pullTelegram(state) {
  const token = process.env.TG_BOT_TOKEN;
  if (!token) return { status: 'off', note: 'бот не подключён (нет TG_BOT_TOKEN)', state };
  const st = state || { offset: 0, since: Date.now(), chats: {} };
  let n = 0;
  for (let round = 0; round < 20; round++) {
    const ups = await api(token, 'getUpdates', { offset: st.offset, limit: 100, timeout: 0, allowed_updates: ['message', 'edited_message', 'chat_member', 'my_chat_member'] });
    if (!ups.length) break;
    for (const u of ups) {
      st.offset = u.update_id + 1;
      const m = u.message || u.edited_message;
      const chat = m?.chat || u.chat_member?.chat || u.my_chat_member?.chat;
      if (!chat || chat.type === 'private') continue;
      const c = st.chats[chat.id] ||= { title: chat.title, seen: {}, first: Date.now() };
      c.title = chat.title;
      if (m?.from && !m.from.is_bot) {
        const s = c.seen[m.from.id] ||= {};
        s.u = m.from.username ? '@' + m.from.username : '';
        s.last = Math.max(s.last || 0, m.date * 1000);
        n++;
      }
    }
  }
  // численность чатов — раз в сутки
  for (const [id, c] of Object.entries(st.chats)) {
    if (c.countAt && Date.now() - c.countAt < DAY) continue;
    try { c.count = await api(token, 'getChatMemberCount', { chat_id: id }); c.countAt = Date.now(); } catch (e) { c.error = e.message; }
  }
  // старше 60 дней — забываем
  for (const c of Object.values(st.chats)) for (const [uid, s] of Object.entries(c.seen)) if (Date.now() - s.last > 60 * DAY) delete c.seen[uid];
  log(`telegram: ${n} новых сообщений, чатов ${Object.keys(st.chats).length}`);
  return { status: 'ok', state: st };
}

// чат → команда: сначала лист «Чаты» пульта, потом по названию
export function chatTeams(state, teams, overrides = []) {
  const ov = new Map(overrides.map(([t, team]) => [norm(t), team]));
  const res = {};
  for (const [id, c] of Object.entries(state?.chats || {})) {
    let team = ov.get(norm(c.title));
    if (!team) {
      const t = norm(c.title);
      team = teams.map(x => [x, norm(x.replace(/\(вк\)/i, ''))]).filter(([, k]) => k.length > 3 && t.includes(k)).sort((a, b) => b[1].length - a[1].length)[0]?.[0];
    }
    if (team) res[id] = team;
  }
  return res;
}

// по команде: { chat, sil, ready } — ready, когда бот смотрит чат 7+ дней
export function activity(state, chatTeam) {
  const out = {}, now = Date.now(), mchat = {};
  for (const [id, team] of Object.entries(chatTeam)) {
    const c = state.chats[id];
    const active = Object.values(c.seen).filter(s => now - s.last <= 7 * DAY).length;
    const chat = Math.max((c.count || 0) - 1, active);              // минус сам бот
    out[team] = { chat, sil: Math.max(chat - active, 0), ready: now - (c.first || now) >= 7 * DAY };
    for (const s of Object.values(c.seen)) if (s.u) mchat[s.u.toLowerCase()] = new Date(s.last + 3 * 3600e3).toISOString().slice(0, 10);
  }
  return { byTeam: out, mchat };
}
