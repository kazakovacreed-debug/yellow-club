#!/usr/bin/env python3
"""Архив недели отчёта «Капитаны недели».
Копирует опубликованный kapitany/index.html в kapitany/<ГГГГ-ММ-ДД>/index.html (дата — последний день недели из шапки),
ставит плашку «АРХИВ», запрещает индексацию, обновляет список архивов kapitany/arhiv/index.html.
Запуск из корня репозитория: python3 kapitany/tools/archive_week.py [путь к index.html] [--date ГГГГ-ММ-ДД]
Печатает дату папки — её же передать в week_snapshot.js."""
import re,sys,os,json,datetime as dt
MON={'января':1,'февраля':2,'марта':3,'апреля':4,'мая':5,'июня':6,'июля':7,'августа':8,'сентября':9,'октября':10,'ноября':11,'декабря':12}
args=[a for a in sys.argv[1:] if not a.startswith('--')]
src=args[0] if args else 'kapitany/index.html'
s=open(src,encoding='utf-8').read()
m=re.search(r'Неделя\s+([^<]{3,60}?)\s+(20\d\d)',s)
label=(m.group(1)+' '+m.group(2)).strip() if m else ''
date=None
if '--date' in sys.argv: date=sys.argv[sys.argv.index('--date')+1]
elif m:
    # последний день недели: «28 ноября – 5 декабря 2026» или «5 – 11 декабря 2026»
    t=m.group(1); y=int(m.group(2))
    mm=re.search(r'(\d{1,2})\s+([а-я]+)\s*$',t)
    if mm: date=dt.date(y,MON[mm.group(2)],int(mm.group(1))).isoformat()
if not date: sys.exit('Не нашёл неделю в шапке — передай --date ГГГГ-ММ-ДД')
d=f'kapitany/{date}'; os.makedirs(d,exist_ok=True)
a=re.sub(r'(?<![\w./])assets/','../assets/',s)
a=re.sub(r'(?<![./])\.\./vl-8b01a59c/','../../vl-8b01a59c/',a); a=re.sub(r'"\.\./k-','"../../k-',a)
a=re.sub(r'<title>[^<]*</title>',f'<title>Архив · Отчёт капитанов · неделя {label}</title><meta name="robots" content="noindex,nofollow">',a,count=1)
banner=(f'<div id="archiveBanner" style="position:sticky;top:0;z-index:999;background:#0B0838;color:#fff;padding:10px 16px;font:700 15px/1.35 system-ui,sans-serif;text-align:center">'
        f'🗄 АРХИВ · Отчёт капитанов · неделя {label}. Это сохранённая копия, цифры не обновляются. '
        f'<a href="../" style="color:#FFD21F">Актуальный отчёт →</a> · <a href="../arhiv/" style="color:#FFD21F">Все архивы →</a></div>')
if 'id="archiveBanner"' not in a: a=re.sub(r'<body([^>]*)>',lambda x:x.group(0)+banner,a,count=1)
open(f'{d}/index.html','w',encoding='utf-8').write(a)
# список архивов
weeks=[]
for x in sorted(os.listdir('kapitany'),reverse=True):
    if re.fullmatch(r'\d{4}-\d\d-\d\d',x) and os.path.exists(f'kapitany/{x}/index.html'):
        t=open(f'kapitany/{x}/index.html',encoding='utf-8').read()
        mm=re.search(r'Неделя\s+([^<]{3,60}?20\d\d)',t)
        js=os.path.exists(f'kapitany/data/weeks/{x}.json')
        weeks.append((x,mm.group(1) if mm else x,js))
os.makedirs('kapitany/arhiv',exist_ok=True)
rows=''.join(f'<li><a href="../{x}/">Отчёт капитанов · неделя {l}</a>{" · <small>цифры сохранены</small>" if js else ""}</li>' for x,l,js in weeks)
open('kapitany/arhiv/index.html','w',encoding='utf-8').write(f'''<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>Архив отчётов капитанов</title>
<style>body{{font:16px/1.5 system-ui,sans-serif;background:#F8EEEB;color:#1C1B22;margin:0;padding:24px 16px}}main{{max-width:640px;margin:auto}}h1{{font-size:26px}}li{{margin:10px 0}}a{{color:#7A2390;font-weight:700}}.b{{background:#0B0838;color:#fff;padding:10px 14px;border-radius:12px}}.b a{{color:#FFD21F}}</style></head>
<body><main><p class="b">🗄 Это архив: сохранённые копии отчёта по неделям, цифры в них не меняются. <a href="../">Актуальный отчёт →</a></p><h1>Архив отчётов капитанов</h1><ul>{rows}</ul>
<p style="color:#7A7480;font-size:14px">Копия делается каждую субботу в 14:00 МСК. Цифры по неделям для сравнения за месяц, квартал и год — в kapitany/data/weeks/.</p></main></body></html>''')
print(date)
