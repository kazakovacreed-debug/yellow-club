#!/usr/bin/env python3
"""Кейсы-скрины из ветки «Кейсы» капитанского чата (02.12.2026) → data/data.json.

Источник: data/photo_cases_src.json — факты, распознанные (macOS Vision) на 1 771 скрине из
~/Downloads/kejsy_foto_01…07.zip: ник из шапки профиля, подписчики, просмотры ролика,
просмотры за 30 дней. Текст чужих переписок со скринов НЕ сохраняется.

Что делает (идемпотентно, можно запускать повторно):
  • скрины, присланные вместе с уже разобранным кейсом капитана (тот же отправитель, ±15 минут),
    дополняют этот кейс: Instagram (если не было), строка «По скринам: …», бейдж и категории
    (если не было), ссылка на сообщение;
  • отдельные сообщения-скрины → новые кейсы cc-ph-<номер сообщения> с командой и капитаном отправителя;
  • новые аккаунты (подтверждены в Instagram 02.12.2026) → accounts (фото — photos/ig/<ник>.jpg).

    python3 tools/add_photo_cases.py && python3 build.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "data"
src = json.loads((D / "photo_cases_src.json").read_text(encoding="utf-8"))
data = json.loads((D / "data.json").read_text(encoding="utf-8"))
SNAP = src["snapshot"]
CHAT = "https://t.me/c/3751085840/{}"

# подписчики и имена новых аккаунтов (Instagram, 02.12.2026)
NEW_ACC = {
    "amgara_official": (81000, "Азат Амгара · автоблог и детейлинг", "expert"),
    "gritsenkomaria": (33000, "Мария Гриценко · спокойствие и рост", "mind"),
    "nadezhdakhodina": (10000, "Надежда Ходина · врач-нутрициолог", "health"),
    "tatiana_rieltor": (703, "Татьяна Леготина · риелтор", "expert"),
    "trofimova_estetic": (6383, "Татьяна Трофимова · эстетика в деталях", "beauty"),
    "yanasimdyankina": (57000, "Яна Симдянкина · дизайнер интерьера, Москва", "home"),
    "accessories_alsu": (2440, "Алсу · вязание спицами и крючком", "handmade"),
}


def fmt(n):
    return f"{n:,}".replace(",", " ")


def short(n):
    if n >= 1_000_000:
        return f"{n / 1e6:.1f}".rstrip("0").rstrip(".").replace(".", ",") + " млн"
    if n >= 1000:
        return f"{n // 1000}К"
    return str(n)


def facts_line(f):
    p = []
    if f.get("views"):
        p.append(f"ролик — {fmt(f['views'])} просмотров")
    if f.get("views30"):
        p.append(f"{short(f['views30'])} просмотров за 30 дней")
    if f.get("followers"):
        p.append(f"{fmt(f['followers'])} подписчиков")
    if f.get("gain"):
        p.append(f"+{fmt(f['gain'])} подписчиков за период")
    return "По скринам: " + "; ".join(p) if p else ""


def headline(f):
    if f.get("views"):
        return f"Ролик — {short(f['views'])} просмотров"
    if f.get("views30"):
        return f"{short(f['views30'])} просмотров за 30 дней"
    if f.get("followers"):
        return f"{short(f['followers'])} подписчиков в Instagram"
    return "Скрин результата участника"


def badge_cats(f):
    """Бейдж и категории — только для заметных цифр."""
    v, fol = max(f.get("views", 0), f.get("views30", 0)), f.get("followers", 0)
    cats, badge, tags = [], "", []
    if v:
        tags.append("просмотры")
    if fol:
        tags.append("подписчики")
    if f.get("views", 0) >= 1_000_000:
        cats.append("reel1m")
    if fol >= 100_000:
        cats.append("subs100k")
    elif fol >= 10_000:
        cats.append("subs10k")
    if f.get("views", 0) >= 1_000_000:
        badge = short(f["views"])
    elif fol >= 10_000:
        badge = short(fol)
    elif v >= 100_000:
        badge = short(v)
    return badge, cats, tags


def stage(cats, f):
    if any(k in cats for k in ("subs10k", "subs100k")):
        return "scale"
    if "reel1m" in cats or f.get("views", 0) >= 100_000:
        return "viral"
    return "growth" if f else "start"


cases = data["cases"]
by_id = {c["id"]: c for c in cases}
accs = {a["handle"].lower(): a for a in data["accounts"]}
sph_of = {a["handle"].lower(): a.get("sph") for a in data["accounts"]}

enriched = added = 0
for g in src["groups"]:
    f, line = g["facts"], facts_line(g["facts"])
    badge, cats, tags = badge_cats(f)
    if g["link"]:
        c = by_id.get(g["link"])
        if not c:
            continue
        mark = f"[скрин {g['mid']}]"
        if not c.get("instagram") and g["ig"]:
            c["instagram"] = g["ig"][:1]
        if line and mark not in (c.get("shotsNote") or ""):
            c["shotsNote"] = ((c.get("shotsNote") or "") + f" {mark}").strip()
            c["result"] = (c.get("result") + " · " if c.get("result") else "") + line
        if not c.get("badge") and badge:
            c["badge"] = badge
        for k in cats:
            if k not in c["categories"]:
                c["categories"].append(k)
        for t in tags:
            if t not in c["tags"]:
                c["tags"].append(t)
        c.setdefault("link", CHAT.format(g["mid"]))
        enriched += 1
        continue
    cid = f"cc-ph-{g['mid']}"
    tm = g.get("tm", {})
    h = g["ig"][0] if g["ig"] else ""
    a = accs.get(h) if h else None
    c = {
        "id": cid, "date": g["date"],
        "name": (a or {}).get("name") or (a or {}).get("igName") or "",
        "title": g["text"][:120] if g["text"] else headline(f),
        "text": g["text"], "result": line,
        "sourceGroup": "Кейсы капитанов", "link": CHAT.format(g["mid"]),
        "tags": tags, "stage": stage(cats, f), "sphere": sph_of.get(h) or (NEW_ACC.get(h, (0, "", "other"))[2]),
        "instagram": g["ig"][:1], "categories": cats, "badge": badge, "fromShots": True,
    }
    if tm.get("team"):
        c.update({"team": tm["team"], "captain": tm["captain"], "mentor": tm.get("mentor", "")})
    if cid in by_id:
        by_id[cid].update(c)
    else:
        cases.append(c)
        by_id[cid] = c
        added += 1

# новые аккаунты
for h, (fol, name, sph) in NEW_ACC.items():
    if h in accs:
        continue
    a = {"handle": h, "cases": 0, "niche": "", "name": name, "team": "", "captain": "",
         "followers": fol, "checked": SNAP, "igName": name, "bio": "", "link": "",
         "photo": f"photos/ig/{h}.jpg" if (ROOT / "photos" / "ig" / f"{h}.jpg").exists() else "",
         "sph": sph, "sub": (data["sphereSubs"].get(sph) or ["Другое"])[0], "src": "скрины кейсов"}
    data["accounts"].append(a)
    accs[h] = a
for a in data["accounts"]:
    a["cases"] = sum(1 for c in cases if a["handle"].lower() in [x.lower() for x in c.get("instagram") or []])
    if not a.get("team"):
        c = next((c for c in cases if a["handle"].lower() in [x.lower() for x in c.get("instagram") or []] and c.get("team")), None)
        if c:
            a["team"], a["captain"] = c["team"], c.get("captain", "")

st = data["stats"]
st["cases"] = len(cases)
st["accounts"] = len(data["accounts"])
st["photoCases"] = {"groups": len(src["groups"]), "enriched": sum(1 for g in src["groups"] if g["link"]),
                    "new": sum(1 for g in src["groups"] if not g["link"]), "date": SNAP}
(D / "data.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print(f"дополнено кейсов {enriched}, новых кейсов {added}, всего кейсов {len(cases)}, аккаунтов {len(data['accounts'])}")
