#!/usr/bin/env python3
"""СП 29.13330.2011 «Полы» (изм. 1–4): .docx КонсультантПлюс -> norms/SP29.13330 (файл на раздел).

Только стандартная библиотека. Формулы и обозначения в docx вставлены картинками WMF без
исходника, их LaTeX набран вручную по отрисованным картинкам (словарь F, ключ — номер imageN).
Запуск: python -X utf8 tools/export_norms/export_sp29.py
"""
from __future__ import annotations

import argparse
import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
DEFAULT_SRC = Path(r"\\FREENAS\work\Орлянский\10. Сокур\norms\СП29")
DEFAULT_OUT = Path(r"D:\C_All\norms\SP29.13330")

# ---------------------------------------------------------------- формулы (imageN.wmf)
F = {
    3: r"\alpha", 4: r"K_{\text{доп}\alpha}",
    5: r"K_{\text{доп}\alpha} = K_{\text{доп}} + \operatorname{tg}\alpha",
    6: r"K_{\text{доп}G}",
    7: r"K_{\text{доп}G} = K_{\text{доп}} + F_{\text{п}} / (G \cos\alpha\, 9{,}81)",
    8: r"F_{\text{п}}", 9: r"K_{\text{доп }\alpha+G}",
    10: r"K_{\text{доп }\alpha+G} = K_{\text{доп}} + \operatorname{tg}\alpha + F_{\text{п}} / (G \cos\alpha\, 9{,}81)",
    11: r"C = \frac{P}{b\sqrt{D}},", 12: r"\frac{5}{20}\%", 13: r"\mu_{fv}", 14: r"\mu_{fv} = 0{,}003184",
    15: r"r_p \le 6l", 16: r"a_p", 17: r"b_p", 18: r"a_p \ge b_p", 19: r"a_p / b_p \le 2",
    20: r"a_p = 12{,}2l", 21: r"b_p < 12{,}2l", 22: r"a_p / b_p", 23: r"r_p \le 2l",
    24: r"a_p \le 0{,}6l", 25: r"b_p < a_p", 26: r"r_p < 2l",
    36: r"r_p", 37: r"a_p = a + 2h_1", 38: r"b_p = b + 2h_1", 39: r"r_p = r + 2h_1", 40: r"h_1",
    41: r"r = \sqrt{\frac{ab}{\pi}} = 0{,}564\sqrt{ab}", 42: r"r = \sqrt{\frac{P_p}{\pi p_a}}",
    43: r"P_p", 44: r"p_a", 45: r"p_a", 46: r"a_p = a", 47: r"b_p = b", 48: r"r_p = r",
    49: r"2(h + h_1)", 50: r"P_p = P_{\text{н}} K K_d \gamma_f", 51: r"P_{\text{н}}", 52: r"K_d",
    53: r"\gamma_f", 54: r"M < M_{ult}", 55: r"M_{ult}", 56: r"M_{c,\max}",
    57: r"M_{c,\max} = M_0 + \sum_{i=1}^{n_i} M_i", 58: r"M_i", 59: r"P_i", 60: r"K_4",
    61: r"x_i / l", 62: r"y_i / l", 63: r"x_i", 64: r"y_i", 65: r"P_0", 66: r"P_p", 67: r"P_p",
    68: r"\gamma_f", 69: r"K_1", 70: r"a_p / l = \alpha", 71: r"b_p / l = \beta", 72: r"a_p",
    73: r"b_p", 74: r"(a_p \ge b_p)", 75: r"K_3", 76: r"r_p / l = \rho", 77: r"K_2", 78: r"x_i",
    79: r"y_i", 80: r"P_i", 81: r"x_i / l", 82: r"y_i / l", 83: r"y_i / l > 6", 84: r"r_p",
    85: r"P_0", 86: r"P_i = \frac{f_i}{F} P_p", 87: r"f_i", 88: r"P_p",
    89: r"l = \sqrt[4]{\frac{D}{K_s}}", 90: r"K_s",
    91: r"D = \frac{E_{b1} h^3}{12(1 - \nu_{b,P}{}^2)},", 92: r"\nu_{b,P}", 93: r"M_{ult}",
    94: r"M_{ult} = R_{bt}\frac{bh^2}{3{,}5};", 95: r"M_{ult} = R_{fbt}\frac{bh^2}{3{,}5};",
    96: r"M_{ult} = b A_s R_s \left(h_0 - \frac{x}{2}\right),", 97: r"R_{bt}", 98: r"R_{fbt}",
    99: r"A_s", 100: r"R_s", 101: r"h_0", 102: r"x = \frac{R_s A_s}{R_b b},",
    103: r"a_{crc} \le a_{crc,ult}", 104: r"a_{crc}", 105: r"K_{se}",
    106: r"K_{se} = \frac{K_{s1} + K_{s2}\alpha_2 + K_{s3}\alpha_3}{1 + \alpha_2 + \alpha_3}",
    107: r"\alpha_2 = \frac{t_2 [1{,}6D_r - (t_1 + 0{,}5t_2)]}{t_1 (1{,}6D_r - 0{,}5t_1)}",
    108: r"\alpha_3 = \frac{0{,}5[1{,}6D_r - (t_1 + t_2)]^2}{t_1 (1{,}6D_r - 0{,}5t_1)}",
    109: r"K_{s1}", 110: r"K_{s2}", 111: r"K_{s3}", 112: r"t_1", 113: r"t_2", 114: r"D_r",
    115: r"D_r = 1{,}13\sqrt{\frac{P_p}{p_k}}", 116: r"P_p", 117: r"p_k",
    118: r"p_k = 0{,}6\frac{P_p}{l^2}", 119: r"\alpha_2", 120: r"t_{red}", 121: r"K_{sr}",
    122: r"t_{red} = \sum_{i=1}^{n} t_i",
    123: r"K_{sr} = \frac{\sum_{i=1}^{n} K_{si} t_i}{\sum_{i=1}^{n} t_i}", 124: r"t_i",
    125: r"K_{si}", 126: r"K_s = \frac{E_0}{t_0 (1 - \nu_0^2)}", 127: r"t_0", 128: r"\nu_0",
    129: r"E_0", 130: r"E_0 = 0{,}1\rho", 131: r"E_0 = 0{,}003\rho", 132: r"\rho", 133: r"K_4",
    134: r"\frac{Y_i}{l}", 135: r"\alpha", 136: r"\beta", 137: r"\rho",
}

