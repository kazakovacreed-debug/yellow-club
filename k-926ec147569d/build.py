#!/usr/bin/env python3
"""Сборка сайта кейсов «Миллион счастливых с Жёлтым».

Три сайта из одних данных:
  index.html            исходник v1.0 (src/template.html) — заморожен, на нём сейчас yellow-stories-2911
  external.html         внешняя, продающая (src/site.html + config/external.json) → view.airat-reels.ru
  club-….html           внутренняя, для клубчан (src/site.html + config/internal.json) → GitHub Pages

    python3 build.py            собрать всё
    python3 build.py --check    проверить, что собранные файлы совпадают со сборкой (ничего не пишет)
    python3 build.py --extract  вынуть данные из index.html в data/ и src/template.html
                                (нужна, только если кто-то поправил index.html руками)

Править: общий дизайн обеих версий — src/site.html, данные — data/*.json, различия — config/*.json.
В site.html блоки только для одной версии:  <!--@if external--> … <!--@endif-->
                                       в JS:  /*@if internal*/ … /*@endif*/
Вырезаются при сборке целиком, а не прячутся стилями.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TEMPLATE = ROOT / "src" / "template.html"   # исходник v1.0
SITE = ROOT / "src" / "site.html"           # общий шаблон версий
OUT = ROOT / "index.html"

# id тега <script type="application/json"> → файл с данными
BLOCKS = {
    "data": ROOT / "data" / "data.json",
    "rev-data": ROOT / "data" / "rev.json",
    "wall-data": ROOT / "data" / "wall.json",
}

TAG = '<script id="{id}" type="application/json">'
MARK = "{{{{json:{id}}}}}"  # {{json:data}}

# Во внешней версии таких строк быть не должно (проверка после сборки)
FORBIDDEN_EXTERNAL = ['"captain"', '"mentor"', '"team"', '"cp"', '"tm"', '"tree"', "t.me/c/",
                      "капитан не определён", "капитанский чат", "капитанском чат",
                      "цифру не проверяли", "ШАБЛОН ДЛЯ СБОРА", "не знаю где ссылку", "2202 2092"]


# ---------- чистка текстов от сырых сообщений чата (обе версии) ----------
# Анкеты кейса («1. Имя Фамилия 38 лет 2. Телеграм …»), шаблоны и служебные пометки — это не отзывы:
# в цитатах и на стене их не показываем, в кейсах прячем заголовок и текст (сам кейс остаётся).
RAW = re.compile(r"ШАБЛОН ДЛЯ СБОРА|шаблон для кейса|⚠️|не хватает (текста|статистики)|нужно собрать|не знаю где ссылку"
                 r"|не знаю за кем|имя,? (и )?фамилия|ник (в )?(telegram|тг|телег|инст)|телеграмм? ?:|инстаграм ?:"
                 r"|обновление кейса|есть по этому кружку", re.I)
RAW_CS = re.compile(r"(^|[\s(])1[.)] ?[А-ЯЁ][а-яё]+ [А-ЯЁ][а-яё]+|[А-ЯЁ][а-яё]+ [А-ЯЁ][а-яё]+,? \d{2} ?(год|лет|г\.)")
# чужие ники и ссылки из сообщений; свои аккаунты клуба оставляем
HANDLE = re.compile(r"@(?!marafon_zholty\b|airatshakurov\b|airat_shakurov\b)[A-Za-z0-9_][A-Za-z0-9_.]{2,}|https?://\S+|t\.me/\S+")


# в описаниях профилей не показываем почту, номера карт, реквизиты и телефоны — строку с ними убираем целиком
CONTACT = re.compile(r"[\w.+-]+@[\w-]+\.[a-z]{2,}|(?:\d[ -]?){16}|💳|реквизит|\+ ?7[\s(-]*\d{3}[\s)-]*\d{3}[\s-]*\d{2}[\s-]*\d{2}"
                     r"|(?<!\d)8[\s(-]*9\d{2}[\s)-]*\d{3}[\s-]*\d{2}[\s-]*\d{2}|\+7\d{10}|\+7[\s-]?\d{3}[\s-]?\d{3}[\s-]?\d{4}", re.I)


def clean_bio(b):
    if not b:
        return b
    lines = []
    for ln in b.split("\n"):
        if re.search(r"реквизит", ln, re.I):   # дальше обычно карта, получатель и телефон
            break
        if not CONTACT.search(ln):
            lines.append(ln)
    return "\n".join(ln for ln in lines if ln.strip(" :•📞☎️📲📱🤳")).strip()


def is_raw(t):
    return bool(t) and bool(RAW.search(t) or RAW_CS.search(t))


def clean(t):
    return re.sub(r"\s{2,}", " ", HANDLE.sub("", t)).strip() if t else t


def scrub(d, rev, wall):
    """Убрать из текстов анкеты, служебные пометки, чужие ники и ссылки. Исходные data/*.json не меняются."""
    d = dict(d)
    rev = {h: [clean(q) for q in qs if not is_raw(q)] for h, qs in rev.items()}
    rev = {h: qs for h, qs in rev.items() if qs}
    wall = [dict(v, t=clean(v["t"])) for v in wall if not is_raw(v.get("t"))]
    d["marathonReviews"] = [dict(r, t=clean(r["t"])) for r in d.get("marathonReviews", [])]
    d["accounts"] = [dict(a, bio=clean_bio(a["bio"])) if a.get("bio") else a for a in d.get("accounts", [])]
    # ниши, проставленные по профилю тем, у кого своей не было (data/niche_fill.json)
    nf_path = ROOT / "data" / "niche_fill.json"
    if nf_path.exists():
        nf = json.loads(nf_path.read_text(encoding="utf-8"))
        d["accounts"] = [dict(a, niche=nf[a["handle"]]) if not a.get("niche") and a.get("handle") in nf else a for a in d["accounts"]]
    cases = []
    for c in d["cases"]:
        c = dict(c)
        if not str(c.get("id", "")).startswith("channel-"):   # посты канала кейсов уже оформлены
            if is_raw(c.get("title")) or is_raw(c.get("text")):
                c["title"], c["text"] = "", ""
        if isinstance(c.get("quote"), dict):
            c["quote"] = dict(c["quote"], t=clean(c["quote"].get("t")))
        cases.append(c)
    d["cases"] = cases
    return d, rev, wall


def minify(obj):
    s = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    return s.replace("</", "<\\/")  # чтобы текст кейса не закрыл тег <script>


def load(bid):
    return json.loads(BLOCKS[bid].read_text(encoding="utf-8"))


# ---------- фильтр данных для внешней версии ----------
ACC_KEEP = ["handle", "niche", "name", "followers", "igName", "bio", "photo", "sph", "sub", "followersEst", "gone"]
CASE_KEEP = ["id", "sourceGroup", "instagram", "categories", "badge", "niche", "name", "platforms", "video"]
MIL_KEEP = CASE_KEEP + ["text", "reels", "quote", "sphere"]


def public_data(d, rev, wall):
    d = dict(d)
    d.pop("tree", None)
    d.pop("people", None)          # капитаны и наставники
    d.pop("reels", None)           # сырой список роликов: миллионники берутся из cases
    st = dict(d["stats"])
    st.pop("unattributed", None)
    d["stats"] = st
    cases = []
    for c in d["cases"]:
        if c.get("draft"):         # кейсы «на доработке» — только во внутренней
            continue
        mil = c.get("sourceGroup") == "Рилсы-миллионники"
        keep = MIL_KEEP if mil else CASE_KEEP
        x = {k: c[k] for k in keep if k in c}
        if mil and x.get("text"):
            x["text"] = x["text"].split("⚠️")[0].strip()   # служебная пометка «цифру не проверяли» — только во внутренней
        if mil and "quote" in x:
            q = dict(x["quote"])
            q.pop("src", None)
            x["quote"] = q
        # кейсы без Instagram и без бейджа на странице не участвуют
        if not mil and not x.get("instagram") and not (x.get("badge") and x.get("categories")):
            continue
        cases.append(x)
    d["cases"] = cases
    d["razbory"] = [{k: v for k, v in r.items() if k != "link"} for r in d.get("razbory", [])]
    d["accounts"] = [{k: a[k] for k in ACC_KEEP if k in a} for a in d["accounts"] if a.get("photo")]
    teams = len({v.get("tm") for v in wall if v.get("ph") and v.get("tm")})
    d["wallTeams"] = teams
    wall = [{k: v[k] for k in ("id", "h", "n", "ph", "t", "dt", "b", "g") if k in v} for v in wall]
    return d, rev, wall


def cut_variants(html, variant):
    def keep(m):
        return m.group(2) if m.group(1) == variant else ""
    html = re.sub(r"<!--@if (\w+)-->(.*?)<!--@endif-->", keep, html, flags=re.S)
    html = re.sub(r"/\*@if (\w+)\*/(.*?)/\*@endif\*/", keep, html, flags=re.S)
    left = re.findall(r"@if \w+|@endif", html)
    if left:
        sys.exit(f"[{variant}] непарные метки @if/@endif: {left[:5]}")
    return html


