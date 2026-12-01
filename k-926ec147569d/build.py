#!/usr/bin/env python3
"""Сборка сайта кейсов «Миллион счастливых с Жёлтым».

    python3 build.py            собрать index.html из src/template.html + data/*.json
    python3 build.py --check    проверить, что index.html совпадает со сборкой (ничего не пишет)
    python3 build.py --extract  обратная операция: вынуть данные из index.html в data/ и src/
                                (нужна, только если кто-то поправил index.html руками)

Править: разметку/стили/скрипты — в src/template.html, данные — в data/*.json.
index.html руками не трогать: его перезапишет следующая сборка.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TEMPLATE = ROOT / "src" / "template.html"
OUT = ROOT / "index.html"

# id тега <script type="application/json"> → файл с данными
BLOCKS = {
    "data": ROOT / "data" / "data.json",
    "rev-data": ROOT / "data" / "rev.json",
    "wall-data": ROOT / "data" / "wall.json",
}

TAG = '<script id="{id}" type="application/json">'
MARK = "{{{{json:{id}}}}}"  # {{json:data}}


def minify(obj):
    s = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    return s.replace("</", "<\\/")  # чтобы текст кейса не закрыл тег <script>


def build():
    html = TEMPLATE.read_text(encoding="utf-8")
    for bid, path in BLOCKS.items():
        mark = TAG.format(id=bid) + MARK.format(id=bid) + "</script>"
        if html.count(mark) != 1:
            sys.exit(f"В шаблоне нет ровно одной метки {mark!r}")
        data = json.loads(path.read_text(encoding="utf-8"))
        html = html.replace(mark, TAG.format(id=bid) + minify(data) + "</script>")
    return html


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
    html = build()
    if arg == "--check":
        if OUT.read_text(encoding="utf-8") == html:
            print("OK: index.html совпадает со сборкой")
        else:
            sys.exit("ОТЛИЧАЕТСЯ: index.html не совпадает со сборкой — запусти python3 build.py")
        return
    OUT.write_text(html, encoding="utf-8")
    print(f"Собрано: index.html ({len(html.encode('utf-8')):,} байт)")


if __name__ == "__main__":
    main()