# растровые картинки (не формулы): номер -> имя файла
PNG = {2: "Уклоны к п. 4.14.png",
       27: "Рисунок Ж.1 а.png", 28: "Рисунок Ж.1 б.png", 29: "Рисунок Ж.1 в1.png",
       30: "Рисунок Ж.1 в2.png", 31: "Рисунок Ж.1 в3.png", 32: "Рисунок Ж.2 а, б.png",
       33: "Рисунок Ж.2 б1.png", 34: "Рисунок Ж.2 в.png", 35: "Рисунок Ж.2 г.png"}

UNIT_SUP = {"2": "²", "3": "³"}


# ---------------------------------------------------------------- чтение docx
class Docx:
    def __init__(self, path: Path):
        self.z = zipfile.ZipFile(path)
        rels = self.z.read("word/_rels/document.xml.rels").decode()
        self.rels = dict(re.findall(r'Id="(rId\d+)"[^>]*?Target="([^"]+)"', rels))
        self.body = ET.fromstring(self.z.read("word/document.xml")).find(W + "body")

    def image_no(self, node) -> int:
        xml = ET.tostring(node).decode()
        rid = re.search(r'(?:embed|id)="(rId\d+)"', xml).group(1)
        return int(re.search(r"image(\d+)\.", self.rels[rid]).group(1))

    def tokens(self, p):
        """[(kind, text)] kind: t | sub | sup | img."""
        out = []
        for r in p.iter(W + "r"):
            va = r.find(f"{W}rPr/{W}vertAlign")
            va = va.get(W + "val") if va is not None else ""
            for x in r:
                if x.tag == W + "t":
                    kind = {"subscript": "sub", "superscript": "sup"}.get(va, "t")
                    if out and out[-1][0] == kind:
                        out[-1] = (kind, out[-1][1] + (x.text or ""))
                    else:
                        out.append((kind, x.text or ""))
                elif x.tag in (W + "drawing", W + "pict", W + "object"):
                    out.append(("img", self.image_no(x)))
                elif x.tag in (W + "tab", W + "br", W + "cr"):
                    out.append(("t", " "))
                elif x.tag == W + "noBreakHyphen":
                    out.append(("t", "-"))
                elif x.tag == W + "sym":
                    raise ValueError("w:sym в документе не обработан")
        return out


