#!/usr/bin/env python3
"""Еженедельная перепроверка подписчиков в Instagram → счётчик на сайте растёт сам.

    python3 tools/followers_refresh.py handles             список ников для проверки (JSON) → вставить в tools/ig_refresh.js
    python3 tools/followers_refresh.py apply results.json  записать свежие цифры в data/*.json (+ Айрат в data/airat.json)

results.json — то, что собрал tools/ig_refresh.js в браузере на instagram.com: {"ник": "81K" | "2,032" | "2M" | null}.
null (закрыт, удалён, ошибка) — старая цифра остаётся, ничего не портится.
Instagram показывает округлённо (81K, 2M). Если старая точная цифра округляется так же — оставляем её
(иначе 1 528 124 у Айрата превратились бы в 2 000 000); меняем только когда аккаунт реально вырос или упал.
Цифры только растут или падают по факту Instagram; аккаунты не удаляются и «gone» не ставится автоматически.
После apply: python3 build.py → коммит «Кейсы: обновлены подписчики …» → push и заливка на view — только после «да» Насти.
"""
import json
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA, PASS, AIRAT = ROOT / "data" / "data.json", ROOT / "data" / "passport.json", ROOT / "data" / "airat.json"


def load(p):
    return json.loads(p.read_text(encoding="utf-8"))


def save(p, obj):
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def handles():
    d, p = load(DATA), load(PASS)
    hs = {a["handle"].lower() for a in d["accounts"] if a.get("followers") is not None and not a.get("gone")}
    hs |= {i["handle"].lower() for i in p["items"] if i.get("now") is not None}
    hs.add("airat_shakurov")
    print(json.dumps(sorted(hs), ensure_ascii=False))


def parse(s):
    """'81K' → (81000, 1000); '2,032' → (2032, 1); '1.5M' → (1500000, 100000)"""
    m = re.fullmatch(r"([\d.,]+)([KM]?)", str(s or "").strip())
    if not m:
        return None
    num, u = m.groups()
    if not u:
        return int(num.replace(",", "")), 1
    unit = 1000 if u == "K" else 1_000_000
    step = unit / 10 if "." in num else unit
    return int(round(float(num.replace(",", "")) * unit)), step


def fresh(old, raw):
    """Новая цифра с учётом округления Instagram (None — оставить старую)."""
    p = parse(raw)
    if not p:
        return None
    v, step = p
    if old is not None and abs(old - v) <= step / 2 + 1:
        return old   # округляется так же — точная старая цифра остаётся
    return v


def apply(path):
    raw = {k.lower(): v for k, v in load(Path(path)).items() if v}
    today = date.today().isoformat()
    d, p = load(DATA), load(PASS)
    na = npp = 0
    res = {}
    for a in d["accounts"]:
        h = a["handle"].lower()
        v = fresh(a.get("followers"), raw.get(h))
        if v is not None:
            res[h] = v
        if v is not None and not a.get("gone"):
            na += a.get("followers") != v
            a["followers"], a["checked"] = v, today
    for i in p["items"]:
        h = i["handle"].lower()
        v = res.get(h) if h in res else fresh(i.get("now"), raw.get(h))
        if v is not None and i.get("now") is not None:
            npp += i["now"] != v
            i["now"], i["nowDate"] = v, today
    save(DATA, d)
    save(PASS, p)
    old = load(AIRAT)
    v = fresh(old["followers"], raw.get("airat_shakurov"))
    if v:
        save(AIRAT, {"followers": v, "date": today})
    print(f"Получено цифр: {len(raw)}; изменилось: аккаунты {na}, паспорт {npp}; дата {today}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "handles":
        handles()
    elif cmd == "apply" and len(sys.argv) > 2:
        apply(sys.argv[2])
    else:
        sys.exit(__doc__)
