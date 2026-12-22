#!/usr/bin/env python3
"""Читалка нормативов: сборка статического HTML-сайта из базы norms (основной источник) и хранилища Obsidian.

Запуск:  python tools/reader/build_reader.py [--norms ПАПКА] [--vault ПАПКА] [--extra ПАПКА ...] [--out ПАПКА] [--sources ПАПКА] [--only "СП 63"]

Поддерживаются два формата папок документов:
  1) постраничный (`<краткое> стр. NNN–MMM.md`, оглавления `… — оглавление.md` не используются);
  2) пораздельный (`rumata-ap/norms`: 1 файл = 1 раздел, порядок по `Содержание.md` / корневому файлу,
     метки страниц `<!-- page: N -->`, картинки в `images/`, `media/`, `assets/` и `![[...]]`).
Документ, который есть в нескольких источниках, берётся из первого по порядку: norms, Obsidian, --extra.
Сортамент — из Obsidian. Источники только читаются.
Результат — папка с index.html, <slug>.html на документ, assets/ и <slug>/...;
открывается в браузере двойным щелчком по index.html (сервер не нужен).
"""
import argparse
import html
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import sortament

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
DEF_NORMS = Path(r"D:\C_All\norms")
# Временно берутся из Obsidian, хотя есть в norms: spkey -> причина. Убрать строку, когда причина устранена.
VAULT_FIRST = {"16.13330": "в rumata-ap/norms нет 116 файлов рисунков (images/sp16_*.png, table*.png), проверено 22.12.2026"}
DEF_VAULT = Path(r"D:\CloudDisk\Документы\ObsidianVault\Нормативы")
DEF_OUT = REPO / "reader"
DEF_SOURCES = REPO / "sources"
PANDOC = Path(os.environ.get("LOCALAPPDATA", "")) / "Pandoc" / "pandoc.exe"
VER = str(int(time.time()))  # метка версии для обхода кэша браузера

# ---------------------------------------------------------------- документы

TRANSLIT = dict(zip("абвгдеёжзийклмнопрстуфхцчшщъыьэюя",
                    ["a", "b", "v", "g", "d", "e", "e", "zh", "z", "i", "y", "k", "l", "m", "n", "o", "p",
                     "r", "s", "t", "u", "f", "h", "c", "ch", "sh", "sch", "", "y", "", "e", "yu", "ya"]))


def slugify(s):
    s = "".join(TRANSLIT.get(c, c) for c in s.lower())
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return re.sub(r"^sp-(\d)", r"sp\1", s)


def parse_front(text):
    meta = {}
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end > 0:
            for line in text[3:end].splitlines():
                m = re.match(r'^([^\s:#][^:]*):\s*"?(.*?)"?\s*$', line)
                if m:
                    meta[m.group(1).strip()] = m.group(2)
            text = text[end + 4:].lstrip("\n")
    return meta, text


MEDIA_EXTS = {".png", ".jpg", ".jpeg", ".svg", ".gif", ".webp", ".bmp"}
MEDIA_DIRS = ("images", "media", "assets")
ROMAN = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7, "VIII": 8, "IX": 9, "X": 10,
         "XI": 11, "XII": 12, "XIII": 13, "XIV": 14, "XV": 15, "XVI": 16, "XVII": 17, "XVIII": 18, "XIX": 19, "XX": 20}
WIKILINK_RE = re.compile(r"(?<!!)\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|([^\]]+))?\]\]")
WIKILOCAL_RE = re.compile(r"(?<!!)\[\[#([^\]|]+?)(?:\\?\|([^\]]+))?\]\]")
WIKIIMG_RE = re.compile(r"!\[\[([^\]|]+?)(?:\|([^\]]*))?\]\]")


def natural_section_key(path):
    s = path.stem.strip()
    sl = s.lower()
    if sl.startswith("предисловие"):
        return (0, 0, (), s)
    if sl.startswith("введение"):
        return (0, 1, (), s)
    if sl.startswith("область применения"):
        return (0, 2, (), s)
    if sl.startswith("постановление"):
        return (0, 3, (), s)
    if sl.startswith("положение"):
        return (0, 4, (), s)
    m = re.match(r"^(?:п\.\s*)?(\d+(?:\.\d+)*)\b", s)
    if m:
        return (1, 0, tuple(int(x) for x in m.group(1).split(".")), s)
    m = re.match(r"^([IVX]+)\.\s", s)
    if m and m.group(1) in ROMAN:
        return (1, 1, (ROMAN[m.group(1)],), s)
    m = re.match(r"^Раздел\s+([IVX]+|\d+)\b", s, re.I)
    if m:
        tok = m.group(1).upper()
        n = ROMAN.get(tok, int(tok) if tok.isdigit() else 999)
        return (1, 2, (n,), s)
    if sl.startswith("приложение"):
        m = re.match(r"^приложение\s+([а-яa-z0-9]+)", sl)
        return (2, 0, (m.group(1) if m else "",), s)
    m = re.match(r"^([А-ЯЁ])\s+", s)
    if m:
        return (2, 1, (m.group(1),), s)
    if sl.startswith("библиограф"):
        return (3, 0, (), s)
    return (4, 0, (), s)


def find_toc_file(folder, mds):
    by_low = {f.name.lower(): f for f in mds}
    for name in ("содержание.md", "оглавление.md", "readme.md"):
        if name in by_low:
            return by_low[name]
    for f in mds:
        if f.stem.startswith(("СП", "ПП РФ", "ГОСТ", "ОДМ")):
            txt = f.read_text(encoding="utf-8", errors="replace")
            if "[[" in txt:
                return f
    return None


def collect_section_files(folder, mds, toc_file):
    by_stem = {f.stem: f for f in mds}
    by_stem_low = {f.stem.lower(): f for f in mds}
    skip = set()
    if toc_file:
        skip.add(toc_file)
    for f in mds:
        nl = f.name.lower()
        if f.name.startswith("_") or nl in ("содержание.md", "оглавление.md", "readme.md"):
            skip.add(f)
        elif toc_file and f != toc_file and (f.stem.startswith("СП") or nl.startswith("навигационная карта")):
            txt = f.read_text(encoding="utf-8", errors="replace")
            if len(WIKILINK_RE.findall(txt)) >= 5 and len(txt) < 15000:
                skip.add(f)

    def resolve_link(target):
        t = target.strip()
        if t.endswith(".md"):
            t = t[:-3]
        if "/" in t:
            t = t.rsplit("/", 1)[-1]
        return by_stem.get(t) or by_stem_low.get(t.lower())

    ordered = []
    seen = set()

    def add_file(f):
        if f in seen or f in skip:
            return
        seen.add(f)
        ordered.append(f)
        # Если в конце/теле файла есть отдельные строки-ссылки [[Подраздел]], вставить их сразу следом
        txt = f.read_text(encoding="utf-8", errors="replace")
        for line in txt.splitlines():
            ms = re.match(r"^\s*\[\[([^\]|#]+)(?:\|[^\]]+)?\]\]\s*$", line)
            if ms:
                sub = resolve_link(ms.group(1))
                if sub and sub not in seen and sub not in skip:
                    add_file(sub)

    if toc_file:
        txt = toc_file.read_text(encoding="utf-8", errors="replace")
        for m in WIKILINK_RE.finditer(txt):
            f = resolve_link(m.group(1))
            if f:
                add_file(f)

    rest = sorted((f for f in mds if f not in seen and f not in skip), key=natural_section_key)
    for f in rest:
        add_file(f)
    return ordered