def homoglyph(s: str) -> str:
    """Кириллические р, с в индексах расчётных величин = латинские p, c картинок."""
    return {"р": "p", "с": "c"}.get(s, s)


def tex_index(s: str) -> str:
    s = homoglyph(s.strip())
    s = re.sub(r"([А-Яа-яЁё]+)", r"\\text{\1}", s)
    return s.replace(",", "{,}") if re.fullmatch(r"\d+,\d+", s) else s


def inline(tokens, used_png=None) -> str:
    out = ""
    i = 0
    while i < len(tokens):
        kind, val = tokens[i]
        if kind == "t":
            out += val.replace("\xa0", " ").replace("<", "\\<").replace(">", "\\>").replace("*", "\\*")
        elif kind == "img":
            if val in PNG:
                out += f"![{PNG[val][:-4]}](images/{PNG[val].replace(' ', '%20')})"
                if used_png is not None:
                    used_png.add(val)
            else:
                out += f"${F[val].rstrip(',;')}$" + (F[val][-1] if F[val][-1] in ",;" else "")
        else:
            op = "_" if kind == "sub" else "^"
            if not val.strip():
                out += val
            elif kind == "sup" and re.search(r"(?:^|[\s/·(])(?:к?Н·?)?(?:мм|см|м|кг/м)$", out) and val in UNIT_SUP:
                out += UNIT_SUP[val]
            else:
                m = re.search(r"([A-Za-zА-Яа-яЁё]+|(?<![\d,])10)$", out)
                base = m.group(1) if m else ""
                if m:
                    out = out[: m.start()]
                base_tex = re.sub(r"([А-Яа-яЁё]+)", r"\\text{\1}", base)
                expr = f"{base_tex}{op}{{{tex_index(val)}}}"
                # следующие индексы той же величины (M_{c,max}, E_{b1})
                while i + 1 < len(tokens) and tokens[i + 1][0] == kind:
                    i += 1
                    expr = expr[:-1] + tex_index(tokens[i][1]) + "}"
                if out.endswith("$") and not base:      # индекс после формулы
                    out = out[:-1] + expr + "$"
                else:
                    out += f"${expr}$"
        i += 1
    # $B_{tb}$3,6: pandoc не считает «$» перед цифрой концом формулы — число входит в формулу
    out = re.sub(r"(\$B_\{[a-z]+\})\$(\d+),(\d+)", r"\1\2{,}\3$", out)
    return re.sub(r"[ \t]+", " ", out).strip()


def jc(p) -> str:
    n = p.find(f"{W}pPr/{W}jc")
    return n.get(W + "val") if n is not None else ""


def is_bold(p) -> bool:
    runs = [r for r in p.iter(W + "r") if "".join(t.text or "" for t in r.findall(W + "t")).strip()]
    return bool(runs) and all(r.find(f"{W}rPr/{W}b") is not None for r in runs)


# ---------------------------------------------------------------- таблицы
def cell_text(d: Docx, tc) -> str:
    parts = [inline(d.tokens(p)) for p in tc.findall(W + "p")]
    text = "<br>".join(x for x in parts if x).replace("|", "\\|")
    return "То же" if text == '"' else text       # знак повтора раскрывается (AGENTS.md)


def table_grid(d: Docx, tbl):
    """Строки таблицы, объединения раскрыты повтором. -> [(cells, spans)]"""
    rows, prev = [], {}
    for tr in tbl.findall(W + "tr"):
        cells, spans, col = [], [], 0
        gb = tr.find(f"{W}trPr/{W}gridBefore")
        if gb is not None:
            col = int(gb.get(W + "val"))
            cells = [""] * col
        for tc in tr.findall(W + "tc"):
            pr = tc.find(W + "tcPr")
            span, vm = 1, None
            if pr is not None:
                g = pr.find(W + "gridSpan")
                span = int(g.get(W + "val")) if g is not None else 1
                v = pr.find(W + "vMerge")
                if v is not None:
                    vm = v.get(W + "val") or "continue"
            text = cell_text(d, tc)
            if vm == "continue":
                text = prev.get(col, "") if not text else text
            prev[col] = text
            cells += [text] * span
            spans.append(span)
            col += span
        rows.append((cells, spans, tr))
    return rows