def fill(html, datasets):
    for bid in datasets:
        mark = TAG.format(id=bid) + MARK.format(id=bid) + "</script>"
        if html.count(mark) != 1:
            sys.exit(f"В шаблоне нет ровно одной метки {mark!r}")
        html = html.replace(mark, TAG.format(id=bid) + minify(datasets[bid]) + "</script>")
    return html


def build_source():
    html = TEMPLATE.read_text(encoding="utf-8")
    d, rev, wall = scrub(load("data"), load("rev-data"), load("wall-data"))
    return fill(html, {"data": d, "rev-data": rev, "wall-data": wall})


PASSPORT = ROOT / "data" / "passport.json"   # паспорт кейсов «до → после» (tools/passport_from_base.py)


def passport(public):
    p = json.loads(PASSPORT.read_text(encoding="utf-8")) if PASSPORT.exists() else {"meta": {}, "items": []}
    items = p["items"]
    if public:  # внешняя: только публичные аккаунты, которые есть на сайте; без служебных полей
        items = [{k: v for k, v in it.items() if k not in ("kind", "result")} for it in items if it.get("public")]
    items = [dict(it, bio=clean_bio(it["bio"])) if it.get("bio") else it for it in items]
    return {"meta": p["meta"], "items": items}


AIRAT_FILE = ROOT / "data" / "airat.json"   # подписчики Айрата: обновляет tools/followers_refresh.py


