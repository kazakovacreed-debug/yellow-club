// Проверки без пароля: формула хода на эталонной команде и разбор таблиц.
import assert from 'node:assert/strict';
import { components, score, texts } from './score.mjs';
import { parseRenewals, parseMembers, parseManual } from './sources/sheets.mjs';

// эталон из регаты 06.12.2026
const r = ['Капитан', 'Контент банда', 0, 0, 42, 35.7, 18, 42, 149, 8, 6, 0, 10, 3636, 87200];
assert.deepEqual(components(r).map(Math.floor), [100, 64, 74, 100, 63, 100, 22]);
assert.equal(score(components(r).map(Math.floor)), 77);
assert.equal(texts(r)[0], '6 не слились · 0 слились');
// чат в ВК — компонент пропускается, вес делится на остальные
assert.equal(components(['К', 'Команда (ВК)', 0, 0, 50, 29.4, null, null, 188, 4, 3, 0, 9, 20400])[2], null);

assert.deepEqual(parseRenewals([['Капитан', 'Команда', 'Должно продлиться', 'Продлилось', 'Слилось'], ['Аня', 'Ракеты', 10, 6, '3']]),
  [{ cap: 'Аня', team: 'Ракеты', ren: 6, chu: 3 }]);
const m = parseMembers([['имя', 'ТГ ник/', 'команда', 'дошёл до чата с капитаном', 'дата окончания клуба', 'тариф', 'количество роликов'], ['Оля', 'olya', 'Ракеты', 'Да', '2027-01-15', '3 месяца', 12]]);
assert.equal(m[0].nick, '@olya'); assert.equal(m[0].vids, 12); assert.equal(m[0].inChat, true);
assert.deepEqual(parseManual([['Капитан', 'Команда', 'Людей', 'Кейсы'], ['Аня', 'Ракеты', '', 7]])[0].set, { 9: 7 });
console.log('✓ все проверки прошли');
