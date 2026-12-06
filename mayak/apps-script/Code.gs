/**
 * Мост «Пульт Маяка» → робот Маяка.
 * Ставится в Google-таблицу «Пульт Маяка» (Расширения → Apps Script) и работает от имени владельца таблицы,
 * поэтому видит все таблицы, к которым у владельца есть доступ.
 * Отдаёт ТОЛЬКО разрешённые колонки: телефоны, почты, цели, комментарии наружу не уходят.
 *
 * Первый запуск: выбрать функцию setup → «Выполнить». Она создаст листы пульта и ключ доступа (см. журнал).
 * Затем: «Развернуть» → «Новое развёртывание» → тип «Веб-приложение», запуск от «Меня», доступ «Все».
 */

var ALLOWED = ['имя', 'тг ник', 'команда', 'дошёл до чата', 'дошел до чата', 'дата окончания', 'тариф', 'количество роликов'];
var RENEW_ALLOWED = ['капитан', 'команда', 'должно', 'продлилось', 'слилось', '% продлений'];

function setup() {
  var ss = SpreadsheetApp.getActive();
  ensure_(ss, 'Источники', [['Тип', 'Ссылка на таблицу', 'Активно', 'Комментарий'],
    ['продления', 'https://docs.google.com/spreadsheets/d/1WvUYJaFG_HhGEzy5E-xpBd4VGsJfP9qx0a_bK1X9gNI/edit', 'да', 'Продления ноябрь — сейчас на Маяке «слился / не слился» за ноябрь'],
    ['продления', 'https://docs.google.com/spreadsheets/d/1ciG5RLuCad7rmrSoeOWXP5TqNqO9S625GsRRVK1D7aY/edit', 'нет', 'Продления Декабрь — поставь «да», а ноябрю «нет», когда перейдём на декабрь']]);
  ensure_(ss, 'Цифры капитанов', [['Капитан', 'Команда', 'Людей', 'Норма видео %', 'Молчат 7+ дней', 'В чате', 'Роликов за неделю', 'Кейсы', 'Не слились', 'Слились', 'Рилсы капитана за неделю', 'Подписчики капитана', 'Лучший Reels', 'Комментарий']]);
  ensure_(ss, 'Клуб', [['Дата', 'Людей в клубе', 'Комментарий']]);
  ensure_(ss, 'Чаты', [['Название чата в Telegram', 'Команда', 'Комментарий']]);
  var p = PropertiesService.getScriptProperties();
  if (!p.getProperty('KEY')) p.setProperty('KEY', Utilities.getUuid().replace(/-/g, ''));
  Logger.log('Ключ доступа (SHEETS_KEY): ' + p.getProperty('KEY'));
}

function ensure_(ss, name, rows) {
  var sh = ss.getSheetByName(name);
  if (sh) return sh;
  sh = ss.insertSheet(name);
  sh.getRange(1, 1, rows.length, rows[0].length).setValues(rows.map(function (r) { while (r.length < rows[0].length) r.push(''); return r; }));
  sh.getRange(1, 1, 1, rows[0].length).setFontWeight('bold').setBackground('#FFE14D');
  sh.setFrozenRows(1);
  return sh;
}

function doGet(e) {
  var key = PropertiesService.getScriptProperties().getProperty('KEY');
  if (!key || !e || !e.parameter || e.parameter.key !== key) return json_({ ok: false, error: 'нет доступа' });
  try {
    var ss = SpreadsheetApp.getActive(), out = { ok: true, at: new Date().toISOString(), pult: {}, sources: [] };
    ['Цифры капитанов', 'Клуб', 'Чаты'].forEach(function (n) { var sh = ss.getSheetByName(n); if (sh) out.pult[n] = values_(sh); });
    var src = ss.getSheetByName('Источники');
    var rows = src ? values_(src).slice(1) : [];
    rows.forEach(function (r) {
      if (!r[1] || String(r[2]).toLowerCase().indexOf('да') !== 0) return;
      var book = SpreadsheetApp.openByUrl(String(r[1])), s = { type: String(r[0]).toLowerCase(), title: book.getName(), tabs: {} };
      var sheets = book.getSheets(), hasCommon = sheets.some(function (x) { return x.getName() === 'Общий'; });
      sheets.forEach(function (sh) {
        var n = sh.getName(), v = values_(sh);
        if (!v.length) return;
        var hi = headerRow_(v);
        if (hi < 0) return;
        var h = v[hi].map(function (x) { return String(x).toLowerCase().replace(/ё/g, 'е').trim(); });
        var isRenew = h.indexOf('капитан') >= 0, isMembers = h.indexOf('имя') >= 0;
        if (!isRenew && !isMembers) return;
        if (isMembers && hasCommon && n !== 'Общий') return;      // хватает общего листа
        if (/копия/i.test(n)) return;
        var allow = isRenew ? RENEW_ALLOWED : ALLOWED;
        var keep = h.map(function (x, i) { return allow.some(function (a) { return x.indexOf(a.replace(/ё/g, 'е')) === 0; }) ? i : -1; }).filter(function (i) { return i >= 0; });
        s.tabs[n] = v.slice(hi).map(function (row) { return keep.map(function (i) { return row[i]; }); });
      });
      out.sources.push(s);
    });
    return json_(out);
  } catch (err) {
    return json_({ ok: false, error: String(err && err.message || err) });
  }
}

function headerRow_(v) {
  for (var i = 0; i < Math.min(v.length, 5); i++) {
    var low = v[i].map(function (x) { return String(x).toLowerCase().trim(); });
    if (low.indexOf('капитан') >= 0 || low.indexOf('имя') >= 0) return i;
  }
  return -1;
}

function values_(sh) {
  var tz = Session.getScriptTimeZone();
  return sh.getDataRange().getValues().map(function (r) {
    return r.map(function (c) { return c instanceof Date ? Utilities.formatDate(c, tz, 'yyyy-MM-dd') : c; });
  }).filter(function (r) { return r.some(function (c) { return c !== '' && c !== null; }); });
}

function json_(o) { return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON); }
