// Перепроверка подписчиков: запускать во встроенном браузере на вкладке https://www.instagram.com/ (Настя там вошла).
// Точный API (web_profile_info) Instagram с 02.12.2026 не отдаёт — читаем строку из шапки профиля: «81K Followers», «2,032 Followers», «2M Followers».
// 1) window.__igHandles = [...]  — список из `python3 tools/followers_refresh.py handles`
// 2) вставить этот файл целиком — запускается в фоне, ~2 с на ник (~30 минут на 900)
// 3) прогресс: window.__ig.done + '/' + window.__ig.total ; стоп: window.__igStop = true
// 4) когда window.__ig.finished === true: JSON.stringify(window.__ig.res) → results.json → followers_refresh.py apply
//    res: {"ник": "81K" | "2,032" | "2M" | null}
(() => {
  const H = window.__igHandles || [];
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const st = (window.__ig = { total: H.length, done: 0, res: {}, errors: 0, finished: false });
  window.__igStop = false;
  (async () => {
    for (let i = 0; i < H.length && !window.__igStop; i++) {
      const h = H[i];
      try {
        const r = await fetch(`/${encodeURIComponent(h)}/`, { credentials: 'include', headers: { 'Accept-Language': 'en-US,en;q=0.9' } });
        if (r.status === 429) { await sleep(120000); i--; continue; }   // Instagram просит подождать
        const t = r.ok ? await r.text() : '';
        const m = t.match(/<meta[^>]+property="og:description"[^>]+content="([\d.,]+[KM]?) Followers/);
        st.res[h] = m ? m[1] : null;
        if (!m) st.errors++;
      } catch (e) { st.res[h] = null; st.errors++; }
      st.done = i + 1;
      await sleep(1500 + Math.random() * 1000);
    }
    st.finished = true;
  })();
  return `запущено: ${H.length} ников`;
})();