def parse_section_meta(folder, toc_file):
    title, oboz, edition = "", "", ""
    if toc_file:
        txt = toc_file.read_text(encoding="utf-8", errors="replace")
        meta, body = parse_front(txt)
        oboz = meta.get("обозначение", "")
        edition = meta.get("редакция", "")
        for line in body.splitlines():
            s = line.strip()
            if not title and s.startswith("# "):
                title = s[2:].strip()
            elif not edition and re.match(r"^\*\*Редакция:\*\*", s):
                edition = re.sub(r"^\*\*Редакция:\*\*\s*", "", s).strip()
            elif not edition and re.search(r"Изменени[а-яё]+", s, re.I) and len(s) < 120:
                m = re.search(r"\(([^()]*Изменени[^()]*)\)", s, re.I)
                if m:
                    edition = m.group(1).strip()
    if not edition and title:
        m = re.search(r"\(([^()]*Изменени[^()]*)\)", title, re.I)
        if m:
            edition = m.group(1).strip()

    # Обозначение, spkey, year, short
    probe = title or folder.name
    m_sp = re.search(r"(?:СП|SP)\s*(\d+)\.(\d+)(?:\.(\d{4}))?", probe, re.I)
    if not m_sp:
        m_sp = re.search(r"(?:СП|SP)\s*(\d+)\.(\d+)(?:\.(\d{4}))?", folder.name, re.I)
    spkey = f"{m_sp.group(1)}.{m_sp.group(2)}" if m_sp else None
    year = m_sp.group(3) if m_sp else None
    if spkey and not oboz:
        oboz = f"СП {spkey}" + (f".{year}" if year else "")
    if not oboz:
        m_g = re.search(r"(ГОСТ(?:\s+Р)?\s*[\d.\-]+)", probe)
        m_o = re.search(r"(ОДМ\s*[\d.\-]+)", probe)
        if m_g:
            oboz = m_g.group(1).strip()
        elif m_o:
            oboz = m_o.group(1).strip()
        elif folder.name.upper().startswith("GOST_"):
            oboz = folder.name.replace("GOST_R_", "ГОСТ Р ").replace("GOST_", "ГОСТ ").replace("_", " ")
        elif folder.name.upper().startswith("ODM"):
            oboz = "ОДМ " + folder.name[3:].lstrip("_ ")
        elif folder.name == "ПП87":
            oboz = "ПП РФ 87"
        else:
            oboz = folder.name

    # Для пособий по СП не назначать spkey самого СП, чтобы не было конфликта ссылок и дублей
    if re.search(r"пособи[ея]|руководств", folder.name, re.I):
        spkey = None
        short = folder.name
        oboz = folder.name
    elif spkey:
        short = f"СП {m_sp.group(1)}"
    else:
        short = oboz

    if not title:
        title = oboz
    return short, oboz, title, edition, spkey, year


class Doc:
    def __init__(self, folder, mode="pages"):
        self.folder = folder
        self.mode = mode
        self.toc_file = None
        self.media_map = {}       # lower filename -> rel posix path in doc.folder
        self.meta_files = []      # (файл, meta)
        self.title = ""
        self.oboz = ""
        self.edition = ""
        self.pdf_base = None
        self.blocks = []          # HTML верхнего уровня
        self.anchors = {}         # id -> (индекс блока, подпись)
        self.points = []          # порядок пунктов для оглавления
        self.toc = []             # (уровень, id, текст)
        self.tables = []          # (id, подпись)
        self.figures = []
        self.math_fail = []
        self.spkey = None
        self.year = None

        if mode == "pages":
            self.files = sorted(p for p in folder.glob("*.md") if " стр. " in p.name)
            self.short = self.files[0].name.split(" стр. ")[0]
            self.slug = slugify(self.short)
            m = re.search(r"\(([^()]*)\)\s*$", folder.name)
            self.edition = m.group(1) if m else ""
            m = re.match(r"СП\s*(\d+)\.(\d+)(?:\.(\d{4}))?", folder.name)
            self.spkey = f"{m.group(1)}.{m.group(2)}" if m else None
            self.year = m.group(3) if m else None
        else:
            mds = sorted(folder.glob("*.md"))
            self.toc_file = find_toc_file(folder, mds)
            self.files = collect_section_files(folder, mds, self.toc_file)
            self.short, self.oboz, self.title, self.edition, self.spkey, self.year = parse_section_meta(folder, self.toc_file)
            self.slug = slugify(self.short)

        # Индекс всех изображений папки (images/, media/, assets/ и корень)
        for sub in MEDIA_DIRS:
            d = folder / sub
            if d.is_dir():
                for p in d.rglob("*"):
                    if p.is_file() and p.suffix.lower() in MEDIA_EXTS:
                        rel = p.relative_to(folder).as_posix()
                        self.media_map.setdefault(p.name.lower(), rel)
        for p in folder.iterdir():
            if p.is_file() and p.suffix.lower() in MEDIA_EXTS:
                self.media_map.setdefault(p.name.lower(), p.name)

    @property
    def page(self):
        return f"{self.slug}.html"


# ---------------------------------------------------------------- Markdown → HTML

PAGE_LINK = re.compile(r"^\[Страница (\d+) исходного PDF\]\((\S+?)#page=(\d+)\)\s*$", re.M)
PAGE_COMMENT = re.compile(r"^<!--\s*page:\s*(\d+)\s*-->\s*$", re.M)


def load_sources_manifest(sources_dir):
    if not sources_dir:
        return {}
    mf = sources_dir / "manifest.json"
    if mf.is_file():
        return json.loads(mf.read_text(encoding="utf-8"))
    return {}


def rel_href(p, out):
    try:
        return urllib.parse.quote(Path(os.path.relpath(p, out)).as_posix(), safe="/")
    except ValueError:  # папка вывода на другом диске
        return p.resolve().as_uri()


def resolve_pdf_href(raw_base, doc, out, sources_dir, manifest):
    if sources_dir and sources_dir.is_dir():
        cand = (manifest.get(doc.slug) or manifest.get(doc.short)
                or manifest.get(doc.oboz) or manifest.get(doc.folder.name))
        if cand:
            p = sources_dir / cand
            if p.is_file():
                return rel_href(p, out)
        if raw_base:
            fname = urllib.parse.unquote(raw_base.rsplit("/", 1)[-1])
            p = sources_dir / fname
            if p.is_file():
                return rel_href(p, out)
    return raw_base


