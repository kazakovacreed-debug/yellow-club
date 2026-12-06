// «Ход яхты» — оценка команды 0–100. Формула описана на странице (IXF) и сверена с регатой 06.12.2026:
// совпадает по всем 47 командам.
// RT-строка: [капитан, команда, ход, наставник(0/1), людей, %норма, молчат, в чате, роликов/нед, кейсы,
//             не слились, слились, рилсы капитана/нед, подписчики, лучший reels]
export const W = [25, 20, 15, 10, 10, 10, 10];
const cl = x => Math.max(0, Math.min(100, x));
const fl = x => x == null ? null : cl(x);   // точные значения; округляем при показе
const rwNum = v => v == null ? 0 : typeof v === 'number' ? v : parseFloat(String(v)) || 0;

export function components(r, clubRenew = 0.58) {
  const [, , , , ppl, normPct, sil, chat, vid, cas, ren, chu, rw, fol] = r;
  const n = (ren || 0) + (chu || 0);
  const rr = n ? ((ren || 0) + 5 * clubRenew) / (n + 5) : clubRenew;   // мало решений — тянем к среднему
  return [
    fl((rr * 100 - 30) / 50 * 100),                                       // 🔁 остаются: 30% → 0, 80% → 100
    normPct == null ? null : fl((normPct - 10) / 40 * 100),               // 🎬 норма: 10% → 0, 50% → 100
    chat ? fl(((chat - sil) / chat * 100 - 20) / 50 * 100) : null,        // 💬 писали за неделю: 20% → 0, 70% → 100
    ppl ? fl(vid / ppl / 3 * 100) : null,                                 // 📹 3 ролика на человека → 100
    ppl ? fl(cas / ppl * 10 / 3 * 100) : null,                            // 🏆 3 кейса на 10 человек → 100
    fl(rwNum(rw) / 7 * 100),                                              // 🧢 7 рилсов капитана → 100
    fl(fol > 1000 ? Math.log(fol / 1000) / Math.log(300) * 100 : 0),      // ⭐ 1 тыс → 0, 300 тыс → 100 (лог)
  ];
}
export function score(c) {
  let a = 0, w = 0; c.forEach((x, i) => { if (x != null) { a += x * W[i]; w += W[i]; } });
  return w ? Math.round(a / w) : 0;
}
export const shown = c => c.map(x => x == null ? null : Math.round(x));

const pl = (n, one, few, many) => { const a = Math.abs(n) % 100, b = a % 10; return a > 10 && a < 20 ? many : b === 1 ? one : b >= 2 && b <= 4 ? few : many; };
const dec = (x, d = 1) => x.toFixed(d).replace('.', ',');
const kf = n => n >= 1e6 ? dec(n / 1e6) + ' млн' : n >= 1e4 ? Math.round(n / 1e3) + ' тыс' : n >= 1e3 ? dec(n / 1e3) + ' тыс' : String(n);

export function texts(r) {
  const [, team, , , ppl, normPct, sil, chat, vid, cas, ren, chu, rw, fol] = r;
  const vk = /вк/i.test(team);
  return [
    `${ren} не ${pl(ren, 'слился', 'слились', 'слились')} · ${chu} ${pl(chu, 'слился', 'слились', 'слились')}`,
    normPct == null ? 'нет данных' : `${Math.floor(normPct)}% команды с нормой видео`,
    chat ? `${Math.round((chat - sil) / chat * 100)}% писали в чат за неделю` : vk ? 'в ВК, данных нет' : 'нет данных по чату',
    ppl ? `${vid} ${pl(vid, 'ролик', 'ролика', 'роликов')} за неделю · ${dec(vid / ppl)} на человека` : 'нет данных',
    ppl ? `${cas} ${pl(cas, 'кейс', 'кейса', 'кейсов')} · ${dec(cas / ppl * 10)} на 10 человек` : 'нет данных',
    `${rwNum(rw)} ${pl(rwNum(rw), 'рилс', 'рилса', 'рилсов')} у капитана за неделю`,
    `${kf(fol || 0)} ${pl(fol || 0, 'подписчик', 'подписчика', 'подписчиков')} у капитана в Instagram`,
  ];
}

// RT → (RT с пересчитанным ходом, REG по убыванию)
export function regatta(RT, clubRenew) {
  const rt = RT.map(r => { const c = components(r, clubRenew); const x = r.slice(); x[2] = score(c); x._c = c; return x; });
  const reg = rt.map(r => [r[0], r[1], r[2], shown(r._c), texts(r), r[4]]).sort((a, b) => b[2] - a[2] || a[0].localeCompare(b[0], 'ru'));
  rt.sort((a, b) => b[2] - a[2]); rt.forEach(r => delete r._c);
  return { RT: rt, REG: reg };
}
