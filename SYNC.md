# Синхронизация сайта кейсов с view.airat-reels.ru

Где правим: этот репозиторий, папка `k-926ec147569d/` → https://kazakovacreed-debug.github.io/yellow-club/k-926ec147569d/

Куда выкладываем: страница «Айрат — Жёлтый клуб · сторис 29.11» в analytics.airat-reels.com → «Страницы»
- адрес для людей: https://view.airat-reels.ru/yellow-stories-2911/
- id страницы: `f4f4ab6a-546b-48c5-87cc-83b64cb58e4c`

## Как править (с 01.12.2026)

`k-926ec147569d/index.html` собирается скриптом — руками его не править.

- разметка, стили, скрипты → `k-926ec147569d/src/template.html`
- данные → `k-926ec147569d/data/data.json` (кейсы, аккаунты, ролики, цифры), `rev.json` (отзывы по нику), `wall.json` (полотно сообщений)
- собрать: `python3 k-926ec147569d/build.py` → обновит `index.html`
- проверить перед коммитом: `python3 k-926ec147569d/build.py --check`

Коммитим всё вместе: исходники и собранный `index.html` (его читают GitHub Pages и скрипт выкладки ниже).

## Как устроено

На view.airat-reels.ru лежит только `index.html`, в котором относительные пути к картинкам и шрифтам
(`photos/…`, `fonts/…`, `logo-yellow-club.png`) заменены на полные ссылки на GitHub Pages,
и убрана ссылка «Вариант Б →». Фото и шрифты грузятся с GitHub, поэтому новые фото
достаточно закоммитить сюда — перезаливать их на view.airat-reels.ru не нужно.

## Как обновить (1 минута)

1. Закоммитить и запушить изменения сюда, дождаться публикации GitHub Pages (~1 мин).
2. Войти в analytics.airat-reels.com, открыть любую страницу админки и выполнить в консоли:

```js
const ID = 'f4f4ab6a-546b-48c5-87cc-83b64cb58e4c';
const BASE = 'https://kazakovacreed-debug.github.io/yellow-club/k-926ec147569d/';
let t = await (await fetch(BASE + 'index.html?x=' + Date.now())).text();
t = t.replace(/(["'(])(photos\/|fonts\/|logo-yellow-club\.png)/g, (m, q, p) => q + BASE + p)
     .replace('<a href="variant-b.html" style="color:var(--purple)">Вариант Б →</a>', '');
const r = await fetch(`/api/v1/admin/pages/${ID}/files?path=index.html`, {
  method: 'PUT', credentials: 'include',
  headers: { 'Content-Type': 'application/octet-stream', 'X-Pages-Via': 'upload' },
  body: new TextEncoder().encode(t) });
r.status; // 200 — выложено
```

Важно (с 30.11.2026): API принимает файл только как `application/octet-stream` (байты).
С `text/html` отвечает 400 «… is not valid JSON».

Правки делаем только здесь, в репозитории: ручные правки index.html на view.airat-reels.ru
следующая синхронизация затрёт.

## Полная автоматика

API страниц принимает только вход через браузер (cookie). Чтобы GitHub сам выкладывал сайт после
каждого коммита, нужен API-ключ или вебхук для деплоя от разработчика аналитики.