def header_rows(rows) -> int:
    """Число строк шапки: по вертикальным объединениям первой ячейки."""
    n = 1
    for i, (_, _, tr) in enumerate(rows[1:], 1):
        v = tr.find(f"{W}tc/{W}tcPr/{W}vMerge")
        if v is not None and (v.get(W + "val") or "continue") == "continue" and i == n:
            n += 1
        else:
            break
    return n


def table_md(d: Docx, tbl) -> str:
    rows = table_grid(d, tbl)
    if not rows:
        return ""
    width = max(len(c) for c, _, _ in rows)
    if width == 1:                                   # рамка с текстом
        return "\n\n".join(c[0].replace("<br>", "\n\n") for c, _, _ in rows if c and c[0])
    # хвост из строк во всю ширину (примечания, сноски) выносится под таблицу
    tail = []
    while len(rows) > 1 and len(rows[-1][1]) == 1:
        tail.insert(0, rows.pop()[0][0])
    nh = header_rows(rows)
    levels = []
    for k in range(width):
        parts = []
        for cells, _, _ in rows[:nh]:
            t = cells[k] if k < len(cells) else ""
            if t and t not in parts:
                parts.append(t)
        levels.append(parts)
    common = []                                      # общий верхний заголовок граф — строкой над таблицей
    while width > 3 and all(len(x) > 1 for x in levels[1:]) and len({x[0] for x in levels[1:]}) == 1:
        common.append(levels[1][0])
        for x in levels[1:]:
            del x[0]
    head = [" — ".join(x) for x in levels]
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * width]
    for cells, spans, _ in rows[nh:]:
        if len(spans) == 1:                          # подзаголовок внутри таблицы
            cells = [f"**{cells[0]}**"] + [""] * (width - 1)
        cells = cells + [""] * (width - len(cells))
        lines.append("| " + " | ".join(cells) + " |")
    out = "\n".join(lines)
    if common:
        out = f"*Графы 2–{width}: {'; '.join(common)}*".replace("<br>", " ") + "\n\n" + out
    if tail:
        out += "\n\n" + "\n\n".join(t.replace("<br>", "\n\n") for t in tail if t)
    return out


# ---------------------------------------------------------------- сборка
CLAUSE = re.compile(r"^((?:\d{1,2}(?:\.\d+)+[а-я]?|[А-Ж](?:\.\d+)+[а-я]?)\.?)\s+(?=\S)")
FORMULA_LINE = re.compile(r"^(?:\$[^$]+\$[,;.]?\s*)+(\([А-Ж]\.\d+\))?$")
SUBHEAD = {"Ж.1": "##", "Ж.2": "##", "Ж.2.1": "###", "Ж.2.2": "###", "Ж.2.3": "###", "Ж.2.9": "###"}
CENTER = "\x01"                       # метка центрированной строки, снимается в join_blocks


def display_formula(text: str) -> str:
    tag = re.search(r"\(([А-Ж]\.\d+)\)\s*$", text)
    if tag:
        text = text[: tag.start()].rstrip()
    parts = [p.rstrip(",;.") for p in re.findall(r"\$([^$]+)\$[,;.]?", text)]
    parts = [p.rstrip(",;") for p in parts]
    body = r"; \quad ".join(parts)
    return f"$$\n{body}" + (rf" \tag{{{tag.group(1)}}}" if tag else "") + "\n$$"


