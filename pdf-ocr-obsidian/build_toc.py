"""Оглавление (навигация) по страничным файлам документа.

Запуск из корня проекта:
    PYTHONIOENCODING=utf-8 python -X utf8 -I "$HOME/.claude/skills/pdf-ocr-obsidian/build_toc.py" "<папка документа>"
Страничные файлы — «<краткое> стр. NNN–MMM.md» (краткое обозначение — «СП 16» из «СП 16.13330.2017»,
иначе обозначение целиком; берётся из поля «обозначение» YAML-шапки первого файла, а если там есть поле
«краткое» — из него, напр. для пособий). Подзаголовки ##–####; рисунки — «Рисунок N …» или «**Черт. N. …**».
Пишет <папка документа>/<краткое> — оглавление.md: разделы и подразделы (ссылка на заголовок в файле + страница PDF),
под каждым — пункты (ссылка на файл + страница PDF), затем перечни таблиц и рисунков.
Страничные файлы не меняет. Перезапускать после правки заголовков, пунктов, таблиц или рисунков.
"""
import glob, os, re, sys

doc = sys.argv[1]
files = sorted(glob.glob(os.path.join(doc, '* стр. *.md')))
if not files:
    sys.exit('нет файлов «<краткое> стр. *.md» в ' + doc)

def short_name(f):
    m = re.search(r'^обозначение:\s*"([^"]+)"', open(f, encoding='utf-8').read(), re.M)
    if not m:
        sys.exit('нет поля «обозначение» в ' + f)
    d = m.group(1)
    kk = re.search(r'^краткое:\s*"([^"]+)"', open(f, encoding='utf-8').read(), re.M)   # пособия: явное краткое имя
    if kk:
        return kk.group(1)
    k = re.match(r'(СП \d+)\.', d)
    return k.group(1) if k else d

SHORT = short_name(files[0])

PAGE = re.compile(r'\[Страница (\d+) исходного PDF\]\(([^)#]*)#page=\d+\)')
ITEM = re.compile(r'^\*\*([0-9А-ЯA-Z]+(?:\.[0-9]+[а-я]?)+)\.?\*\*')
TAB = re.compile(r'^\*\*Таблица ([^*]+?)(?:\\\*)?\*\*(?!\s*\()\s*(?:-\s*(.*))?$')   # «(» в названии допустима; «(продолжение)» отсекается ниже
FIG = re.compile(r'^Рисунок ([0-9A-ZА-Я][0-9A-ZА-Яа-я.]*(?:\\\*)?)(?:\s+[-–—]\s+(.*))?$')
CHERT = re.compile(r'^\*\*(Черт|Рис)\. ([0-9А-Я][0-9А-Яа-я.()]*?)\.\s+(.+?)\*\*$')   # пособия: «Черт. 5. Схема…», «Рис. 5(2). …»
MAP = re.compile(r'^\*\*(Карта\s+\d+(?:,?[а-я])?)\.\s+(.+)\*\*$', re.IGNORECASE)

def flink(f):
    # как ссылки на рисунки в проекте: кодируется только пробел
    return os.path.basename(f).replace(' ', '%20')

def hlink(f, heading):
    # Obsidian: файл.md#Текст заголовка (пробелы — %20)
    return flink(f) + '#' + heading.replace(' ', '%20').replace('(', '%28').replace(')', '%29')

pdf = None
toc = []        # [level, text, file, page, items]
tables, figs, maps = [], [], []
title = None
for f in files:
    page = None
    lines = open(f, encoding='utf-8').read().split('\n')
    for k, l in enumerate(lines):
        m = PAGE.search(l)
        if m:
            page = int(m.group(1)); pdf = pdf or m.group(2)
            continue
        if l.startswith('# ') and title is None:
            title = l[2:].strip()
        if l.startswith('## ') or l.startswith('### ') or l.startswith('#### '):
            lvl = len(l.split(' ', 1)[0])
            text = l[lvl + 1:].strip()
            shown = text
            if text.startswith('Приложение'):
                nxt = next((x for x in lines[k + 1:k + 4] if x.strip()), '')
                if nxt.startswith('**') and nxt.endswith('**') and not nxt.startswith('**Таблица'):
                    shown = text + '. ' + nxt.strip('*').rstrip('\\')   # «…сред\***» — знак сноски у названия отбрасывается
            toc.append([lvl, shown, text, f, page, []])
            continue
        l = re.sub(r'^> ?', '', l)   # пособия: текст СНиП цитатой «> **5.5.** …», «> **Таблица 1(1)**»
        m = ITEM.match(l)
        if m and toc:
            toc[-1][5].append((m.group(1), f, page))
            continue
        m = TAB.match(l)
        if m and 'продолжение' not in l:
            tables.append((m.group(1).strip(), (m.group(2) or '').strip(), f, page))
            continue
        m = FIG.match(re.sub(r'^\*\*(Рисунок [^*]+)\*\*', r'\1', l))
        if m:
            figs.append(('Рисунок ' + m.group(1), (m.group(2) or '').strip(), f, page))
            continue
        m = CHERT.match(l)
        if m:
            figs.append((m.group(1) + '. ' + m.group(2), m.group(3).strip(), f, page))
            continue
        m = MAP.match(l)
        if m:
            maps.append((m.group(1), m.group(2), f, page))

def pg(p):
    return f'[стр. {p}]({pdf}#page={p})' if p else ''

out = ['---', 'назначение: "Навигация по документу (собрано tools/build_toc.py; вручную не править)"', '---', '',
       f'# {title} — оглавление', '',
       'Раздел — ссылка на заголовок в страничном файле; пункт — ссылка на файл, в котором он начинается; '
       '«стр. N» — страница исходного PDF.', '',
       '- [Разделы и пункты](#Разделы%20и%20пункты)', '- [Таблицы](#Таблицы)', '- [Рисунки](#Рисунки)', '',
       '## Разделы и пункты', '']
if maps:
    out.insert(out.index('## Разделы и пункты') - 1, '- [Карты](#Карты)')
for lvl, shown, text, f, p, items in toc:
    ind = '  ' * (lvl - 2)
    out.append(f'{ind}- [{shown}]({hlink(f, text)}) · {pg(p)}')
    if items:
        out.append(f'{ind}  ' + ' · '.join(f'[{n}]({flink(fi)}) ({pi})' for n, fi, pi in items))
out += ['', '## Таблицы', '']
for n, name, f, p in tables:
    out.append(f'- [Таблица {n}]({flink(f)})' + (f' — {name}' if name else '') + f' · {pg(p)}')
out += ['', '## Рисунки', '']
for n, name, f, p in figs:
    out.append(f'- [{n}]({flink(f)})' + (f' — {name}' if name else '') + f' · {pg(p)}')
if maps:
    out += ['', '## Карты', '']
    for label, name, f, p in maps:
        out.append(f'- [{label}]({flink(f)}) — {name} · {pg(p)}')
dst = os.path.join(doc, SHORT + ' — оглавление.md')
open(dst, 'w', encoding='utf-8', newline='\n').write('\n'.join(out) + '\n')
print(dst, 'разделов', len(toc), 'пунктов', sum(len(x[5]) for x in toc), 'таблиц', len(tables), 'рисунков', len(figs))
