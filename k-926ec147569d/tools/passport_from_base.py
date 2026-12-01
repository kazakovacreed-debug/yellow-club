#!/usr/bin/env python3
"""Паспорт кейсов «до → после» из «База учеников.xlsx» (архив Айрата, Drive «ДЛЯ НАСТИ»).

    python3 tools/passport_from_base.py "<путь>/База учеников.xlsx"   → data/passport.json

Берём кейсы, где подписчики «было → стало» записаны про самого участника:
  • шаблон капитанов: «Подписчики было: N» / «Подписчики стало: M» + ник Instagram;
  • рассказ от первого лица: «я выросла / блог вырос … с N до M подписчиков» + ник Instagram в тексте.
Анонсы эфиров, цели («хочу с 1к до 10к») и чужие результаты отбрасываются.
«Сейчас» — подписчики из data/data.json (снимок Instagram 27–29.11.2026), если человек есть на сайте.
Сырых текстов, телефонов, возраста и городов в выход не пишем. Нужен openpyxl.
"""
import json, re, sys
from pathlib import Path
import openpyxl

ROOT = Path(__file__).resolve().parent.parent
NUM = r'(\d[\d\s ]*(?:[.,]\d+)?\s*(?:к|k|тыс\.?|тысяч\w*|млн)?)'


def num(s):
    s = s.lower().replace(' ', '').replace(' ', '')
    m = re.match(r'(\d+(?:[.,]\d+)?)(к|k|тыс\.?|тысяч\w*|млн)?', s)
    if not m:
        return None
    raw, unit = m.group(1), m.group(2) or ''
    if not unit and re.fullmatch(r'\d{1,3}[.,]\d{3}', raw):
        return int(raw.replace('.', '').replace(',', ''))
    v = float(raw.replace(',', '.'))
    if unit.startswith(('к', 'k', 'тыс')):
        v *= 1000
    if unit.startswith('млн'):
        v *= 1e6
    return int(v)


def ig_of(t):
    m = re.search(r'instagram\.com/([A-Za-z0-9._]{2,30})', t) or \
        re.search(r'(?:instagram|inastagram|инстаграм|инст\w*)\s*[:(]?\s*(?:ник\s*)?[:(]?\s*@([A-Za-z0-9._]{2,30})', t, re.I)
    h = m.group(1).lower().strip('.') if m else None
    return None if h in (None, 'reel', 'reels', 'p', 'stories', 'accounts', 'share', 'explore') else h


def date_ru(s):
    m = re.search(r'(\d{1,2})[./](\d{1,2})[./](\d{2,4})', s or '')
    if not m:
        return None
    d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
    y = y + 2000 if y < 100 else y
    return f'{y:04d}-{mo:02d}-{d:02d}' if 1 <= mo <= 12 and 1 <= d <= 31 and 2020 <= y <= 2027 else None


def main(xlsx):
    wb = openpyxl.load_workbook(xlsx, read_only=True)
    rows = list(wb['Кейсы'].iter_rows(values_only=True))
    head, rows = rows[0], [dict(zip(rows[0], r)) for r in rows[1:]]
    found = []
    for c in rows:
        t = c['Текст кейса'] or ''
        a = b = None
        m1 = re.search(r'подписчик\w*\s*было\s*[:\-–—]?\s*' + NUM, t, re.I)
        m2 = re.search(r'подписчик\w*\s*стало\s*[:\-–—]?\s*' + NUM, t, re.I)
        if m1 and m2:
            a, b, kind = num(m1.group(1)), num(m2.group(1)), 'шаблон капитана'
        else:
            m = re.search(r'(?:я\s+)?(?:вырос\w*|блог\s+вырос\w*)[^.!?\n]{0,60}?с\s*' + NUM + r'\s*до\s*' + NUM + r'\s*(?:тыс\w*\s*)?подписчик', t, re.I)
            if not m:
                continue
            a, b, kind = num(m.group(1)), num(m.group(2)), 'рассказ участника'
        h = ig_of(t)
        if not h or a is None or b is None or b <= a or b < 300:
            continue
        niche = re.search(r'ниша\s*[:\-]\s*([^\n]{2,80})', t, re.I)
        res = re.search(r'коротко[^:\n]*[:\-]\s*([^\n]{5,220})', t, re.I)
        found.append({
            'handle': h, 'before': a, 'after': b,
            'start': date_ru((re.search(r'начала\s*обучени[^\n]{0,30}', t, re.I) or [''])[0]),
            'afterDate': str(c['Дата'])[:10], 'kind': kind,
            'niche': niche.group(1).strip(' .') if niche else None,
            'result': res.group(1).strip() if res else None,
        })
    # один человек — один паспорт: самый свежий кейс
    best = {}
    for r in found:
        if r['handle'] not in best or r['afterDate'] > best[r['handle']]['afterDate']:
            best[r['handle']] = r
    site = {a['handle'].lower(): a for a in json.loads((ROOT / 'data' / 'data.json').read_text(encoding='utf-8'))['accounts']}
    out = []
    for h, r in best.items():
        a = site.get(h)
        if a:
            r.update({'name': a.get('igName') or a.get('name'), 'photo': a.get('photo'), 'sph': a.get('sph'), 'sub': a.get('sub'),
                      'niche': r['niche'] or a.get('niche'), 'now': a.get('followers'), 'nowDate': a.get('checked'), 'public': bool(a.get('photo') and not a.get('gone'))})
        else:
            r.update({'public': False})
        out.append(r)
    out.sort(key=lambda r: -(r.get('now') or r['after']))
    meta = {'source': 'База учеников.xlsx (архив Айрата 2021–2026), лист «Кейсы»', 'built': __import__('datetime').date.today().isoformat(),
            'total': len(out), 'withNow': sum(1 for r in out if r.get('now')), 'public': sum(1 for r in out if r['public'])}
    (ROOT / 'data' / 'passport.json').write_text(json.dumps({'meta': meta, 'items': out}, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(json.dumps(meta, ensure_ascii=False))


if __name__ == '__main__':
    main(sys.argv[1])
