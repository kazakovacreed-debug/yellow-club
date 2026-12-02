#!/usr/bin/env python3
"""Участники офлайна (100 анкет) → сайт кейсов.

    python3 tools/add_offline100.py      (запускать ПОСЛЕ tools/passport_from_base.py — тот перезаписывает passport.json)

Вход:  data/offline100_src.json          — ниши/сферы новых людей и «было» из анкет и кейсов (собрано вручную 01.12.2026)
       data/offline100_ig_2026-12-01.json — снимок Instagram 01.12.2026: подписчики (как показывает IG: 37K, 1M) и имя профиля
Выход: data/data.json     — новые аккаунты (фото photos/ig/<ник>.jpg) + обновлённые подписчики у тех, кто уже есть
       data/passport.json — новые «было → сейчас» + обновлённое «сейчас»
Повторный запуск ничего не дублирует.
"""
import json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / 'data'


def num(s):
    s = (s or '').replace(' ', '').replace(' ', '')
    m = re.match(r'^([\d.,]+)([KkMm]?)$', s)
    if not m:
        return None
    v, u = m.groups()
    if u:
        return int(float(v.replace(',', '.')) * (1000 if u in 'Kk' else 1_000_000))
    return int(v.replace(',', '').replace('.', ''))


def main():
    src = json.loads((D / 'offline100_src.json').read_text(encoding='utf-8'))
    ig = {r['h']: r for r in json.loads((D / 'offline100_ig_2026-12-01.json').read_text(encoding='utf-8'))}
    now_date = src['nowDate']
    now = {h: num(r['raw']) for h, r in ig.items() if r['st'] == 'ok' and num(r['raw'])}

    data = json.loads((D / 'data.json').read_text(encoding='utf-8'))
    acc = {a['handle'].lower(): a for a in data['accounts']}
    upd = added = 0
    for h, n in now.items():
        if h in acc:
            acc[h]['followers'], acc[h]['checked'] = n, now_date
            upd += 1
    for h, (name, niche, sph, sub) in src['newAccounts'].items():
        if h in acc or h not in now:
            continue
        photo = f'photos/ig/{h}.jpg'
        a = {'handle': h, 'cases': 0, 'niche': niche, 'name': name, 'team': '', 'captain': '', 'followers': now[h],
             'checked': now_date, 'igName': ig[h].get('igName', ''), 'bio': '', 'link': '',
             'photo': photo if (ROOT / photo).exists() else None, 'sph': sph, 'sub': sub, 'src': 'офлайн-100'}
        data['accounts'].append(a)
        acc[h] = a
        added += 1
    (D / 'data.json').write_text(json.dumps(data, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')

    p = json.loads((D / 'passport.json').read_text(encoding='utf-8'))
    items = {i['handle'].lower(): i for i in p['items']}
    pu = pa = 0
    for h, i in items.items():
        if h in now:
            i['now'], i['nowDate'] = now[h], now_date
            pu += 1
    for h, r in src['passport'].items():
        a = acc.get(h, {})
        cur, cur_date = (now[h], now_date) if h in now else (a.get('followers'), a.get('checked'))
        if h in items or not cur:
            continue
        it = {'handle': h, 'before': r['before'], 'after': r.get('after'), 'start': r.get('start'), 'afterDate': r.get('afterDate'),
              'kind': 'анкета офлайна', 'niche': a.get('niche'), 'result': r['src'], 'name': a.get('igName') or a.get('name'),
              'photo': a.get('photo'), 'sph': a.get('sph'), 'sub': a.get('sub'), 'now': cur, 'nowDate': cur_date,
              'public': bool(a.get('photo') and not a.get('gone'))}
        p['items'].append(it)
        items[h] = it
        pa += 1
    p['items'].sort(key=lambda r: -(r.get('now') or r.get('after') or 0))
    m = p['meta']
    m.update({'total': len(p['items']), 'withNow': sum(1 for r in p['items'] if r.get('now')),
              'public': sum(1 for r in p['items'] if r.get('public')),
              'offline100': f'{now_date}: +{pa} из анкет офлайна, «сейчас» обновлено у {pu}'})
    (D / 'passport.json').write_text(json.dumps(p, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(f'аккаунты: +{added}, подписчики обновлены у {upd}; паспорт: +{pa}, «сейчас» обновлено у {pu}; всего в паспорте {m["total"]}, публичных {m["public"]}')


if __name__ == '__main__':
    main()
