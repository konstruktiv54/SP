"""Export СП 131.13330.2025 «Строительная климатология» from ConsultantPlus .docx to norms format.

Reads D:\\C_All\\SP\\sources\\СП131\\СП 131.13330.2025. Свод правил. Строительная климатология. С.docx
Writes D:\\C_All\\norms\\SP131.13330\\ (one .md per section/appendix, images/, Содержание.md, _Состояние сверки...).
"""
import io
import os
import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from PIL import Image

DOCX = Path(r"D:\C_All\SP\sources\СП131\СП 131.13330.2025. Свод правил. Строительная климатология. С.docx")
OUT_DIR = Path(r"D:\C_All\norms\SP131.13330")
IMG_DIR = OUT_DIR / "images"

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"

WMF_TEX: dict[str, str] = {
    "image12.wmf": r"$P = \frac{m_i}{n + 1} \cdot 100\%$",
    "image13.wmf": r"$d_{0{,}98} = \frac{(h_{0{,}98} - T_{0{,}98} \cdot 1{,}006) \cdot 1000}{(2301 + 1{,}806 \cdot T_{0{,}98})}$",
}

SKIP_IMAGES = {"image1.png"}

# Map image name -> output filename in images/ (all 10 schematic maps of Приложение А)
MAP_NAMES: dict[str, str] = {
    "image2.png": "Рисунок А.1.png",
    "image3.jpeg": "Рисунок А.2.jpg",
    "image4.jpeg": "Рисунок А.3.jpg",
    "image5.jpeg": "Рисунок А.4.jpg",
    "image6.jpeg": "Рисунок А.5.jpg",
    "image7.jpeg": "Рисунок А.6.jpg",
    "image8.png": "Рисунок А.7.png",   # quantized below to keep repo lean
    "image9.png": "Рисунок А.8.png",   # quantized below to keep repo lean
    "image10.jpeg": "Рисунок А.9.jpg",
    "image11.jpeg": "Рисунок А.10.jpg",
}

SECTION_EXACT: dict[str, str] = {
    "Предисловие": "Предисловие.md",
    "Введение": "Введение.md",
    "1 Область применения": "1 Область применения.md",
    "2 Нормативные ссылки": "2 Нормативные ссылки.md",
    "3 Термины и определения": "3 Термины и определения.md",
    "4 Основные положения": "4 Основные положения.md",
    "5 Климатические параметры холодного периода года": "5 Климатические параметры холодного периода года.md",
    "6 Климатические параметры теплого периода года": "6 Климатические параметры теплого периода года.md",
    "7 Средняя месячная и годовая температура воздуха": "7 Средняя месячная и годовая температура воздуха.md",
    "8 Максимальная суточная амплитуда температуры воздуха в июле": "8 Максимальная суточная амплитуда температуры воздуха в июле.md",
    "9 Средняя и максимальная суточная амплитуда температуры наружного воздуха": "9 Средняя и максимальная суточная амплитуда температуры наружного воздуха.md",
    "10 Средняя месячная и годовая сумма осадков": "10 Средняя месячная и годовая сумма осадков.md",
    "11 Среднее месячное и годовое парциальное давление водяного пара": "11 Среднее месячное и годовое парциальное давление водяного пара.md",
    "12 Средняя месячная и годовая скорость ветра": "12 Средняя месячная и годовая скорость ветра.md",
    "13 Суммарная солнечная радиация (прямая и рассеянная)": "13 Суммарная солнечная радиация (прямая и рассеянная).md",
    "14 Суточный ход рассеянной (числитель) и суммарной (знаменатель) освещенности горизонтальной поверхности": "14 Суточный ход рассеянной и суммарной освещенности горизонтальной поверхности.md",
    "15 Высота солнца над горизонтом": "15 Высота солнца над горизонтом.md",
    "16 Климатические параметры для проектирования отопления, вентиляции, кондиционирования и холодоснабжения": "16 Климатические параметры для проектирования отопления, вентиляции, кондиционирования и холодоснабжения.md",
    "Приложение А": "Приложение А Климатические критерии районов для строительства.md",
    "Приложение Б": "Приложение Б Методы расчета климатических параметров.md",
}