def block_md(d: Docx, node, used_png) -> str:
    if node.tag == W + "tbl":
        note = " ".join(plain_text(d, p) for p in node.iter(W + "p") if plain_text(d, p))
        if note.startswith("КонсультантПлюс: примечание."):
            return "> Примечание КонсультантПлюс: " + note.split("примечание.", 1)[1].strip()
        return table_md(d, node)
    tokens = d.tokens(node)
    text = inline(tokens, used_png)
    if not text:
        return ""
    if FORMULA_LINE.match(text) and (jc(node) == "center" or re.search(r"\(Ж\.\d+\)$", text)):
        return display_formula(text)
    plain = "".join(str(v) for k, v in tokens if k != "img")
    if re.match(r"^\s*[Mh]\w*\s*=.*\(Ж\.\d+\)\s*$", plain) and jc(node) == "center":
        tag = re.search(r"\(([А-Ж]\.\d+)\)\s*$", text)
        body = text[: tag.start()].rstrip().rstrip(",").replace("$", "")
        body = body.replace("кН", r"\text{кН}")
        return f"$$\n{body} \\tag{{{tag.group(1)}}}\n$$"
    if re.fullmatch(r"Таблица (?:[А-Ж]\.)?\d+", text):
        return f"**{text}**"
    m = CLAUSE.match(text)
    if m:
        num = m.group(1)
        rest = text[m.end():]
        if num.rstrip(".") in SUBHEAD:
            return f"{SUBHEAD[num.rstrip('.')]} {text}"
        return f"**{num}** {rest}"
    if re.match(r"^\d+\.?\s", text):
        text = re.sub(r"^(\d+)\.\s", r"\1\\. ", text)
    if jc(node) == "center" or is_bold(node):
        if not text.startswith(("$", "!")):
            return CENTER + text
    return text


def join_blocks(blocks) -> str:
    out: list[str] = []
    for b in blocks:
        if not b:
            continue
        if out:
            prev = out[-1]
            bare, pbare = b.lstrip(CENTER), prev.lstrip(CENTER)
            # пометка редакции, разорванная на два абзаца
            open_note = pbare.startswith("(") and pbare.count("(") > pbare.count(")")
            # строки одной подписи / заголовка; абзац, разорванный посреди фразы
            caption = (b.startswith(CENTER) and prev.startswith(CENTER)
                       and (bare[:1].islower() or pbare.endswith((",", "-")) or (bare.isupper() and pbare.isupper())))
            broken = (not prev.startswith(("|", "#", "!", "$", CENTER)) and pbare.endswith("характеристик")
                      and bare[:1].islower())
            if open_note or caption or broken:
                out[-1] = prev + " " + bare
                continue
        out.append(b)
    res = []
    for b in out:
        if b.startswith(CENTER):
            b = b[1:]
            if b[:1].isupper() and not b.startswith("Примечани"):
                b = f"**{b}**"
        res.append(b)
    return "\n\n".join(res) + "\n"


def plain_text(d: Docx, node) -> str:
    return "".join(t.text or "" for t in node.iter(W + "t")).strip()


def safe_name(s: str) -> str:
    return re.sub(r'[<>:"/\\|?*]', "", s).strip()


SECTIONS = [  # (заголовок абзаца в docx, имя файла, заголовок файла)
    ("Предисловие", None, None), ("Введение", None, None),
    ("1 Область применения", None, None), ("2 Нормативные ссылки", None, None),
    ("3 Термины и определения", None, None), ("4 Общие требования", None, None),
    ("5 Покрытия полов", None, None), ("6 Прослойка", None, None),
    ("7 Гидроизоляция и пароизоляция", None, None),
    ("8 Стяжка (основание под покрытие пола)", None, None), ("9 Подстилающий слой", None, None),
    ("10 Грунт основания под полы", None, None),
    ("Приложение А", "Приложение А Нормативные ссылки", "Приложение А. Нормативные ссылки"),
    ("Приложение Б", "Приложение Б Основные термины и определения", "Приложение Б. Основные термины и определения"),
    ("Приложение В", "Приложение В Выбор типа покрытия пола производственных помещений",
     "Приложение В. Выбор типа покрытия пола производственных помещений"),
    ("Приложение Г", "Приложение Г Тип прослойки в полах", "Приложение Г. Тип прослойки в полах"),
    ("Приложение Д", "Приложение Д Назначение типов покрытий полов жилых и общественных зданий",
     "Приложение Д. Назначение типов покрытий полов жилых, общественных, административных и бытовых зданий"),
    ("Приложение Е", "Приложение Е Отделка поверхностей покрытий полов", "Приложение Е. Отделка поверхностей покрытий полов"),
    ("Приложение Ж", "Приложение Ж Расчет полов с жестким подстилающим слоем",
     "Приложение Ж. Расчет полов с жестким подстилающим слоем"),
    ("БИБЛИОГРАФИЯ", "Библиография", "Библиография"),
]