def resolve_media_href(doc, raw_path):
    p = urllib.parse.unquote(raw_path.strip()).replace("\\", "/")
    if p.startswith("./"):
        p = p[2:]
    if re.match(r"^(?:https?:|data:|file:)", p, re.I):
        return raw_path
    if (doc.folder / p).is_file():
        return f"{doc.slug}/{urllib.parse.quote(p, safe='/')}"
    fname = p.rsplit("/", 1)[-1].lower()
    if fname in doc.media_map:
        return f"{doc.slug}/{urllib.parse.quote(doc.media_map[fname], safe='/')}"
    return f"{doc.slug}/{urllib.parse.quote(p, safe='/')}"


MD_IMG_RE = re.compile(r"!\[([^\]]*)\]\(([^)\n]+)\)")


FNUM = r"\((?P<n>(?:[А-ЯA-Z]\.)?\d+(?:\.\d+)*[а-я]?)\)"
DISPLAY_RE = re.compile(r"\$\$(.+?)\$\$", re.S)
DISPLAY_NUM = re.compile(r"\s*\\q?quad\s*" + FNUM + r"\s*[.,;]?\s*$")
INLINE_NUM = re.compile(r"^\$(?P<tex>[^$\n]+)\$(?P<z>[,;.]?)\s*" + FNUM + r"[ \t]*$", re.M)


def tag_equations(md):
    r"""Номера формул, набранные текстом (`$$… \quad (10.1)$$`, `$…$, (6.1)`), — в \tag{}: по нему ставится якорь."""
    def repl(m):
        tex = m.group(1)
        if "\\tag" in tex:
            return m.group(0)
        return "$$" + DISPLAY_NUM.sub(lambda k: " \\tag{" + k.group("n") + "}", tex) + "$$"
    md = INLINE_NUM.sub(lambda m: "$$" + m.group("tex") + m.group("z") + " \\tag{" + m.group("n") + "}$$", md)
    return DISPLAY_RE.sub(repl, md)


def prepare_markdown(doc, out=None, sources_dir=None, manifest=None):
    parts = []
    raw_base = None
    manifest = manifest or {}
    included_stems = {f.stem.lower() for f in doc.files}
    for f in doc.files:
        text = f.read_text(encoding="utf-8", errors="replace")
        meta, body = parse_front(text)
        doc.meta_files.append((f.name, meta))
        doc.oboz = doc.oboz or meta.get("обозначение", "")
        lines = body.splitlines()
        # В пораздельном формате, если файл использует H1 для заголовка раздела, понижаем все заголовки на 1 уровень
        demote = doc.mode == "sections" and any(re.match(r"^#\s+", ln) for ln in lines)
        in_code = False
        out_lines = []
        for line in lines:
            if line.lstrip().startswith("```"):
                in_code = not in_code
            if not in_code:
                if doc.mode == "pages" and line.startswith("# "):
                    doc.title = doc.title or line[2:].strip()
                    continue
                if demote and re.match(r"^#{1,5}\s+", line):
                    line = "#" + line
                if doc.mode == "sections":
                    ms = re.match(r"^\s*\[\[([^\]|#]+)(?:\|[^\]]+)?\]\]\s*$", line)
                    if ms and ms.group(1).strip().lower() in included_stems:
                        continue
            m = PAGE_LINK.match(line)
            if m:
                n, base = m.group(1), m.group(2)
                raw_base = raw_base or base
                href = resolve_pdf_href(base, doc, out, sources_dir, manifest)
                doc.pdf_base = doc.pdf_base or href
                out_lines.append(f'<div class="pg" id="pg-{n}"><a href="{href}#page={n}" target="_blank" '
                                 f'title="Открыть страницу {n} исходного PDF">стр. {n}</a></div>')
                continue
            mc = PAGE_COMMENT.match(line)
            if mc:
                n = mc.group(1)
                href = doc.pdf_base or resolve_pdf_href(None, doc, out, sources_dir, manifest)
                doc.pdf_base = doc.pdf_base or href
                if href:
                    out_lines.append(f'<div class="pg" id="pg-{n}"><a href="{href}#page={n}" target="_blank" '
                                     f'title="Открыть страницу {n} исходного PDF">стр. {n}</a></div>')
                else:
                    out_lines.append(f'<div class="pg" id="pg-{n}">стр. {n}</div>')
                continue
            out_lines.append(line)
        parts.append("\n".join(out_lines))
    md = "\n\n".join(parts)
    if raw_base:
        # ссылки на страницы своего PDF («Начало на странице 10») — внутрь документа
        md = re.sub(r"\]\(" + re.escape(raw_base) + r"#page=(\d+)\)", r"](#pg-\1)", md)
    # Obsidian-вставки изображений ![[images/fig.png]] или ![[fig.png|подпись]]
    def repl_wikiimg(m):
        target = m.group(1).strip()
        alt = (m.group(2) or "").strip()
        if alt.isdigit():
            alt = ""
        return f"![{alt}]({resolve_media_href(doc, target)})"
    md = WIKIIMG_RE.sub(repl_wikiimg, md)
    # Обычные Markdown-изображения ![alt](images/...) / assets/... / media/... / flat
    md = MD_IMG_RE.sub(lambda m: f"![{m.group(1)}]({resolve_media_href(doc, m.group(2))})", md)
    # Обычные Obsidian-ссылки [[target|label]] -> label (перекрёстные ссылки расставит Linker)
    if doc.mode == "sections":
        md = tag_equations(md)
        md = WIKILOCAL_RE.sub(lambda m: (m.group(2) or m.group(1)).strip(), md)
        md = WIKILINK_RE.sub(lambda m: (m.group(2) or m.group(1)).strip(), md)
    return md


def run_pandoc(md):
    r = subprocess.run([str(PANDOC), "-f", "commonmark_x-implicit_figures-fancy_lists-gfm_auto_identifiers", "-t", "html",
                        "--math-method=mathml", "--wrap=none"],
                       input=md.encode("utf-8"), capture_output=True)
    if r.returncode:
        sys.exit("pandoc: " + r.stderr.decode("utf-8", "replace"))
    return r.stdout.decode("utf-8"), r.stderr.decode("utf-8", "replace")


TAG = re.compile(r"<(/?)([a-zA-Z][\w:-]*)(?:\s[^>]*?)?(/?)>")
VOID = {"img", "br", "hr", "col", "input", "meta", "link", "wbr", "source"}


def top_blocks(body):
    blocks, depth, start = [], 0, None
    for m in TAG.finditer(body):
        close, name, selfclose = m.group(1) == "/", m.group(2).lower(), m.group(3) == "/"
        if name in VOID or selfclose:
            if depth == 0:
                blocks.append(body[m.start():m.end()])
            continue
        if not close:
            if depth == 0:
                start = m.start()
            depth += 1
        else:
            depth -= 1
            if depth == 0:
                blocks.append(body[start:m.end()])
    return blocks


TEX_ANN = re.compile(r'<annotation encoding="application/x-tex">(.*?)</annotation>', re.S)
TAGCMD = re.compile(r"\\tag(\*?)\{((?:[^{}]|\{[^{}]*\})*)\}")
NUMRE = r"(?:[А-ЯA-Z]\.)?\d+(?:\.\d+)*[а-я]?"


