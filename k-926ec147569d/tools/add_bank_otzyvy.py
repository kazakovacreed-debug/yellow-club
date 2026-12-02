#!/usr/bin/env python3
"""Банк кейсов + группа «Отзывы» (02.12.2026) → data/data.json.

Что добавляет (идемпотентно, можно запускать повторно):
  • кейсы банка №811–865 (видеоотзывы, у которых в таблице только имя, ниша и Instagram) → cases bank-N
  • новые аккаунты из этих кейсов (подписчики и имена — data/bank_otzyvy_ig_2026-12-02.json, фото — photos/ig/)
  • лист «Кейсы для канала» №28–43 → cases channel-N; «на доработке» помечены draft (во внешнюю версию не идут)
  • платформы из подписей к видео (#Вк #Тикток #Ютуб …) → case.platforms
  • лист «Разборы» → data.razbory, лист «Магниты» → data.gifts (бесплатные уроки)
  • топ-30 видеоотзывов (data/videos.json, файлы video/) → data.videos и case.video

Источник: data/bank_otzyvy_src.json (снимок таблицы «банк кейсов» и подписей группы «Отзывы»).
    python3 tools/add_bank_otzyvy.py && python3 build.py
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "data"
src = json.loads((D / "bank_otzyvy_src.json").read_text(encoding="utf-8"))
ig = {x["h"]: x for x in json.loads((D / "bank_otzyvy_ig_2026-12-02.json").read_text(encoding="utf-8"))}
vids = json.loads((D / "videos.json").read_text(encoding="utf-8")) if (D / "videos.json").exists() else []
data = json.loads((D / "data.json").read_text(encoding="utf-8"))
SNAP = "2026-12-02"

# подниша для новых аккаунтов (сфера, подниша)
SUB = {
    "lena_ne_doma": ("family", "Лайфстайл"), "roma3kuba": ("home", "Ремонт и стройка"),
    "skitrail_42": ("health", "Фитнес и спорт"), "stepan___fil": ("mind", "Коучи и саморазвитие"),
    "natali_layf": ("family", "Лайфстайл"), "_dmitriy_gureev_": ("expert", "Бизнес и предприниматели"),
    "gaille_": ("health", "Фитнес и спорт"), "varuta_nail": ("beauty", "Ногти, брови, ресницы"),
    "oksana_proestet": ("beauty", "Косметологи и уход"), "travel_s_nadey": ("travel", "Гиды и туры"),
    "alena.min.travel": ("travel", "Путешествия"), "alenavolosh.pm": ("beauty", "Ногти, брови, ресницы"),
    "elmirasafina_": ("mind", "Психологи"), "olga_nefedova92": ("health", "Массаж и тело"),
    "kostareva.svetlana_": ("health", "Врачи и здоровье"), "elena.dom_fazenda.ekat": ("home", "Недвижимость"),
    "anzheli_mamiy": ("handmade", "Шитьё и ателье"), "iraprochina": ("expert", "Бизнес и предприниматели"),
    "annyshel": ("family", "Лайфстайл"),
}
# сфера кейсов «для канала» по нише
CH_SPHERE = [("фотограф", "expert"), ("юрист", "expert"), ("шить", "handmade"), ("шитьё", "handmade"),
             ("космет", "beauty"), ("детейлинг", "expert"), ("тониров", "expert"), ("бель", "beauty"),
             ("дизайнер интерьера", "home"), ("нутрициолог", "health"), ("кот", "family")]


def num(s):
    s = (s or "").strip().replace(",", "")
    m = re.match(r"^([\d.]+)([KM]?)$", s)
    if not m:
        return None
    return int(round(float(m.group(1)) * {"": 1, "K": 1e3, "M": 1e6}[m.group(2)]))


def money_badge(text):
    """Самая большая сумма в рублях → (бейдж, категории)."""
    best = 0
    for m in re.finditer(r"(\d[\d\s ]*\d|\d)\s*(тыс\.?|000)?\s*₽", text):
        v = int(re.sub(r"\D", "", m.group(1)))
        if m.group(2) and m.group(2).startswith("тыс"):
            v *= 1000
        best = max(best, v)
    return best


def subs_after(text):
    m = re.findall(r"→\s*(\d[\d\s ]*)\s*подписчик", text)
    return max([int(re.sub(r"\D", "", x)) for x in m] or [0])


def kshort(n):
    return f"{n // 1000}К" if n >= 1000 else str(n)


cases = data["cases"]
by_id = {c["id"]: c for c in cases}
accs = {a["handle"].lower(): a for a in data["accounts"]}

# 1) кейсы банка №811–865
for x in src["newCases"]:
    cid = f"bank-{x['no']}"
    c = by_id.get(cid) or {"id": cid}
    who = ", ".join(filter(None, [x["name"], x["niche"]]))
    c.update({
        "date": x["date"], "name": x["name"], "niche": x["niche"],
        "instagram": [x["h"]] if x["h"] else [],
        "title": "Видеоотзыв участника клуба",
        "result": who[:1].upper() + who[1:] if who else "",
        "sourceGroup": x["src"], "link": x["link"], "tags": [], "stage": "start",
        "sphere": x["sphere"], "categories": [],
    })
    if x["tags"]:
        c["hashtags"] = x["tags"]
    if cid not in by_id:
        cases.append(c)
        by_id[cid] = c

# 2) новые аккаунты
for x in src["newCases"]:
    h = x["h"]
    if not h:
        continue
    a = accs.get(h)
    if a is None:
        s = ig.get(h, {})
        sph, sub = SUB.get(h, (x["sphere"], None))
        a = {"handle": h, "cases": 0, "niche": x["niche"], "name": x["name"], "team": "", "captain": "",
             "followers": num(s.get("raw")), "checked": SNAP, "igName": s.get("igName", ""), "bio": "",
             "link": "", "photo": f"photos/ig/{h}.jpg" if (ROOT / "photos" / "ig" / f"{h}.jpg").exists() else "",
             "sph": sph, "sub": sub or (data["sphereSubs"].get(sph) or ["Другое"])[0], "src": "банк кейсов"}
        data["accounts"].append(a)
        accs[h] = a
for a in data["accounts"]:
    a["cases"] = sum(1 for c in cases if a["handle"].lower() in [h.lower() for h in c.get("instagram") or []])

# 3) «Кейсы для канала» №28–43
for x in src["channelCases"]:
    cid = f"channel-{x['no']}"
    c = by_id.get(cid) or {"id": cid}
    txt = " ".join([x["result"], x["title"]])
    rub, subs = money_badge(txt), subs_after(txt)
    rub = rub if rub >= 1000 else 0          # «первые 130 ₽» — не бейдж
    cats, badge, tags = [], "", []
    if rub:
        tags.append("деньги")
        badge = f"{kshort(rub)} ₽"
        if rub >= 1_000_000:
            cats.append("income1m")
        elif rub >= 100_000:
            cats.append("income100k")
    if subs:
        tags.append("подписчики")
        if not badge or (subs >= 10_000 and rub < 100_000):
            badge = f"{kshort(subs)}"
        if subs >= 100_000:
            cats.append("subs100k")
        elif subs >= 10_000:
            cats.append("subs10k")
    if re.search(r"миллионник|млн просмотр", txt, re.I):
        cats.append("reel1m")
        tags.append("просмотры")
    nl = x["niche"].lower()
    sphere = next((s for k, s in CH_SPHERE if k in nl), "other")
    stage = "scale" if any(k in cats for k in ("income100k", "income1m", "subs10k", "subs100k")) else \
        "money" if rub else "growth" if subs else "start"
    c.update({"date": x["date"], "name": x["name"], "niche": x["niche"], "result": x["result"],
              "title": x["title"] or x["result"], "sourceGroup": "Кейсы капитанов", "tags": tags,
              "stage": stage, "sphere": sphere, "categories": cats,
              "instagram": [x["h"]] if x["h"] else [], "badge": badge,
              "text": x["text"] if x["ready"] else ""})
    if x["captain"]:
        c["captain"] = x["captain"]
    if not x["ready"]:
        c["draft"] = True
    else:
        c.pop("draft", None)
    if cid not in by_id:
        cases.append(c)
        by_id[cid] = c

# 4) платформы из подписей к видео
for no, pl in src["platforms"].items():
    c = by_id.get(f"bank-{no}")
    if c:
        c["platforms"] = pl

# 5) разборы и бесплатные уроки
data["razbory"] = src["razbory"]
# 02.12.2026 Настя: оставили 5 уроков, которые ведут в бот Айрата
GIFTS_KEEP = [1, 6, 7, 2, 5]
data["gifts"] = [next(g for g in src["gifts"] if g["no"] == n) for n in GIFTS_KEEP]

# 6) видеоотзывы
data["videos"] = vids
for v in vids:
    c = by_id.get(f"bank-{v['no']}")
    if c:
        c["video"] = v["src"]

# статистика
st = data["stats"]
st["cases"] = len(cases)
st["accounts"] = len(data["accounts"])
st["bankOtzyvy"] = {"newCases": len(src["newCases"]), "channel": len(src["channelCases"]),
                    "razbory": len(src["razbory"]), "gifts": len(src["gifts"]), "videos": len(vids), "date": SNAP}

(D / "data.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print(f"кейсов {len(cases)}, аккаунтов {len(data['accounts'])}, разборов {len(src['razbory'])}, "
      f"уроков {len(src['gifts'])}, видео {len(vids)}")