# примечания к сверке: выбросы оригинала (значения те же и в издании 2011 г.), не исправлялись
NOTES = {
    "Значения коэффициента $K_4$": (
        "> Примечание к сверке: в таблице Ж.1 ход значений местами нарушен (напечатано так же в издании 2011 г.), "
        "перед применением проверить по соседним значениям (графа — $x_i/l$, строка — $y_i/l$): "
        "0 и 2,6 — 6,07; 1,0 и 0,1 — −10,83; 1,15 и 0,1 — −17,97; 1,3 и 0,5 — −0,51; 1,3 и 1,1 — −8,1; "
        "1,6 и 2,0 — −8,9; 1,7 и 1,4 — −8,35 (соседние −0,2 и −7,57); 2,2 и 1,8 — −0,85; 2,4 и 3,2 — −12,46."),
    "Значения коэффициента $K_{1}$": (
        "> Примечание к сверке: в таблице Ж.2 при $\\alpha = 4{,}0$, $\\beta = 3{,}0$ напечатано 29,6 "
        "(соседние по графе 21,9 и 19,4); так же в издании 2011 г."),
}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", type=Path, default=DEFAULT_SRC, help="папка с .docx или сам .docx")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = ap.parse_args()
    src = args.src
    if src.is_dir():
        src = next(p for p in src.glob("*.docx") if not p.name.startswith(("Изменение", "~")))
    d = Docx(src)
    blocks = list(d.body)

    starts, k = [], 0
    for i, node in enumerate(blocks):
        if k < len(SECTIONS) and node.tag == W + "p" and plain_text(d, node) == SECTIONS[k][0]:
            starts.append(i)
            k += 1
    if k != len(SECTIONS):
        raise SystemExit(f"Не найден раздел: {SECTIONS[k][0]}")
    end = len(blocks) - (1 if blocks[-1].tag == W + "sectPr" else 0)

    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "images").mkdir(exist_ok=True)
    used_png: set[int] = set()
    names = []
    for n, (start, (key, fname, title)) in enumerate(zip(starts, SECTIONS)):
        stop = starts[n + 1] if n + 1 < len(starts) else end
        title = title or key
        fname = safe_name(fname or key)
        body = blocks[start + 1:stop]
        if key.startswith("Приложение"):
            # после «Приложение X»: пометка редакции, «(обязательное)», название прописными
            upper = [i for i, x in enumerate(body[:14]) if x.tag == W + "p"
                     and plain_text(d, x) and plain_text(d, x).isupper()]
            drop = set(upper)
            body = [x for i, x in enumerate(body) if i not in drop]
        md = [f"# {title}"] + [block_md(d, x, used_png) for x in body]
        md = [y for x in md for y in ((x, NOTES[x.lstrip(CENTER)]) if x.lstrip(CENTER) in NOTES
                                      else (x,))]
        md = [f"**{x[1:]}**" if x.startswith(CENTER + "**Значения") else x for x in md]
        (args.out / f"{fname}.md").write_text(join_blocks(md), encoding="utf-8", newline="\n")
        names.append(fname)

    media = {int(re.search(r"image(\d+)", x).group(1)): x for x in d.z.namelist() if re.match(r"word/media/image\d", x)}
    for no in used_png:
        (args.out / "images" / PNG[no]).write_bytes(d.z.read(media[no]))

    toc = ["# СП 29.13330.2011 Полы", "",
           "**Актуализированная редакция СНиП 2.03.13-88**", "",
           "Утвержден приказом Минрегиона России от 27 декабря 2010 г. N 785. Дата введения — 20 мая 2011 года.", "",
           "Редакция с Изменениями N 1 (приказ Минстроя России от 15.11.2017 N 1549/пр), N 2 (от 22.12.2021 N 982/пр), "
           "N 3 (от 14.12.2022 N 1061/пр), N 4 (от 28.11.2025 N 757/пр).", "",
           "> Состояние оцифровки и сверки: [[_Состояние сверки СП 29.13330.2011]].", "", "## Содержание", ""]
    toc += [f"- [[{x}]]" for x in names]
    (args.out / "Содержание.md").write_text("\n".join(toc) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(names)} разделов, {len(used_png)} рисунков -> {args.out}")


if __name__ == "__main__":
    main()