def norm_num(s):
    return s.strip().rstrip(".")


def eq_label(tex):
    m = TAGCMD.search(html.unescape(tex))
    if not m:
        return None, None
    star, t = m.group(1), m.group(2)
    shown = t if star else f"({t})"
    key = re.sub(r"[()*\s]", "", t)
    return key, shown


def wrap_equations(doc, block, bi):
    def repl_math(m):
        mathml = m.group(0)
        ann = TEX_ANN.search(mathml)
        key, shown = eq_label(ann.group(1)) if ann else (None, None)
        return eq_span(doc, bi, key, shown, mathml)

    def repl_fail(m):
        tex = m.group(1)
        doc.math_fail.append(html.unescape(tex)[:120])
        key, shown = eq_label(tex)
        inner = f'<code class="tex" title="Формулу не удалось отобразить">{tex}</code>'
        return eq_span(doc, bi, key, shown, inner)

    block = re.sub(r'<math display="block".*?</math>', repl_math, block, flags=re.S)
    block = re.sub(r'<span class="math display">\\\[(.*?)\\\]</span>', repl_fail, block, flags=re.S)

    def repl_inline_fail(m):
        doc.math_fail.append(html.unescape(m.group(1))[:120])
        return f'<code class="tex" title="Формулу не удалось отобразить">{m.group(1)}</code>'

    return re.sub(r'<span class="math inline">\\\((.*?)\\\)</span>', repl_inline_fail, block, flags=re.S)


def eq_span(doc, bi, key, shown, inner):
    if not key:
        return f'<span class="eq">{inner}</span>'
    fid = f"f-{key}"
    attr = ""
    if fid not in doc.anchors:
        doc.anchors[fid] = (bi, f"формула {shown}")
        attr = f' id="{fid}"'
    return f'<span class="eq"{attr}>{inner}<span class="eqn">{shown}</span></span>'


def strip_tags(s):
    s = re.sub(r"<math.*?</math>", lambda m: " " + mathtext(m.group(0)) + " ", s, flags=re.S)
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def mathtext(mathml):
    ann = TEX_ANN.search(mathml)
    if not ann:
        return ""
    t = html.unescape(ann.group(1))
    t = TAGCMD.sub("", t)
    t = re.sub(r"\\(left|right|cdot|,|;|!|quad|qquad)", " ", t)
    return re.sub(r"\s+", " ", t).strip()


# Подпись рисунка: отдельный абзац, под картинкой в том же абзаце или цитата `> **[Рисунок 10.1]** — …`
FIGCAP = re.compile(r"<(?P<tag>p|blockquote)>\s*(?:<p>)?(?:<img[^>]*>\s*(?:<br\s*/?>)?\s*)*(?:<strong>|<em>)*\[?"
                    r"(?P<kind>Рисунок|Рис\.|Черт\.|Figure)\s+(?P<n>" + NUMRE + r")\*?\.?"
                    r"(?=\]|</strong>|</em>|\s*[-–—]|\s*</p>|[ .,])")
FIGIN = re.compile(r"<p>(?:(?!</p>).)*?(?:<br\s*/?>|\n|</em>|</strong>|/>)\s*(?:<strong>|<em>)+"
                   r"(?P<cap>(?P<kind>Рисунок)\s+(?P<n>" + NUMRE + r")\*?(?=\s*[-–—,]).*)", re.S)
FIGALT = re.compile(r'<p><img[^>]*?alt="(?P<cap>(?:Рисунок|Рис\.|Figure)\s+(?P<n>' + NUMRE + r')(?![\w.]\w)[^"]*)"')


def add_figure(doc, num, bi, b, kind, caption):
    rid = f"r-{num}"
    if rid in doc.anchors:
        return b
    doc.anchors[rid] = (bi, f"{kind} {num}")
    doc.figures.append((rid, caption))
    if b.startswith("<p>"):
        cls = "" if "<img" in b else ' class="cap fcap"'
        return f'<p{cls} id="{rid}">' + b[3:]
    return f'<blockquote id="{rid}">' + b[len("<blockquote>"):]


