#!/usr/bin/env python3
"""Сравнение недель из архива kapitany/data/weeks/*.json.
  python3 kapitany/tools/compare_weeks.py 2026-12-05 2026-12-11          — неделя к неделе
  python3 kapitany/tools/compare_weeks.py --from 2026-11-01 --to 2026-11-30 — месяц: первая и последняя неделя периода, средние за период
Показывает прирост по каждому человеку: подписчики, кейсы, рилсы, ролики команды, % нормы, % оставшихся, % писавших в чат, общий балл."""
import json,sys,glob,os,statistics as st
D=os.path.join(os.path.dirname(__file__),'..','data','weeks')
def load(d): return json.load(open(os.path.join(D,d+'.json'),encoding='utf-8'))
def weeks(): return sorted(os.path.basename(f)[:-5] for f in glob.glob(D+'/????-??-??.json'))
def m(p):
    w,c=p.get('week'),p.get('chat')
    return {'подписчики':p.get('followers'),'кейсы':p.get('cases'),'рилсы/нед':int(str(p.get('reels') or 0).rstrip('+') or 0) if p.get('reels') not in (None,'н/д') else None,
     'ролики команды':p.get('teamVideosWeek'),'% нормы':p.get('normPct'),
     '% остались':round(100*(w['due']-w['left'])/w['due']) if w and w.get('due') else None,
     '% писали в чат':round(100*(c['people']-c['silent'])/c['people']) if c and c.get('people') else None,'балл':p.get('score')}
a=sys.argv[1:]
if '--from' in a:
    f,t=a[a.index('--from')+1],a[a.index('--to')+1]; W=[x for x in weeks() if f<=x<=t]
    if len(W)<1: sys.exit('Нет недель в архиве за этот период')
    A,B=load(W[0]),load(W[-1]); print(f'Период {f} – {t}: недель в архиве {len(W)} ({", ".join(W)})')
else:
    A,B=load(a[0]),load(a[1]); W=[a[0],a[1]]; print(f'Неделя {A["week"]} → {B["week"]}')
allw=[load(x) for x in W]
for n in sorted(set(A['people'])|set(B['people'])):
    x,y=m(A['people'].get(n,{})),m(B['people'].get(n,{})); parts=[]
    for k in y:
        if x.get(k) is not None and y.get(k) is not None and x[k]!=y[k]:
            d=y[k]-x[k]; parts.append(f'{k} {x[k]}→{y[k]} ({"+" if d>0 else ""}{round(d,1)})')
    if len(W)>2:
        av=[m(w['people'][n])['балл'] for w in allw if n in w['people'] and m(w['people'][n])['балл'] is not None]
        if av: parts.append(f'средний балл {round(st.mean(av))}')
    print(f'- {n}: '+('; '.join(parts) if parts else 'без изменений / нет данных'))
