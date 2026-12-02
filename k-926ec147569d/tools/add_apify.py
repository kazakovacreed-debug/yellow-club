#!/usr/bin/env python3
"""Подписчики «сейчас» из Apify (Instagram Profile Scraper) → паспорт кейсов «было → стало».

    python3 tools/add_apify.py <выгрузка Apify .json> <База_ДО_ПОСЛЕ.xlsx>

Выгрузка Apify сохраняется в data/apify_ig_<дата>.json (только нужные поля: ник, подписчики, имя, описание).
В паспорт добавляются участники из анкет бота «Точка А → Точка Б», которых ещё нет на сайте:
  «было» — точка 0 из анкеты (со слов участника, дата анкеты), «сейчас» — Instagram на дату выгрузки Apify;
  только рост от ×2 и только с согласием на публикацию. Скрины «было» из архива чатов добавляет
  tools/add_archive_shots.py — он читает тот же data/apify_ig_*.json как список аккаунтов.
"""
import json, re, sys, glob
from datetime import date
from pathlib import Path
import openpyxl

ROOT = Path(__file__).resolve().parent.parent
# ники, которые выделились из анкеты с ошибкой (ссылка на ролик, обрывок ника) — чужие аккаунты
BAD = {'reel', 'reels', 'olga_', '_100k', 'li', 'stories', 'explore',
       'sharing', 'thoughts', 'lifestyle', 'creator', 'recipes', 'cooking', 'curious', 'working'}  # слова из интерфейса Instagram
PASS = ROOT / 'data' / 'passport.json'

SUBS = [  # (слова в нише/имени/описании, сфера, подсфера) — первое совпадение
    (r'маникюр|ногт|бров|ресниц|lash|nail|педикюр', 'beauty', 'Ногти, брови, ресницы'),
    (r'визаж|макияж|makeup|перманент', 'beauty', 'Макияж и визаж'),
    (r'волос|парикмах|колорист|hair|барбер|стрижк', 'beauty', 'Волосы'),
    (r'космет|skin|уход за лиц|эстетист', 'beauty', 'Косметологи и уход'),
    (r'стилист|мода|одежд|fashion|шопинг|шоппинг|гардероб', 'beauty', 'Стилисты и мода'),
    (r'массаж|остеопат|телесн|фейсфитнес|фейспласт', 'health', 'Массаж и тело'),
    (r'нутрици|диетол|питани|похуд|зож', 'health', 'Питание и похудение'),
    (r'фитнес|тренер|спорт|танц|пилатес|растяжк|stretch|fitness', 'health', 'Фитнес и спорт'),
    (r'йог|медитац|дыхан|цигун', 'health', 'Йога и практики'),
    (r'врач|доктор|стомат|медиц|здоров|подолог|гинеколог', 'health', 'Врачи и здоровье'),
    (r'психолог|психотерап|гештальт', 'mind', 'Психологи'),
    (r'таро|астролог|нумерол|эзотер|руны|дизайн человека|human design|энергопракт', 'mind', 'Эзотерика, таро, нумерология'),
    (r'отношен|сексол|семейн', 'mind', 'Отношения и семья'),
    (r'коуч|саморазвит|мотивац|наставни', 'mind', 'Коучи и саморазвитие'),
    (r'торт|десерт|кондит|выпечк|пекар|сладост|cake', 'food', 'Торты и десерты'),
    (r'ресторан|кафе|кофейн|бар\b|фуд', 'food', 'Рестораны и фуд-бизнес'),
    (r'рецепт|кулинар|кухн|повар|готовлю|еда|food', 'food', 'Рецепты и домашняя кухня'),
    (r'недвиж|риелтор|риэлтор|ипотек|новострой', 'home', 'Недвижимость'),
    (r'интерьер|декоратор интерьер', 'home', 'Дизайн интерьера'),
    (r'сад|дача|растен|огород|питомник', 'home', 'Сад, дача, растения'),
    (r'ремонт|строит|отделк|мебел', 'home', 'Ремонт и стройка'),
    (r'украшен|ювелир|бижут', 'handmade', 'Украшения'),
    (r'вязан|игрушк|амигуруми|крючк', 'handmade', 'Вязание и игрушки'),
    (r'свеч|мыло|мыловар|аромат', 'handmade', 'Свечи, мыло и аромат'),
    (r'шить|шьё|шью|швея|ателье|пошив', 'handmade', 'Шитьё и ателье'),
    (r'художн|рису|музык|картин|каллиграф|вокал|певиц|поэт', 'handmade', 'Искусство, музыка, арт'),
    (r'декор|праздник|флорист|букет|шары|handmade|хендмейд|ручная работа', 'handmade', 'Декор и праздники'),
    (r'smm|смм|маркетинг|нейросет|таргет|продюсер|reels|рилс|контент|блогинг|ai\b', 'expert', 'Маркетинг, SMM, нейросети'),
    (r'авто|машин|детейлинг|техник', 'expert', 'Авто и техника'),
    (r'английск|язык|репетит|учител|образован|школ|логопед|педагог', 'expert', 'Образование и языки'),
    (r'юрист|адвокат|финанс|налог|бухгалт|банкрот|инвест|страхов', 'expert', 'Юристы, финансы, налоги'),
    (r'бизнес|предприним|сетев', 'expert', 'Бизнес и предприниматели'),
    (r'гид|экскурс|туроператор|турагент|туры', 'travel', 'Гиды и туры'),
    (r'за границ|переезд|эмиграц|релокац|жизнь в ', 'travel', 'Жизнь за границей'),
    (r'путешеств|travel', 'travel', 'Путешествия'),
    (r'мама|многодет|декрет|материнств|дети', 'family', 'Мамы и многодетные'),
    (r'кошк|собак|животн|питомц|котик|кот\b', 'family', 'Животные'),
    (r'деревн|загород|ферм|хозяйств', 'family', 'Жизнь за городом'),
    (r'лайф|блог|lifestyle|семья', 'family', 'Лайфстайл'),
]