def structure(doc, html_body):
    blocks = top_blocks(html_body)
    captioned = {norm_num(m.group("n")) for m in (FIGCAP.match(b) or FIGIN.match(b) for b in blocks) if m}
    res = []
    hcount = 0
    for bi, b in enumerate(blocks):
        b = wrap_equations(doc, b, bi)
        m = re.match(r"<h([1-6])(?:\s[^>]*)?>(.*?)</h\1>$", b, re.S)
        if m:
            lvl, inner = int(m.group(1)), m.group(2)
            text = strip_tags(inner)
            # Заголовок таблицы (например, `#### Таблица 24 — ...` в norms)
            mt_h = re.match(r"Таблица\s+(" + NUMRE + r")\*?\.?(?:\s*[-–—.]|\s|$)", text)
            # Голый номер пункта в заголовке (`### 10.1.1`)
            mp_h = re.match(r"^(" + NUMRE + r")\.?$", text)
            if mt_h and lvl >= 3:
                num = norm_num(mt_h.group(1))
                tid = f"t-{num}"
                if tid not in doc.anchors:
                    doc.anchors[tid] = (bi, f"Таблица {num}")
                    doc.tables.append((tid, text))
                    b = f'<p class="cap tcap" id="{tid}"><strong>{inner}</strong></p>'
                else:
                    b = f'<p class="cap tcap"><strong>{inner}</strong></p>'
            elif mp_h and lvl >= 3:
                num = norm_num(mp_h.group(1))
                pid = f"p-{num}"
                if pid not in doc.anchors:
                    doc.anchors[pid] = (bi, f"п. {num}")
                    doc.points.append(num)
                    b = (f'<p class="pt" id="{pid}"><a class="pn" href="#{pid}" title="Ссылка на пункт">'
                         f'<strong>{num}</strong></a></p>')
                else:
                    b = f'<p class="pt"><strong>{num}</strong></p>'
            else:
                mm = re.match(r"((?:[А-ЯA-Z]\.)?\d+(?:\.\d+)*)\.?(?:\s|$)", text)
                ma = re.match(r"Приложение\s+([А-Я])\b", text, re.I)
                if mm:
                    hid = f"s-{mm.group(1)}"
                elif ma:
                    hid = f"app-{ma.group(1).upper()}"
                else:
                    hcount += 1
                    hid = f"h-{hcount}"
                if hid in doc.anchors:
                    hcount += 1
                    hid = f"h-{hcount}"
                doc.anchors[hid] = (bi, text)
                alias = ""
                if mm and f"p-{mm.group(1)}" not in doc.anchors:
                    doc.anchors[f"p-{mm.group(1)}"] = (bi, text)
                    alias = f'<span id="p-{mm.group(1)}"></span>'
                doc.toc.append((lvl, hid, text))
                b = f'<h{lvl} id="{hid}">{alias}{inner}</h{lvl}>'
        elif b.startswith("<p>"):
            m = re.match(r"<p><strong>(" + NUMRE + r")\.?</strong>", b)
            m_plain = (re.match(r"<p>(?:<strong>)?((?:[А-Я]\.\d+(?:\.\d+)*|\d+\.\d+(?:\.\d+)*)[а-я]?)\.?(?=\s)", b)
                       if (not m and doc.mode == "sections") else None)
            mt = re.match(r"<p>(?:<strong>)?Таблица\s+(" + NUMRE + r")\*?\.?(?:</strong>)?(?:\s*[-–—.]|\s*</p>|\s)", b)
            mf = FIGCAP.match(b) or FIGIN.match(b)
            mi = FIGALT.match(b) if not mf else None
            if m:
                num = norm_num(m.group(1))
                pid = f"p-{num}"
                if pid not in doc.anchors:
                    doc.anchors[pid] = (bi, f"п. {num}")
                    doc.points.append(num)
                    b = (f'<p class="pt" id="{pid}"><a class="pn" href="#{pid}" title="Ссылка на пункт">'
                         f'<strong>{m.group(1)}</strong></a>' + b[m.end():])
            elif m_plain:
                num = norm_num(m_plain.group(1))
                pid = f"p-{num}"
                if pid not in doc.anchors:
                    doc.anchors[pid] = (bi, f"п. {num}")
                    doc.points.append(num)
                    b = (f'<p class="pt" id="{pid}"><a class="pn" href="#{pid}" title="Ссылка на пункт">'
                         f'<strong>{m_plain.group(1)}</strong></a>'
                         + ("<strong>" if b.startswith("<p><strong>") else "") + b[m_plain.end():])
            elif mt:
                num = norm_num(mt.group(1))
                tid = f"t-{num}"
                if tid not in doc.anchors:
                    doc.anchors[tid] = (bi, f"Таблица {num}")
                    doc.tables.append((tid, strip_tags(b)))
                    b = f'<p class="cap tcap" id="{tid}">' + b[3:]
            elif mf:
                kind = "Черт." if mf.group("kind") == "Черт." else "Рисунок"
                b = add_figure(doc, norm_num(mf.group("n")), bi, b, kind, strip_tags(mf.groupdict().get("cap") or b))
            elif mi and norm_num(mi.group("n")) not in captioned:
                # подписи отдельной строкой нет — только в alt картинки
                b = add_figure(doc, norm_num(mi.group("n")), bi, b, "Рисунок", html.unescape(mi.group("cap")))
        elif b.startswith("<blockquote>") and FIGCAP.match(b):
            b = add_figure(doc, norm_num(FIGCAP.match(b).group("n")), bi, b, "Рисунок", strip_tags(b))
        elif b.startswith("<blockquote>") and "Примечание к сверке" in b[:80]:
            b = '<blockquote class="sv">' + b[len("<blockquote>"):]
        elif b.startswith("<table"):
            b = f'<div class="tw">{b}</div>'
        res.append(b)
    doc.blocks = res


# ---------------------------------------------------------------- перекрёстные ссылки

SEP = r"\s*(?:,|и|или|либо|–|—|-|\.\.\.)\s*"
DOCREF = re.compile(r"СП\s*(\d+)\.(\d+)(?:\.(\d{4}))?")
FOREIGN_AFTER = re.compile(r"^\s*\)?\s*,?\s*(?:настоящего\s+)?(СП|ГОСТ|СНиП|СТО|ТР|EN|Еврокод|ТКП|МДС|ПУЭ)\s*([\dР][\d.]*)?")
DOC_BEFORE = re.compile(r"(СП|ГОСТ|СНиП|СТО|EN)\s*[\dР][\w.\-–]*\s*[,(]?\s*$")

PATTERNS = [
    ("p", re.compile(r"(?<![\w.])(?P<kw>пп?\.|подпункт[а-яё]*|пункт[а-яё]*|подраздел[а-яё]*|раздел[а-яё]*|согласно|по|см\.)"
                     r"\s*(?P<list>" + NUMRE + r"(?:" + SEP + NUMRE + r")*)", re.I)),
    ("t", re.compile(r"(?<![\w.])(?P<kw>таблиц[а-яё]*|табл\.)\s*(?P<list>" + NUMRE + r"(?:" + SEP + NUMRE + r")*)", re.I)),
    ("r", re.compile(r"(?<![\w.])(?P<kw>рисун[а-яё]*|рис\.|черт\.|чертеж[а-яё]*)\s*(?P<list>" + NUMRE + r"(?:" + SEP + NUMRE + r")*)", re.I)),
    ("f", re.compile(r"(?<![\w.])(?P<kw>формул[а-яё]*|выражени[а-яё]*|услови[а-яё]*|неравенств[а-яё]*|уравнени[а-яё]*)"
                     r"\s*(?P<list>\(" + NUMRE + r"\*?\)(?:" + SEP + r"\(" + NUMRE + r"\*?\))*)", re.I)),
    ("app", re.compile(r"(?<![\w.])(?P<kw>приложени[а-яё]*)\s+(?P<list>[А-Я](?:" + SEP + r"[А-Я])*)(?![\w.])")),
    ("p3", re.compile(r"(?<![\w.,])(?P<list>(?:[А-Я]\.)?\d+\.\d+\.\d+(?:\.\d+)*[а-я]?|[А-Я]\.\d+\.\d+)(?![\w]|\.\d)")),
    ("f2", re.compile(r"(?<![\w])(?P<list>\((?:[А-Я]\.)?\d+\.\d+[а-я]?\)(?:" + SEP + r"\((?:[А-Я]\.)?\d+\.\d+[а-я]?\))*)")),
]
NUM_IN_LIST = re.compile(r"\(?(" + NUMRE + r")\)?\*?")
UNITS_AFTER = re.compile(r"^\s*(?:м\b|мм|см|кН|Н\b|МПа|кПа|Па|%|раз|°|т\b|кг|ч\b|сут|год|лет|шт)")