def url_encode_space(name: str) -> str:
    return name.replace(" ", "%20")

def extract_run_text(elem, rid_map: dict[str, str], stats: dict) -> str:
    parts = []
    vert = None
    if elem.tag == W + "r":
        rpr = elem.find(W + "rPr")
        if rpr is not None:
            va = rpr.find(W + "vertAlign")
            if va is not None:
                vert = va.attrib.get(W + "val")
        for ch in elem:
            t = ch.tag
            if t == W + "t" and ch.text:
                parts.append(ch.text)
            elif t in (W + "tab", W + "br"):
                parts.append(" ")
            elif t == W + "noBreakHyphen":
                parts.append("-")
            elif t in (W + "drawing", W + "pict", W + "object"):
                for sub in ch.iter():
                    for k, v in sub.attrib.items():
                        if k in (R + "embed", R + "id") and v in rid_map:
                            fname = rid_map[v]
                            if fname in SKIP_IMAGES:
                                continue
                            if fname in WMF_TEX:
                                parts.append(WMF_TEX[fname])
                                stats["wmf"] += 1
                            elif fname in MAP_NAMES:
                                out_name = MAP_NAMES[fname]
                                stem = out_name.rsplit(".", 1)[0]
                                parts.append(f"\n\n![{stem}](images/{url_encode_space(out_name)})\n\n")
                                stats["maps"] += 1
                            else:
                                stats["unmapped"].append(fname)
                                parts.append(f"[IMAGE:{fname}]")
        txt = "".join(parts)
        if not txt:
            return ""
        if "$" not in txt and "![" not in txt and txt.strip():
            if vert == "superscript":
                return f"<sup>{txt}</sup>"
            elif vert == "subscript":
                return f"<sub>{txt}</sub>"
        return txt
    for ch in elem:
        parts.append(extract_run_text(ch, rid_map, stats))
    return "".join(parts)

def para_to_text(p_elem, rid_map: dict[str, str], stats: dict) -> str:
    parts = [
        extract_run_text(ch, rid_map, stats)
        for ch in p_elem
        if ch.tag in (W + "r", W + "hyperlink", W + "smartTag", W + "ins")
    ]
    txt = "".join(parts).replace("\u00a0", " ")
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in txt.split("\n")]
    return "\n".join(lines).strip()

def table_to_markdown(tbl_elem, rid_map: dict[str, str], stats: dict) -> str:
    rows_raw = tbl_elem.findall(W + "tr")
    if not rows_raw:
        return ""
    grid: list[list[str]] = []
    active_vmerge: dict[int, str] = {}
    max_cols = 0
    for tr in rows_raw:
        row_cells: list[str] = []
        col = 0
        for tc in tr.findall(W + "tc"):
            tcpr = tc.find(W + "tcPr")
            span = 1
            vm = None
            if tcpr is not None:
                gs = tcpr.find(W + "gridSpan")
                if gs is not None:
                    span = int(gs.attrib.get(W + "val", "1"))
                vme = tcpr.find(W + "vMerge")
                if vme is not None:
                    vm = vme.attrib.get(W + "val", "continue")
            paras = [para_to_text(p, rid_map, stats) for p in tc.findall(W + "p")]
            cell_txt = " ".join(x for x in paras if x).strip()
            cell_txt = re.sub(r"\s+", " ", cell_txt.replace("\n", " ").replace("|", "\\|"))
            if vm == "continue":
                cell_txt = active_vmerge.get(col, cell_txt)
            elif vm == "restart":
                for c in range(col, col + span):
                    active_vmerge[c] = cell_txt
            else:
                for c in range(col, col + span):
                    active_vmerge.pop(c, None)
            for _ in range(span):
                row_cells.append(cell_txt)
            col += span
        max_cols = max(max_cols, len(row_cells))
        grid.append(row_cells)

    if not grid or max_cols == 0:
        return ""
    for r in grid:
        while len(r) < max_cols:
            r.append("")
    if max_cols == 1:
        return "\n\n".join(r[0] for r in grid if r[0])

    notes_below = []
    body_rows = []
    for r in grid[1:]:
        cleaned = ["То же" if c.strip() == '"' else c for c in r]
        if all(c.strip() == "" for c in cleaned):
            continue
        non_empty = [c for c in cleaned if c]
        if len(non_empty) >= 2 and len(set(non_empty)) == 1 and non_empty[0].startswith("Примечани"):
            notes_below.append(f"*{non_empty[0]}*")
        else:
            body_rows.append(cleaned)

    out = [
        "| " + " | ".join(grid[0]) + " |",
        "| " + " | ".join("---" for _ in range(max_cols)) + " |",
    ]
    for r in body_rows:
        out.append("| " + " | ".join(r) + " |")
    res = "\n".join(out)
    if notes_below:
        res += "\n\n" + "\n\n".join(notes_below)
    return res

