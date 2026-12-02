#!/usr/bin/env python3
"""Скрины профилей «было» из архива чатов Айрата → паспорт кейсов.

    python3 tools/add_archive_shots.py <папка архива> [База_ДО_ПОСЛЕ.xlsx]

В папке архива: photos/ (распакованные tg_photos_*.zip), ocr/ (текст каждого скрина, tesseract rus+eng),
raw/tg_part*.json (переписка — из неё дата сообщения со скрином).

Что делает:
  • находит скрины шапки профиля Instagram, на которых виден ник участника с сайта (паспорт + аккаунты);
  • из нескольких скринов человека берёт тот, где подписчиков меньше всего (самый ранний «было»);
  • вырезает шапку профиля → photos/before/<ник>.jpg;
  • у участника паспорта без скрина ставит скрин и цифру с него; нового участника добавляет
    (на внешний сайт — только с согласием из анкеты бота, иначе public=false), если «сейчас» больше «было» хотя бы вдвое.
Участников, у которых скрин уже есть, не трогает.
"""
import json, re, sys, glob, os, subprocess, datetime
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
ARCH = Path(sys.argv[1])
BASE = Path(sys.argv[2]) if len(sys.argv) > 2 else None  # База_ДО_ПОСЛЕ.xlsx: согласие на публикацию из анкет бота
# скрины, которые не годятся: коллаж из нескольких скринов, скрин внутри скрина, чужой профиль
SKIP = {'elena.placeguide', 'irina_matemat', 'marinelasaiapin', 'olga.bogdanova.design', 'oliya_expert', 'vyazanie_arm', 'fateeva_magic', 'natadecoradora',
        'aleksej_travel_adv', 'ilnar_gi', 'sharing', 'thoughts', 'lifestyle', 'creator', 'recipes', 'cooking', 'curious', 'working'}
PASS = ROOT / 'data' / 'passport.json'
DATA = ROOT / 'data' / 'data.json'


def norm(l):
    l = l.lower()
    l = re.sub(r'(т|t)(ы|b[iі1l]|bi)(с|c)\.?', 'тыс', l)
    return l


def nums(l):
    toks = re.findall(r'\d+(?:[.,]\d+)*|тыс|млн|(?<=\d)k\b', l)
    out = []
    for t in toks:
        if t in ('тыс', 'k') and out and out[-1][1] is None: out[-1] = (out[-1][0], 1e3)
        elif t == 'млн' and out and out[-1][1] is None: out[-1] = (out[-1][0], 1e6)
        elif t[0].isdigit(): out.append((t, None))
    vals = []
    for t, mul in out:
        try:
            if mul: vals.append(int(float(t.replace(',', '.')) * mul))
            elif re.fullmatch(r'\d{1,3}([,.]\d{3})+', t): vals.append(int(re.sub(r'[,.]', '', t)))
            else: vals.append(int(float(t.replace(',', '.'))))
        except ValueError: pass
    if len(vals) == 4:
        for i in range(3):
            a, b = out[i][0], out[i + 1][0]
            if re.fullmatch(r'\d{1,3}', a) and re.fullmatch(r'\d{3}', b) and out[i][1] is None:
                vals = vals[:i] + [int(a + b)] + vals[i + 2:]; break
    return vals


def followers(txt):
    L = [norm(l) for l in txt.split('\n') if l.strip()]
    if not re.search(r'публикац.{0,40}подписчик|posts.{0,30}followers', ' '.join(L)):
        return None
    if re.search(r'статистика|последние \d+ дн|обзор|прирост', ' '.join(L)):
        return None
    for i, l in enumerate(L):
        if re.search(r'подписчик|followers', l):
            for j in (i - 1, i - 2):
                if j >= 0:
                    v = nums(L[j])
                    if len(v) >= 3: return v[-2]
            v = nums(l)
            if len(v) >= 3: return v[1]
    return None


def msg_dates():
    d = {}
    for f in glob.glob(str(ARCH / 'raw' / 'tg_part*.json')):
        for c in json.load(open(f))['chats']:
            for m in c['msgs']:
                d[f"{c['id']}_{m['i']}"] = datetime.datetime.fromtimestamp(int(m['d'])).strftime('%Y-%m-%d')
    return d


def crop(src, handle, out):
    """Шапка профиля: от строки с ником (или верха) до строки «публикации подписчики» + описание."""
    tsv = subprocess.run(['tesseract', src, '-', '-l', 'rus+eng', 'tsv'], capture_output=True, text=True,
                         env={**os.environ, 'OMP_THREAD_LIMIT': '1'}).stdout.splitlines()[1:]
    words = [r.split('\t') for r in tsv if len(r.split('\t')) == 12 and r.split('\t')[11].strip()]
    im = Image.open(src).convert('RGB'); W, H = im.size
    top = 0; lab = None
    for w in words:
        t = w[11].lower(); y = int(w[7]); h = int(w[9])
        if handle[:8] in t and top == 0 and y < H * 0.6: top = max(0, y - h * 2)
        if lab is None and re.search(r'подписчик|followers', t): lab = y + h
    if lab is None: lab = int(H * 0.35)
    if top > lab: top = 0
    bottom = min(H, lab + int(W * 0.35))
    top = max(0, min(top, lab - int(W * 0.45)))
    im.crop((0, top, W, bottom)).save(out, quality=88)


TAILS = ('vye', 'vy', 've', 'vs', 'ye', 'ys', 'yv', 'yy', 'v', 'y')