class Linker:
    def __init__(self, docs):
        self.docs = docs
        self.by_key = {d.spkey: d for d in docs if d.spkey}
        self.backrefs = {}     # (slug, id) -> [(src_slug, src_anchor, src_label)]
        self.xprev = {}        # src slug -> set((slug,id))
        self.stats = {}

    def resolve_doc(self, num1, num2):
        return self.by_key.get(f"{num1}.{num2}")

    def target_doc(self, doc, text, start, end):
        """Документ, к которому относится ссылка: свой, другой из базы или чужой (None)."""
        after = text[end:end + 60]
        m = FOREIGN_AFTER.match(after)
        if m:
            if m.group(1) == "СП" and m.group(2):
                dm = DOCREF.match(after[m.start(1):])
                if dm:
                    return self.resolve_doc(dm.group(1), dm.group(2)), dm.group(3)
            return None, None
        before = text[max(0, start - 40):start]
        m = DOC_BEFORE.search(before)
        if m:
            dm = DOCREF.search(before[m.start():])
            if dm and m.group(1) == "СП":
                return self.resolve_doc(dm.group(1), dm.group(2)), dm.group(3)
            return None, None
        return doc, None

    def link_text(self, doc, text, ctx):
        spans = []  # (start, end, slug, id, title, ed_mismatch)

        def free(a, b):
            return all(b <= s or a >= e for s, e, *_ in spans)

        for dm in DOCREF.finditer(text):
            d = self.resolve_doc(dm.group(1), dm.group(2))
            if d and d is not doc and free(dm.start(), dm.end()):
                ed = dm.group(3) if (dm.group(3) and d.year and dm.group(3) != d.year) else None
                spans.append((dm.start(), dm.end(), d, "", d.oboz, ed))
            elif d is doc:
                spans.append((dm.start(), dm.end(), None, "", "", None))  # занять место
        for kind, rx in PATTERNS:
            for m in rx.finditer(text):
                if not free(m.start(), m.end()):
                    continue
                kw = (m.groupdict().get("kw") or "").lower()
                if kind == "p" and UNITS_AFTER.match(text[m.end():]):
                    continue
                d, year = self.target_doc(doc, text, m.start(), m.end())
                if d is None:
                    continue
                lst_start = m.start("list")
                for nm in NUM_IN_LIST.finditer(m.group("list")):
                    num = norm_num(nm.group(1))
                    a, b = lst_start + nm.start(), lst_start + nm.end()
                    if kind in ("p", "p3"):
                        if kind == "p" and "." not in num and not kw.startswith(("раздел", "подраздел")):
                            continue
                        cands = [f"p-{num}", f"s-{num}"]
                        label = f"п. {num}"
                    elif kind == "t":
                        cands, label = [f"t-{num}"], f"таблица {num}"
                    elif kind == "r":
                        cands, label = [f"r-{num}"], f"рисунок {num}"
                    elif kind in ("f", "f2"):
                        cands, label = [f"f-{num}"], f"формула ({num})"
                    else:
                        cands, label = [f"app-{num}"], f"приложение {num}"
                    tid = next((c for c in cands if c in d.anchors), None)
                    if not tid or (d is doc and tid in ctx["own"]) or not free(a, b):
                        continue
                    ed = year if (year and d.year and year != d.year) else None
                    title = (label if d is doc else f"{d.short}, {label}")
                    spans.append((a, b, d, tid, title, ed))
        if not spans:
            return text
        spans.sort(key=lambda s: s[0])
        out, pos = [], 0
        for a, b, d, tid, title, ed in spans:
            if d is None:
                continue
            out.append(text[pos:a])
            href = (f"#{tid}" if d is doc else f"{d.page}#{tid}") if tid else d.page
            cls = "xref" + (" xed" if ed else "") + ("" if d is doc else " xdoc")
            if ed:
                title += f" — в тексте ссылка на ред. {ed} г., в базе {d.oboz}: номер может не совпадать"
            out.append(f'<a class="{cls}" href="{href}" data-x="{d.slug}#{tid}" title="{html.escape(title)}">{text[a:b]}</a>')
            pos = b
            if tid:
                self.backrefs.setdefault((d.slug, tid), []).append((doc.slug, ctx["anchor"], ctx["label"]))
                if d is not doc:
                    self.xprev.setdefault(doc.slug, set()).add((d.slug, tid))
                self.stats[doc.slug] = self.stats.get(doc.slug, 0) + 1
        out.append(text[pos:])
        return "".join(out)

    def link_block(self, doc, block, ctx):
        out, pos, skip = [], 0, 0
        stack = []
        for m in TAG.finditer(block):
            seg = block[pos:m.start()]
            out.append(self.link_text(doc, seg, ctx) if (seg.strip() and not skip) else seg)
            out.append(m.group(0))
            pos = m.end()
            close, name, selfc = m.group(1) == "/", m.group(2).lower(), m.group(3) == "/"
            if name in VOID or selfc:
                continue
            if name in ("a", "math", "code", "h1", "h2", "h3", "h4", "h5", "h6"):
                skip += -1 if close else 1
        seg = block[pos:]
        out.append(self.link_text(doc, seg, ctx) if (seg.strip() and not skip) else seg)
        return "".join(out)

    def run(self, doc):
        ctx = {"anchor": "", "label": doc.short, "own": set()}
        idmap = {}
        for aid, (bi, lab) in doc.anchors.items():
            idmap.setdefault(bi, []).append((aid, lab))
        new = []
        for bi, b in enumerate(doc.blocks):
            m = re.match(r'<div class="pg" id="pg-(\d+)"', b)
            if m:
                new.append(b)
                if not ctx["anchor"]:
                    ctx["anchor"], ctx["label"] = f"pg-{m.group(1)}", f"стр. {m.group(1)}"
                continue
            here = idmap.get(bi, [])
            for aid, lab in here:
                if not aid.startswith("f-"):
                    ctx["anchor"], ctx["label"] = aid, lab
                    break
            ctx["own"] = {aid for aid, _ in here}
            new.append(self.link_block(doc, b, ctx))
        doc.blocks = new


# ---------------------------------------------------------------- фрагменты для предпросмотра

def snippet(doc, aid):
    if aid not in doc.anchors:
        return None
    bi = doc.anchors[aid][0]
    B = doc.blocks
    isstop = lambda b: b.startswith(('<p class="pt"', "<h2", "<h3", "<h4", '<p class="cap'))
    take = []
    if aid.startswith("f-"):
        take = [bi]
    elif aid.startswith("t-"):
        take = [bi]
        j = bi + 1
        while j < len(B) and len(take) < 4:
            take.append(j)
            if B[j].startswith('<div class="tw"'):
                break
            j += 1
    elif aid.startswith("r-"):
        j = bi - 1
        back = []
        while j >= 0 and len(back) < 8 and not isstop(B[j]) and not B[j].startswith('<div class="tw"'):
            back.append(j)
            if "<img" in B[j] and not (j - 1 >= 0 and "<img" in B[j - 1]) and not B[j - 1].startswith(("<p><em>", '<div class="pg"')):
                break
            j -= 1
        take = sorted(back) + [bi]
    else:
        take = [bi]
        j = bi + 1
        while j < len(B) and len(take) < 6 and not isstop(B[j]):
            take.append(j)
            j += 1
    parts = [B[i] for i in take if not B[i].startswith('<div class="pg"')]
    s = "\n".join(parts)
    s = re.sub(r'\sid="[^"]*"', "", s)
    return s[:12000]


# ---------------------------------------------------------------- страница документа

def toc_html(doc):
    out, stack = [], [1]
    out.append('<ul class="toc">')
    for lvl, hid, text in doc.toc:
        lvl = max(2, min(lvl, 4))
        out.append(f'<li class="l{lvl}"><a href="#{hid}">{html.escape(text)}</a></li>')
    out.append("</ul>")
    return "\n".join(out)


def list_html(items):
    return '<ul class="toc">' + "".join(
        f'<li class="l3"><a href="#{i}">{html.escape(t[:160])}</a></li>' for i, t in items) + "</ul>"