def format_paragraph(txt: str) -> str:
    if not txt:
        return ""
    if txt.startswith("![") and txt.endswith(")"):
        return txt
    txt = re.sub(r" \.", ".", txt)
    txt = re.sub(r" ,", ",", txt)
    m = re.match(r"^(\$.+?\$)[,.;]?\s*\(([А-ЯЁ\d]+\.\d+)\)\s*$", txt, re.S)
    if m and m.group(1).count("$") == 2:
        inner = m.group(1)[1:-1].strip()
        return f"$$\n{inner}\n\\tag{{{m.group(2)}}}\n$$"
    m = re.match(r"^([А-ЯЁ\d]+(?:\.\d+)+)\s+(.+)$", txt, re.S)
    if m and not txt.startswith("#"):
        return f"**{m.group(1)}** {m.group(2)}"
    if re.match(r"^Таблица\s+[А-ЯЁ\d]+(?:\.\d+)*\b", txt):
        return f"**{txt}**"
    if re.match(r"^Примечани[ея]\b", txt):
        return f"*{txt}*"
    return txt

def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    stats = {"wmf": 0, "maps": 0, "unmapped": [], "tables": 0, "sections": 0}

    with zipfile.ZipFile(DOCX) as z:
        root = ET.fromstring(z.read("word/document.xml"))
        rels = ET.fromstring(z.read("word/_rels/document.xml.rels"))
        rid_map = {
            r.attrib["Id"]: os.path.basename(r.attrib["Target"])
            for r in rels
            if "media/" in r.attrib.get("Target", "")
        }
        # Save maps (optimize huge RGB PNGs image8/image9 to 256-color PNG)
        for src_name, dst_name in MAP_NAMES.items():
            raw = z.read(f"word/media/{src_name}")
            dst = IMG_DIR / dst_name
            if src_name in ("image8.png", "image9.png"):
                im = Image.open(io.BytesIO(raw)).convert("RGB")
                im_q = im.quantize(colors=256, method=Image.Quantize.FASTOCTREE)
                im_q.save(dst, format="PNG", optimize=True)
                print(f"  Optimized {src_name} ({len(raw)//1024} KB) -> {dst_name} ({dst.stat().st_size//1024} KB)")
            else:
                dst.write_bytes(raw)

    body = root.find(W + "body")
    sections: list[tuple[str, list[str]]] = []
    current_fn: str | None = None
    current_blocks: list[str] = []

    def flush():
        if current_fn is not None and current_blocks:
            sections.append((current_fn, current_blocks.copy()))

    for ch in body:
        if ch.tag == W + "p":
            txt = para_to_text(ch, rid_map, stats)
            if not txt:
                continue
            plain = re.sub(r"\s+", " ", txt).strip()
            if plain in SECTION_EXACT:
                flush()
                current_fn = SECTION_EXACT[plain]
                current_blocks = [f"# {plain}"]
                continue
            if current_fn is None:
                continue
            formatted = format_paragraph(txt)
            if formatted:
                current_blocks.append(formatted)
        elif ch.tag == W + "tbl":
            if current_fn is None:
                continue
            md_tbl = table_to_markdown(ch, rid_map, stats)
            if md_tbl:
                current_blocks.append(md_tbl)
                stats["tables"] += 1

    flush()
    stats["sections"] = len(sections)

    for fn, blocks in sections:
        content = "\n\n".join(blocks).strip() + "\n"
        content = re.sub(r"\n{3,}", "\n\n", content)
        (OUT_DIR / fn).write_text(content, encoding="utf-8")

    # Write Содержание.md
    toc_lines = [
        "# СП 131.13330.2025 Строительная климатология",
        "",
        "**СНиП 23-01-99***",
        "",
        "Утвержден приказом Минстроя России от 8 августа 2025 г. N 470/пр. Дата введения — 9 сентября 2025 года.",
        "",
        "Взамен СП 131.13330.2020 «СНиП 23-01-99* Строительная климатология».",
        "",
        "> Состояние оцифровки и сверки: [[_Состояние сверки СП 131.13330.2025]].",
        "",
        "## Содержание",
        "",
    ]
    for fn, _ in sections:
        toc_lines.append(f"- [[{fn[:-3]}]]")
    (OUT_DIR / "Содержание.md").write_text("\n".join(toc_lines) + "\n", encoding="utf-8")

    # Write _Состояние сверки
    status_md = """# Состояние сверки СП 131.13330.2025 «Строительная климатология»

**Статус:** перенесён целиком (20 разделов и приложений, 23 таблицы климатических данных, 2 формулы WMF → LaTeX, 10 карт Приложения А), подготовлено 23.12.2026. Со СтройКонсультантом и PDF не сверялся.

## Источники

- Основной: КонсультантПлюс, `.docx`, редакция 2025 г. (утв. приказом Минстроя России от 08.08.2025 № 470/пр, введён с 09.09.2025).
  Путь: `D:\\C_All\\SP\\sources\\СП131\\СП 131.13330.2025. Свод правил. Строительная климатология. С.docx`; только читался.
- Перенос: скрипт `tools/export_norms/export_sp131.py` (проект SP): текст и таблицы взяты напрямую из `word/document.xml` без OCR.

## Что сделано (23.12.2026)

- Все 20 частей (Предисловие, Введение, разделы 1–16, приложения А–Б) выгружены в отдельные файлы Markdown.
- Все 2 формулы WMF (`Б.1`, `Б.2`) отрисованы в PNG через System.Drawing, визуально расшифрованы и подставлены в LaTeX.
- Все 10 схематических карт Приложения А (`Рисунок А.1` … `Рисунок А.10`) перенесены в `images/`; тяжёлые `image8.png` и `image9.png` оптимизированы в 256-цветные PNG без потери читаемости.
- Объединённые по вертикали ячейки таблиц повторены; сквозные строки «Примечание — …» вынесены под таблицы.
"""
    (OUT_DIR / "_Состояние сверки СП 131.13330.2025.md").write_text(status_md, encoding="utf-8")

    print("SP 131 export complete!")
    print(f"  Sections written: {stats['sections']}")
    print(f"  Tables converted: {stats['tables']}")
    print(f"  WMF -> LaTeX:     {stats['wmf']}")
    print(f"  Maps embedded:    {stats['maps']}")
    print(f"  Unmapped images:  {stats['unmapped']}")
    print(f"  Output dir:       {OUT_DIR}")

if __name__ == "__main__":
    main()