def airat():
    a = json.loads(AIRAT_FILE.read_text(encoding="utf-8"))
    return a["followers"], a["date"]


def subs_total():
    """Счётчик подписчиков клуба: все уникальные аккаунты участников (кейсы + паспорт + проверенные через Apify) + Айрат.
    Пересчитывается при каждой сборке — растёт сам, когда добавляются кейсы или обновляются цифры."""
    d = load("data")
    p = json.loads(PASSPORT.read_text(encoding="utf-8")) if PASSPORT.exists() else {"items": []}
    f = {}  # ник → (подписчики, дата); берём самую свежую цифру
    for a in d["accounts"]:
        if a.get("followers") is not None and not a.get("gone"):
            f[a["handle"].lower()] = (a["followers"], a.get("checked") or "")
    for i in p["items"]:
        h = i["handle"].lower()
        if i.get("now") is not None and (h not in f or (i.get("nowDate") or "") > f[h][1]):
            f[h] = (i["now"], i.get("nowDate") or "")
    for fn in sorted(ROOT.glob("data/apify_ig_*.json")):  # участники из анкет и архива чатов, проверенные через Apify
        for a in json.loads(fn.read_text(encoding="utf-8")):
            h = a["handle"].lower()
            if a.get("followers") is not None and (h not in f or (a.get("checked") or "") > f[h][1]):
                f[h] = (a["followers"], a.get("checked") or "")
    f.pop("airat_shakurov", None)
    members = sum(v[0] for v in f.values())
    ds = sorted(v[1] for v in f.values() if v[1])
    ru = lambda x: ".".join(reversed(x.split("-")))
    dates = ru(ds[0]) if ds[0] == ds[-1] else f"{ru(ds[0])[:5]}–{ru(ds[-1])}"
    sp = lambda n: f"{n:,}".replace(",", " ")
    AIRAT = airat()
    total = members + AIRAT[0]
    n = len(f)
    one = n % 10 == 1 and n % 100 != 11
    few = 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14
    nWord = "участник" if one else "участника" if few else "участников"
    return {"total": str(total), "totalF": sp(total), "membersF": sp(members), "nF": sp(n), "nWord": nWord, "nGen": "участника" if one else "участников",
            "airatF": sp(AIRAT[0]), "airatDate": ru(AIRAT[1]), "dates": dates}