def checks_html(doc):
    if doc.mode == "sections" and not any(m.get("сверка") or m.get("первая_страница_pdf") for _, m in doc.meta_files):
        return ""
    rows = []
    for name, meta in doc.meta_files:
        rng = f"{meta.get('первая_страница_pdf', '')}–{meta.get('последняя_страница_pdf', '')}"
        rows.append(f"<tr><td>{rng}</td><td>{html.escape(meta.get('сверка', '— черновик —'))}</td>"
                    f"<td>{html.escape(meta.get('аудит', 'не выполнен'))}</td></tr>")
    return ('<details class="checks"><summary>Сведения о сверке</summary><table><thead><tr><th>Стр. PDF</th>'
            '<th>Сверка</th><th>Аудит</th></tr></thead><tbody>' + "".join(rows) + "</tbody></table></details>")


HEADER = """<header class="top">
  <a class="home" href="index.html" title="Все документы">☰ Нормативы</a>
  <span class="dtitle">{dtitle}</span>
  <div class="sbox"><input id="q" type="search" placeholder="Поиск по тексту или переход: «8.1.4», «63 т 6.8», «ф 8.25»  ( / )" autocomplete="off">
  <label class="only" title="Искать только в этом документе"{onlyhide}><input type="checkbox" id="onlydoc"> только этот</label>
  <div id="results" hidden></div></div>
  <button class="theme" id="theme" title="Светлая / тёмная тема">☾</button>
</header>"""


def page_html(doc, xprev, back):
    body = "\n".join(doc.blocks)
    ed_parts = []
    if doc.edition:
        ed_parts.append(f"Редакция: {html.escape(doc.edition)}")
    if doc.pdf_base:
        ed_parts.append(f'<a href="{doc.pdf_base}" target="_blank">исходный PDF</a>')
    ed_html = f'<p class="ed">{" · ".join(ed_parts)}</p>' if ed_parts else ""
    head = f"<h1>{html.escape(doc.title or doc.oboz)}</h1>{ed_html}" + checks_html(doc)
    side = (f'<nav class="side"><div class="tabs"><button data-t="toc" class="on">Разделы</button>'
            f'<button data-t="tabs">Таблицы ({len(doc.tables)})</button>'
            f'<button data-t="figs">Рисунки ({len(doc.figures)})</button></div>'
            f'<div class="pane" data-p="toc">{toc_html(doc)}</div>'
            f'<div class="pane" data-p="tabs" hidden>{list_html(doc.tables)}</div>'
            f'<div class="pane" data-p="figs" hidden>{list_html(doc.figures)}</div></nav>')
    js = lambda o: json.dumps(o, ensure_ascii=False).replace("</", "<\\/")
    data = "<script>window.NR_XPREV=" + js(xprev) + ";window.NR_BACK=" + js(back) + ";</script>"
    return f"""<!DOCTYPE html>
<html lang="ru"><head><meta charset="utf-8">
<script>try{{if(localStorage.getItem("nrTheme")==="dark")document.documentElement.dataset.theme="dark"}}catch(e){{}}</script>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(doc.short)} — {html.escape(doc.title.split('—')[-1].strip() if doc.title else '')}</title>
<link rel="stylesheet" href="assets/reader.css?v={VER}">
</head><body data-slug="{doc.slug}">
{HEADER.format(dtitle=html.escape(doc.oboz or doc.short), onlyhide='')}
<div class="wrap">{side}<main id="doc">{head}
{body}
</main></div>
{data}
<script src="assets/reader.js?v={VER}"></script>
</body></html>"""


def index_html(docs, srt=None):
    cards = []
    if srt:
        g = " · ".join(f"{o} ({n})" for o, _, n in srt["gosts"])
        cards.append(f'<a class="card" href="{sortament.SLUG}.html"><b>Сортамент</b><span class="nm">Стальные профили: '
                     f'размеры и характеристики сечений</span><span class="meta">{html.escape(g)}</span></a>')
    for d in docs:
        n_files = len(d.meta_files)
        n_sv = sum(1 for _, m in d.meta_files if m.get("сверка"))
        n_au = sum(1 for _, m in d.meta_files if m.get("аудит") and not m.get("аудит", "").startswith("не выполнен"))
        last = max((int(m.get("последняя_страница_pdf", 0) or 0) for _, m in d.meta_files), default=0)
        name = d.title.split("—", 1)[-1].strip() if "—" in d.title else d.title
        if d.oboz and name.startswith(d.oboz):
            name = name[len(d.oboz):].lstrip(" —–-.")
        ed_part = f"{html.escape(d.edition)} · " if d.edition else ""
        if d.mode == "pages" or last:
            size_part = f"стр. PDF 1–{last}"
            status = "сверено" if n_sv == n_files else f"сверено {n_sv} из {n_files} частей"
            audit = "аудит пройден" if n_au == n_files else f"аудит: {n_au} из {n_files} частей"
            line2 = f"{status} · {audit}"
        else:
            size_part = f"разделов {len(d.files)}"
            line2 = "формат: по разделам"
        cards.append(f'<a class="card" href="{d.page}"><b>{html.escape(d.oboz if d.spkey else d.short)}</b>'
                     f'<span class="nm">{html.escape(name)}</span>'
                     f'<span class="meta">{ed_part}{size_part} · пунктов {len(d.points)} · '
                     f'таблиц {len(d.tables)} · рисунков {len(d.figures)}</span>'
                     f'<span class="meta">{line2}</span></a>')
    return f"""<!DOCTYPE html>
<html lang="ru"><head><meta charset="utf-8">
<script>try{{if(localStorage.getItem("nrTheme")==="dark")document.documentElement.dataset.theme="dark"}}catch(e){{}}</script>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Нормативы — читалка</title>
<link rel="stylesheet" href="assets/reader.css?v={VER}">
</head><body data-slug="" class="index">
{HEADER.format(dtitle="Библиотека нормативов", onlyhide=' hidden')}
<main class="lib"><h1>Нормативы</h1>
<p class="hint">Поиск — строка вверху (клавиша <kbd>/</kbd>): слова в любой форме, «фраза в кавычках»;
переход к пункту — номером: <code>8.1.4</code>, <code>63 8.1.4</code>, <code>20 т 10.2</code>, <code>ф 8.25</code>, <code>16 р 5</code>.</p>
<div class="cards">{''.join(cards)}</div>
<p class="built">Собрано {time.strftime('%d.%m.%Y %H:%M')} из базы norms; сортамент и недостающие документы — из Obsidian.</p>
</main>
<script src="assets/reader.js?v={VER}"></script>
</body></html>"""


# ---------------------------------------------------------------- поисковый индекс

