"""Сортаменты для читалки: папка хранилища «Сортамент» -> sortament.html (таблицы с фильтрами) и строки поискового индекса.
Файл сортамента (генераторы — tools/sortament/gen_*.py): YAML-шапка, «# Заголовок», картинка и легенда до «## Таблица 1»,
таблица (первый столбец «Профиль»), список «- L30x4: ix 0,8 → 0,9 (-11,3 %); …» исправленных значений, хвост."""
import html
import re
import shutil
import subprocess

SLUG = "sortament"


def units(meta):
    """Поле YAML «единицы»: «h, b — мм; I — см⁴; …» -> {столбец или первая буква: единица}."""
    u = {}
    for part in str(meta.get("единицы", "")).split(";"):
        if " — " in part:
            names, val = part.rsplit(" — ", 1)
            for n in names.split(","):
                u[n.strip()] = val.strip()
    return u


def unit(col, u=None):
    if u:
        for k in (col, col[0] if col[0] in "IWSi" else None):
            if k in u:
                return u[k]
    if col in ("Профиль", "сокр", "tga"):
        return ""
    if re.match(r"^(z0|x0|y0)$", col) or col[0] == "i":
        return "см"
    return {"I": "см⁴", "W": "см³", "S": "см³", "A": "см²", "m": "кг/м"}.get(col[0], "мм")


def col_html(col):
    if col == "сокр":
        return "сокр."
    if col == "tga":
        return "tg <i>α</i>"
    m = re.match(r"^([A-Za-z])([a-z0-9]+)$", col)
    if m and col not in ("Профиль",):
        return f"<i>{m.group(1)}</i><sub>{m.group(2)}</sub>"
    return f"<i>{html.escape(col)}</i>" if len(col) <= 2 else html.escape(col)


def parse_file(path, parse_front):
    meta, body = parse_front(path.read_text(encoding="utf-8"))
    title = re.search(r"^# (.+)$", body, re.M).group(1).strip()
    head_md = body[body.index("\n", body.index("# ")):body.index("## Таблица 1")]
    lines = body[body.index("## Таблица 1"):].splitlines()
    rows = [l for l in lines if l.startswith("|")]
    cols = [c.strip() for c in rows[0].strip("|").split("|")]
    data = [[c.strip() for c in r.strip("|").split("|")] for r in rows[2:]]
    tail = "\n".join(lines[lines.index(rows[-1]) + 1:])
    fixed = {}
    for m in re.finditer(r"^- (\S+): (.+)$", tail, re.M):
        for part in m.group(2).split("; "):
            f = re.match(r"(\S+) (\S+) → (\S+) \(([^)]+)\)", part)
            if f:
                fixed[(m.group(1), f.group(1))] = (f.group(2), f.group(4))
    return dict(meta=meta, title=title, head_md=head_md, cols=cols, data=data, tail=tail, fixed=fixed,
                oboz=meta.get("обозначение", path.stem), tab=meta.get("вкладка") or meta.get("обозначение", path.stem))


def build(vault, out, slugify, parse_front, run_pandoc, header, ver):
    folder = vault / "Сортамент"
    if not folder.is_dir():
        return None
    files = [p for p in sorted(folder.glob("*.md")) if "указатель" not in p.name]
    gosts = [parse_file(p, parse_front) for p in files]
    if not gosts:
        return None
    img_out = out / SLUG / "images"
    img_out.mkdir(parents=True, exist_ok=True)
    if (folder / "images").is_dir():
        for f in (folder / "images").iterdir():
            shutil.copy2(f, img_out / f.name)

    tabs, secs, items = [], [], []
    for gi, g in enumerate(gosts):
        gs = slugify(g["tab"])
        head_html = run_pandoc(g["head_md"].replace("](images/", f"]({SLUG}/images/"))[0]
        tail_html = run_pandoc(g["tail"])[0]
        cols = g["cols"]
        ths = "".join(f'<th data-c="{i}" title="Сортировать">{col_html(c)}<span class="u">{unit(c, units(g["meta"]))}</span></th>'
                      for i, c in enumerate(cols))
        flt = "".join(
            '<th><input class="cf" data-c="0" placeholder="100x" title="Часть имени: 100, 100x1, x10"></th>' if i == 0 else
            ('<th><input type="checkbox" class="cs" title="Только сокращённый сортамент"></th>' if c == "сокр" else
             f'<th><input class="cf" data-c="{i}" placeholder="…" title="Число — равно; >5, <5, 5-8 — диапазон"></th>')
            for i, c in enumerate(cols))
        trs = []
        for r in g["data"]:
            name = r[0]
            rid = f"{gs}-{name}"
            tds = []
            for i, (c, v) in enumerate(zip(cols, r)):
                fx = g["fixed"].get((name, c))
                if i == 0:
                    tds.append(f"<td>{html.escape(v)}</td>")
                elif fx:
                    tds.append(f'<td class="fx" title="Исправлено; в исходной таблице {fx[0]} ({fx[1]})">{v}</td>')
                else:
                    tds.append(f"<td>{v}</td>")
            cls = ' class="sh"' if "сокр" in cols and r[cols.index("сокр")] else ""
            trs.append(f'<tr id="{html.escape(rid)}"{cls}>' + "".join(tds) + "</tr>")
            vals = " ".join(f"{c} {v}" for c, v in zip(cols[2:], r[2:]))
            alt = name[1:] if name[0] in "LUI" else name
            lab = f"{name} · {g['oboz']}" if g["tab"] == g["oboz"] else f"{name} · {g['meta'].get('профиль', '')} · {g['oboz']}"
            items.append([rid, lab, f"{g['meta'].get('профиль', '')} {g['title']} {name} {alt} "
                          f"{alt.replace('x', 'х')} {alt.replace('x', '×')} {vals}"])
        on = ' class="on"' if gi == 0 else ""
        tabs.append(f'<button data-g="{gs}"{on}>{html.escape(g["tab"])}</button>')
        secs.append(f'<section class="gost" data-g="{gs}"{"" if gi == 0 else " hidden"}>'
                    f'<h2>{html.escape(g["title"])}</h2><div class="shead">{head_html}</div>'
                    f'<p class="cnt"></p><table class="srt"><thead><tr>{ths}</tr><tr class="flt">{flt}</tr></thead>'
                    f'<tbody>{"".join(trs)}</tbody></table>'
                    f'<details class="stail"><summary>Исправления и сверка</summary>{tail_html}</details></section>')
    page = f"""<!DOCTYPE html>
<html lang="ru"><head><meta charset="utf-8">
<script>try{{if(localStorage.getItem("nrTheme")==="dark")document.documentElement.dataset.theme="dark"}}catch(e){{}}</script>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Сортамент — читалка</title>
<link rel="stylesheet" href="assets/reader.css?v={ver}">
</head><body data-slug="{SLUG}">
{header.format(dtitle="Сортамент стальных профилей", onlyhide='')}
<main class="sort"><div class="gtabs">{''.join(tabs)}</div>
{''.join(secs)}
</main>
<script src="assets/sortament.js?v={ver}"></script>
<script src="assets/reader.js?v={ver}"></script>
</body></html>"""
    (out / f"{SLUG}.html").write_text(page, encoding="utf-8")
    return dict(gosts=[(g["tab"], g["title"], len(g["data"])) for g in gosts], items=items)