def lint_reviews(mr):
    """Отзывы марафона (кружки на внешней): имя — человек или бренд, а не слово из шапки профиля; без «🔥!» в заголовке."""
    bad = []
    for r in mr:
        n, ni, t = r.get("name") or "", r.get("niche") or "", r.get("title") or ""
        if not n or re.match(r"(и|по|для|в) ", ni) or re.search(r"[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F]\s*!$|\?!$|»!$", t) \
                or is_raw(r.get("t")):
            bad.append(r.get("h"))
    if bad:
        sys.exit(f"Отзывы марафона: поправь имя/нишу/заголовок в data/data.json → marathonReviews: {bad}")


def build_variant(cfg):
    html = cut_variants(SITE.read_text(encoding="utf-8"), cfg["variant"])
    d, rev, wall = scrub(load("data"), load("rev-data"), load("wall-data"))
    if cfg.get("publicData"):
        d, rev, wall = public_data(d, rev, wall)
    html = html.replace("{{cfg}}", minify({k: cfg[k] for k in ("variant", "links", "version", "botUtm")}))
    for k, v in subs_total().items():
        html = html.replace("{{subs.%s}}" % k, v)
    html = html.replace("{{title}}", cfg["title"]).replace("{{version}}", cfg["version"])
    # скорость: отзывы марафона — отдельным тегом ниже основных блоков; разборы и уроки на сайтах не показываются;
    # стена благодарностей во внешней версии не выводится
    d = dict(d)
    mr = d.pop("marathonReviews", [])
    lint_reviews(mr)
    d.pop("razbory", None)
    d.pop("gifts", None)
    if cfg["variant"] == "external":
        wall = []
    html = fill(html, {"data": d, "rev-data": rev, "wall-data": wall, "mr-data": mr,
                       "passport-data": passport(cfg.get("publicData"))})
    if "{{" in re.sub(r'<script id="[\w-]+" type="application/json">.*?</script>', "", html, flags=re.S):
        sys.exit(f"[{cfg['variant']}] остались незаполненные {{{{…}}}}")
    if cfg.get("publicData"):
        bad = [w for w in FORBIDDEN_EXTERNAL if w in html]
        if bad:
            sys.exit(f"[{cfg['variant']}] во внешней версии нашлись запрещённые строки: {bad}")
    return html


def targets():
    out = [(OUT, build_source)]
    for p in sorted((ROOT / "config").glob("*.json")):
        cfg = json.loads(p.read_text(encoding="utf-8"))
        out.append((ROOT / cfg["out"], lambda cfg=cfg: build_variant(cfg)))
    return out


def extract():
    html = OUT.read_text(encoding="utf-8")
    for bid, path in BLOCKS.items():
        rx = re.compile(re.escape(TAG.format(id=bid)) + r"(.*?)</script>", re.S)
        found = rx.findall(html)
        if len(found) != 1:
            sys.exit(f"В index.html не найден ровно один блок {bid}")
        obj = json.loads(found[0])
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        html = rx.sub(lambda m: TAG.format(id=bid) + MARK.format(id=bid) + "</script>", html)
    TEMPLATE.parent.mkdir(exist_ok=True)
    TEMPLATE.write_text(html, encoding="utf-8")
    print("Вынуто:", ", ".join(str(p.relative_to(ROOT)) for p in [TEMPLATE, *BLOCKS.values()]))


def main():
    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    if arg == "--extract":
        extract()
        arg = "--check"
    bad = []
    for path, make in targets():
        html = make()
        if arg == "--check":
            if not path.exists() or path.read_text(encoding="utf-8") != html:
                bad.append(path.name)
            continue
        path.write_text(html, encoding="utf-8")
        print(f"Собрано: {path.name} ({len(html.encode('utf-8')):,} байт)")
    if arg == "--check":
        if bad:
            sys.exit("ОТЛИЧАЕТСЯ: " + ", ".join(bad) + " — запусти python3 build.py")
        print("OK: все файлы совпадают со сборкой")


if __name__ == "__main__":
    main()