def fz(x):
    return re.sub(r'[._]', '', x.translate(str.maketrans('1i|0', 'lllo')))


def main():
    P = json.loads(PASS.read_text(encoding='utf-8'))
    D = json.loads(DATA.read_text(encoding='utf-8'))
    items = {r['handle'].lower(): r for r in P['items']}
    acc = {a['handle'].lower(): a for a in D['accounts'] if not a.get('gone')}
    sys.path.insert(0, str(ROOT / 'tools'))
    from add_apify import sphere
    for f in glob.glob(str(ROOT / 'data' / 'apify_ig_*.json')):  # аккаунты, проверенные через Apify
        for a in json.load(open(f)):
            if a['handle'].lower() not in acc:
                sph, sub = sphere(a.get('igName'), a.get('bio'))
                acc[a['handle'].lower()] = {**a, 'sph': sph, 'sub': sub, 'photo': None, 'fromApify': True}
    handles = sorted({*items, *acc}, key=len, reverse=True)
    handles = [h for h in handles if len(h) >= 5]
    dates = msg_dates()
    cand = {}
    for f in glob.glob(str(ARCH / 'ocr' / '*.txt')):
        t = open(f).read()
        n = followers(t)
        if n is None: continue
        # ник профиля — в шапке скрина (до строки «публикации / подписчики»); ниже идут описание и «Подписаны: …» с чужими никами
        lines = [l for l in t.lower().split('\n') if l.strip()]
        cut = next((i for i, l in enumerate(lines) if re.search(r'публикац|подписчик|posts|followers', l)), len(lines))
        tl = '\n'.join(lines[:cut + 1])
        hit = next((h for h in handles if re.search(r'(?<![a-z0-9._])' + re.escape(h) + r'(?![a-z0-9_])', tl)), None)
        if not hit:  # ник с ошибкой распознавания: l/1/i/|, o/0, без точек и подчёркиваний
            raw = re.findall(r'[a-z0-9._|]{5,}', tl)
            # у своего профиля рядом с ником стрелка «⌄» — распознаётся как прилипшие v / y / ye
            raw += [x[:-len(t)] for x in raw for t in TAILS if x.endswith(t) and len(x) - len(t) >= 5]
            toks = {fz(x) for x in raw}
            hit = next((h for h in handles if len(h) >= 7 and fz(h) in toks), None)
        if hit: cand.setdefault(hit, []).append((n, Path(f).stem))
    consent = set()
    if BASE:
        import openpyxl
        ws = openpyxl.load_workbook(BASE, read_only=True)['ДО-ПОСЛЕ']
        rows = ws.iter_rows(values_only=True); H = next(rows); ci, cc = H.index('Instagram'), H.index('Согласие на публикацию')
        consent = {str(r[ci] or '').lstrip('@').lower() for r in rows if r[cc] == 'да'}
    added = upd = skipped = 0
    (ROOT / 'photos' / 'before').mkdir(exist_ok=True)
    dated = 0
    for h, cs in cand.items():  # дата «было» у уже добавленных скринов из архива
        it = items.get(h)
        if it and it.get('beforeSrc') == 'архив чатов Айрата' and not it.get('start'):
            st = it.get('beforeFile') or next((s for n, s in sorted(cs) if n == it.get('before')), None)
            if st and dates.get(st): it['start'] = dates[st]; it['beforeFile'] = st; dated += 1
    for h, cs in cand.items():
        it = items.get(h)
        if h in SKIP or (it and it.get('beforeImg')): continue
        a = acc.get(h)
        now = (it or {}).get('now') or (a or {}).get('followers')
        nowDate = (it or {}).get('nowDate') or (a or {}).get('checked')
        n, stem = min(cs)
        if not now or n * 2 > now: skipped += 1; continue
        src = next(iter(glob.glob(str(ARCH / 'photos' / (stem + '.*')))), None)
        if not src: continue
        out = ROOT / 'photos' / 'before' / (h + '.jpg')
        crop(src, h, str(out))
        date = dates.get(stem)
        shot = {'before': n, 'kind': 'скрин', 'beforeImg': f'photos/before/{h}.jpg', 'beforeSrc': 'архив чатов Айрата', 'beforeFile': stem}
        if date: shot['start'] = date
        if it:
            it.update(shot); upd += 1
        else:
            P['items'].append({'handle': a['handle'], 'start': date, 'after': None, 'afterDate': None, 'now': now, 'nowDate': nowDate,
                               'niche': a.get('niche'), 'result': None, 'name': a.get('igName') or a.get('name'), 'photo': a.get('photo'),
                               'sph': a.get('sph'), 'sub': a.get('sub'), 'public': h in consent,
                               **({'igName': a.get('igName'), 'bio': a.get('bio')} if a.get('fromApify') else {}), **shot})
            added += 1
    P['meta']['screens'] = sum(1 for r in P['items'] if r.get('beforeImg'))
    P['meta']['total'] = len(P['items'])
    P['meta']['archiveShots'] = f'{datetime.date.today().isoformat()}: скрин «было» из архива чатов — {upd} обновлено, {added} новых'
    PASS.write_text(json.dumps(P, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(f'скринов-кандидатов: {len(cand)} ников; дата «было» проставлена {dated}; обновлено {upd}, добавлено {added}, пропущено (рост меньше ×2 или нет «сейчас») {skipped}')


main()
