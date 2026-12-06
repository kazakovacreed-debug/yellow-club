# Синхронизация сайта кейсов с view.airat-reels.ru

Где правим: этот репозиторий, папка `k-926ec147569d/` → https://kazakovacreed-debug.github.io/yellow-club/k-926ec147569d/

Куда выкладываем: страница «Айрат — Жёлтый клуб · сторис 29.11» в analytics.airat-reels.com → «Страницы»
- адрес для людей: https://view.airat-reels.ru/yellow-stories-2911/
- id страницы: `f4f4ab6a-546b-48c5-87cc-83b64cb58e4c`

## Три сайта из одного исходника (с 01.12.2026, версия 2.0)

| Сайт | Файл в `k-926ec147569d/` | Из чего собирается | Где живёт |
|---|---|---|---|
| Исходник v1.0 (заморожен) | `index.html` | `src/template.html` | только Pages (на view заменён внешней 01.12.2026) |
| Внешняя, продающая (шапка профиля Айрата, сторис) | `external.html` | `src/site.html` + `config/external.json` | **view.airat-reels.ru/yellow-stories-2911** (с 01.12.2026) + запасная копия на Pages |
| Внутренняя, для клубчан | `club-90ad70d13c.html` | `src/site.html` + `config/internal.json` | только Pages, по секретной ссылке |

Внешняя: первый экран — сфера лиц + Айрат + миссия + оплата, соцсети вместо «только Instagram»,
никаких переходов в соцсети (профили — «скрином», ролики — на весь экран внутри сайта),
в данных нет капитанов, команд, наставников и ссылок на чаты (сборка это проверяет).
Внутренняя: всё кликабельно, вместо жёлтой бегущей строки — бегущая лента лиц.

## Как править

Собранные `.html` руками не править.

- общий дизайн обеих версий → `k-926ec147569d/src/site.html`;
  блок только для одной версии: `<!--@if external--> … <!--@endif-->`, в JS: `/*@if internal*/ … /*@endif*/`
- тексты/метки, отличающиеся у версий → `k-926ec147569d/config/*.json`
- данные → `k-926ec147569d/data/data.json` (кейсы, аккаунты, ролики, цифры), `rev.json` (отзывы по нику), `wall.json` (полотно сообщений)
- собрать: `python3 k-926ec147569d/build.py`
- проверить перед коммитом: `python3 k-926ec147569d/build.py --check`

Коммитим всё вместе: исходники и собранные файлы (их читают GitHub Pages и скрипт выкладки ниже).

## Как устроено

На view.airat-reels.ru лежит только `index.html`, в котором относительные пути к картинкам и шрифтам
(`photos/…`, `fonts/…`, `logo-yellow-club.png`) заменены на полные ссылки на GitHub Pages,
и убрана ссылка «Вариант Б →». Фото, видеоотзывы (`video/`) и шрифты грузятся с GitHub, поэтому новые фото
достаточно закоммитить сюда — перезаливать их на view.airat-reels.ru не нужно.

## Как обновить (1 минута)

1. Закоммитить и запушить изменения сюда, дождаться публикации GitHub Pages (~1 мин).
2. Войти в analytics.airat-reels.com (в том же браузере, где выполняется скрипт), открыть любую страницу админки и выполнить в консоли:

```js
// yellow-stories-2911 = внешняя версия (с 01.12.2026). Откатить на v1.0: FILE = 'index.html'
const ID = 'f4f4ab6a-546b-48c5-87cc-83b64cb58e4c', FILE = 'external.html';
const BASE = 'https://kazakovacreed-debug.github.io/yellow-club/k-926ec147569d/';
let t = await (await fetch(BASE + FILE + '?x=' + Date.now())).text();
t = t.replace(/(["'(])(photos\/|fonts\/|video\/|logo-yellow-club\.png)/g, (m, q, p) => q + BASE + p)
     .replace('<a href="variant-b.html" style="color:var(--purple)">Вариант Б →</a>', '');
const r = await fetch(`/api/v1/admin/pages/${ID}/files?path=index.html`, {
  method: 'PUT', credentials: 'include',
  headers: { 'Content-Type': 'application/octet-stream', 'X-Pages-Via': 'upload' },
  body: new TextEncoder().encode(t) });
r.status; // 200 — выложено
```

Важно (с 30.11.2026): API принимает файл только как `application/octet-stream` (байты).
С `text/html` отвечает 400 «… is not valid JSON».

Правки делаем только здесь, в репозитории: ручные правки на view.airat-reels.ru
следующая синхронизация затрёт.

## Полная автоматика

API страниц принимает только вход через браузер (cookie). Чтобы GitHub сам выкладывал сайт после
каждого коммита, нужен API-ключ или вебхук для деплоя от разработчика аналитики.

# Маяк (mk-f10440b722) — собирается роботом, руками не править

С 06.12.2026 страница `mk-f10440b722/index.html` **собирается автоматически** из папки `mayak/`
(робот `.github/workflows/mayak.yml` каждый час подтягивает живые данные и пересобирает её).
Если править `mk-f10440b722/index.html` напрямую, робот через час перезапишет правку.

Как править Маяк: `cd mayak && npm run open` → правка `.local/app.html` (код) или `.local/base.json` (данные)
→ `npm run seal && npm run build` → коммит `mayak/` и `mk-f10440b722/index.html`. Подробно — `mayak/README.md`.