def sphere(*texts):
    t = ' '.join(x or '' for x in texts).lower()
    for p, sph, sub in SUBS:
        if re.search(p, t):
            return sph, sub
    return 'other', 'Другое'


def main(src, base):
    today = date.today().isoformat()
    raw = json.load(open(src))
    ig = {}
    for r in raw:
        h = (r.get('username') or '').lower()
        if not h or h in BAD or r.get('error') or r.get('followersCount') is None:
            continue
        ig[h] = {'handle': r['username'], 'followers': r['followersCount'], 'checked': today,
                 'igName': r.get('fullName') or '', 'bio': r.get('biography') or '', 'private': bool(r.get('private'))}
    out = ROOT / 'data' / f'apify_ig_{today}.json'
    old = {}
    for f in glob.glob(str(ROOT / 'data' / 'apify_ig_*.json')):
        old.update({a['handle'].lower(): a for a in json.load(open(f))})
    old.update(ig)
    # в репозиторий (он публичный) — только ник и цифры; имя и описание профиля пишутся в паспорт лишь тем, кто попал на сайт
    slim = [{k: a[k] for k in ('handle', 'followers', 'checked', 'private') if k in a} for a in sorted(old.values(), key=lambda a: a['handle'].lower())]
    out.write_text(json.dumps(slim, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')

    P = json.loads(PASS.read_text(encoding='utf-8'))
    have = {i['handle'].lower() for i in P['items']}
    ws = openpyxl.load_workbook(base, read_only=True)['ДО-ПОСЛЕ']
    it = ws.iter_rows(values_only=True)
    H = next(it)
    col = {k: H.index(k) for k in H}
    added = low = odd_n = 0
    for row in it:
        h = str(row[col['Instagram']] or '').lstrip('@').lower()
        a = ig.get(h)
        if not a or h in have or row[col['Согласие на публикацию']] != 'да' or len(h) < 5 or h in BAD:
            continue
        b, bd = row[col['Бот: точка 0']], row[col['Бот: дата анкеты']]
        if b is None or not bd:
            continue
        if a['followers'] < max(b, 1) * 2 or a['followers'] < 500:
            low += 1
            continue
        # «было» со слов: рост больше ×20 за пару месяцев — на сайте, но с пометкой «проверить» во внутренней версии
        odd = a['followers'] > max(b, 1) * 20
        niche = row[col['Ниша']] or ''
        sph, sub = sphere(niche, a['igName'], a['bio'])
        P['items'].append({'handle': a['handle'], 'before': int(b), 'start': str(bd)[:10], 'after': None, 'afterDate': None,
                           'now': a['followers'], 'nowDate': today, 'kind': 'анкета бота', 'said': True, 'niche': niche,
                           'result': None, 'name': a['igName'] or row[col['Имя']], 'photo': None, 'igName': a['igName'],
                           'bio': a['bio'], 'sph': sph, 'sub': sub, 'public': True, 'beforeImg': None, 'afterImg': None,
                           **({'note': 'проверить: «было» со слов, рост слишком большой — возможна опечатка в анкете'} if odd else {})})
        have.add(h)
        added += 1
        odd_n += odd
    P['meta']['total'] = len(P['items'])
    P['meta']['said'] = sum(1 for i in P['items'] if i.get('said'))
    P['meta']['apify'] = f'{today}: Instagram через Apify — {len(ig)} профилей, добавлено из анкет бота {added}'
    PASS.write_text(json.dumps(P, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(f'профилей из Apify: {len(ig)}; добавлено в паспорт: {added} (из них с пометкой «проверить»: {odd_n}); рост меньше ×2 или меньше 500 подписчиков: {low}')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