def search_items(doc, di):
    items = []
    lab_by_block = {}
    for aid, (bi, lab) in doc.anchors.items():
        if not aid.startswith("f-"):
            lab_by_block.setdefault(bi, (aid, lab))
    cur = ("", doc.short)
    page = 0
    for bi, b in enumerate(doc.blocks):
        m = re.match(r'<div class="pg" id="pg-(\d+)"', b)
        if m:
            page = int(m.group(1))
            if not cur[0]:
                cur = (f"pg-{page}", f"стр. {page}")
            continue
        if bi in lab_by_block:
            cur = lab_by_block[bi]
        text = strip_tags(b)
        if not text:
            continue
        items.append([di, cur[0], cur[1], page, text])
    return items


# ---------------------------------------------------------------- сборка

def copy_images(doc, out):
    n = 0
    for rel in set(doc.media_map.values()):
        src = doc.folder / rel
        if not src.is_file():
            continue
        t = out / doc.slug / rel
        t.parent.mkdir(parents=True, exist_ok=True)
        st = src.stat()
        if not t.exists() or t.stat().st_size != st.st_size or t.stat().st_mtime < st.st_mtime:
            shutil.copy2(src, t)
            n += 1
    return n


def discover_docs(roots, norms=None, vault=None):
    in_vault = {m.group(1) for p in (vault.iterdir() if vault and vault.is_dir() else ())
                if (m := re.match(r"СП\s*(\d+\.\d+)", p.name))}
    docs = []
    seen_slugs = set()
    seen_spkeys = set()
    seen_folders = set()
    seen_roots = set()
    for root in roots:
        if not root or not root.is_dir():
            print(f"предупреждение: каталог не найден: {root}")
            continue
        if root.resolve() in seen_roots:
            continue
        seen_roots.add(root.resolve())
        for p in sorted(root.iterdir()):
            if not p.is_dir() or p.name.startswith((".", "_")):
                continue
            if (p / "Сортамент — указатель.md").is_file() or p.name.lower() == "сортамент":
                continue
            mds = list(p.glob("*.md"))
            if not mds:
                continue
            mode = "pages" if any(" стр. " in f.name for f in mds) else "sections"
            d = Doc(p, mode=mode)
            if not d.files:
                continue
            if root == norms and d.spkey in VAULT_FIRST and d.spkey in in_vault:
                print(f"{d.short}: взят из Obsidian — {VAULT_FIRST[d.spkey]}")
                continue
            # имя папки — для пособий: у них нет spkey, а slug в двух форматах разный
            fkey = p.name.lower()
            if d.slug in seen_slugs or fkey in seen_folders or (d.spkey and d.spkey in seen_spkeys):
                print(f"пропущен дубль из {root.name}: {p.name} ({d.short})")
                continue
            seen_slugs.add(d.slug)
            seen_folders.add(fkey)
            if d.spkey:
                seen_spkeys.add(d.spkey)
            docs.append(d)
    docs.sort(key=lambda d: (0 if d.spkey else 1, int(d.spkey.split(".")[0]) if d.spkey else 0, d.short))
    return docs


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--norms", type=Path, default=DEF_NORMS, help="база norms — основной источник документов")
    ap.add_argument("--vault", type=Path, default=DEF_VAULT,
                    help="хранилище Obsidian: сортамент и документы, которых нет в norms")
    ap.add_argument("--extra", type=Path, action="append", default=[],
                    help="дополнительный каталог с документами; можно указывать несколько раз")
    ap.add_argument("--out", type=Path, default=DEF_OUT)
    ap.add_argument("--sources", type=Path, default=DEF_SOURCES)
    ap.add_argument("--only", help="собрать только документы, чьё обозначение или имя папки содержит строку")
    a = ap.parse_args()

    if not a.norms.is_dir():
        sys.exit(f"база norms не найдена: {a.norms} (без неё в читалку попали бы старые редакции из Obsidian)")
    docs = discover_docs([a.norms, a.vault] + a.extra, a.norms, a.vault)
    if a.only:
        q = a.only.lower()
        docs = [d for d in docs if q in d.short.lower() or q in d.oboz.lower() or q in d.folder.name.lower()]
    out = a.out
    (out / "assets").mkdir(parents=True, exist_ok=True)
    manifest = load_sources_manifest(a.sources)

    t0 = time.time()
    mds = [prepare_markdown(d, out, a.sources, manifest) for d in docs]
    with ThreadPoolExecutor(max_workers=4) as pool:
        bodies = list(pool.map(run_pandoc, mds))
    for d, (body, warn) in zip(docs, bodies):
        structure(d, body)
        print(f"{d.short:20} блоков {len(d.blocks):5}  пунктов {len(d.points):4}  таблиц {len(d.tables):3}  "
              f"рисунков {len(d.figures):3}  формул {sum(1 for k in d.anchors if k.startswith('f-')):4}  "
              f"не отрисовано формул {len(d.math_fail)}")
    linker = Linker(docs)
    for d in docs:
        linker.run(d)

    items = []
    for di, d in enumerate(docs):
        xprev = {}
        for slug, tid in sorted(linker.xprev.get(d.slug, ())):
            td = next(x for x in docs if x.slug == slug)
            s = snippet(td, tid)
            if s:
                xprev[f"{slug}#{tid}"] = s
        back = {}
        for (slug, tid), refs in linker.backrefs.items():
            if slug == d.slug:
                seen, lst = set(), []
                for r in refs:
                    if r[:2] not in seen:
                        seen.add(r[:2])
                        lst.append(list(r))
                back[tid] = lst
        (out / d.page).write_text(page_html(d, xprev, back), encoding="utf-8")
        n = copy_images(d, out)
        items += search_items(d, di)
        print(f"{d.short:20} ссылок {linker.stats.get(d.slug, 0):5}  внешних фрагментов {len(xprev):4}  "
              f"обратных {len(back):4}  скопировано рисунков {n}")
        for f in d.math_fail[:5]:
            print("    формула не отрисована:", f.replace("\n", " "))

    sdata = {
        "docs": [{"slug": d.slug, "short": d.short, "oboz": d.oboz, "sp": d.spkey.split(".")[0] if d.spkey else "",
                  "anchors": [k for k in d.anchors]} for d in docs],
        "items": items,
    }
    srt = None if a.only else sortament.build(a.vault, out, slugify, parse_front, run_pandoc, HEADER, VER)
    if srt:
        di = len(sdata["docs"])
        sdata["docs"].append({"slug": sortament.SLUG, "short": "Сортамент", "oboz": "", "sp": "", "anchors": []})
        sdata["items"] += [[di, rid, lab, 0, text] for rid, lab, text in srt["items"]]
        print(f"Сортамент: {', '.join(o for o, _, _ in srt['gosts'])}, профилей {len(srt['items'])}")
    (out / "assets" / "search-index.js").write_text(
        "window.NR_SEARCH=" + json.dumps(sdata, ensure_ascii=False, separators=(",", ":")) + ";", encoding="utf-8")
    for f in ("reader.css", "reader.js", "sortament.js"):
        shutil.copy2(HERE / "assets" / f, out / "assets" / f)
    (out / "index.html").write_text(index_html(docs, srt), encoding="utf-8")
    print(f"Готово за {time.time() - t0:.1f} с: {out / 'index.html'}")


if __name__ == "__main__":
    main()
