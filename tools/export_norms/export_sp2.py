"""Export СП 2.13130.2020 (ред. от 06.11.2025, изм. 1–2) from ConsultantPlus .docx to norms Markdown format.

Reads D:\\C_All\\SP\\sources\\СП 2\\СП 2.docx
Writes D:\\C_All\\norms\\SP2.13130\\ (one .md per section/appendix, images/, Содержание.md, _Состояние сверки...).
"""
import os
import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import quote

DOCX = Path(r"D:\C_All\SP\sources\СП 2\СП 2.docx")
OUT_DIR = Path(r"D:\C_All\norms\SP2.13130")
IMG_DIR = OUT_DIR / "images"

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"

# All 3 WMF symbols visually verified from rendered PNGs (23.12.2026)
WMF_TEX: dict[str, str] = {
    "image2.wmf": r"$\pm$",
    "image6.wmf": r"$\ge$",
    "image7.wmf": r"$\le$",
}

# All 9 content PNG figures in Appendix A (image1.png is ConsultantPlus logo — skipped)
PNG_NAMES: dict[str, str] = {
    "image3.png": "Рисунок А1 1.png",
    "image4.png": "Рисунок А1 2.png",
    "image5.png": "Рисунок А2.png",
    "image8.png": "Рисунок А3.png",
    "image9.png": "Рисунок А4 1.png",
    "image10.png": "Рисунок А4 2.png",
    "image11.png": "Рисунок А5 1.png",
    "image12.png": "Рисунок А5 2.png",
    "image13.png": "Рисунок А6.png",
}

SKIP_IMAGES = {"image1.png"}

SECTION_EXACT: dict[str, str] = {
    "Предисловие": "Предисловие.md",
    "1 Область применения": "1 Область применения.md",
    "2 Нормативные ссылки": "2 Нормативные ссылки.md",
    "3 Термины и определения": "3 Термины и определения.md",
    "4 Основные положения": "4 Основные положения.md",
    "5 Требования к строительным конструкциям": "5 Требования к строительным конструкциям.md",
    "6 Требования к зданиям и сооружениям": "6 Требования к зданиям и сооружениям.md",
    "Приложение А": "Приложение А Графические материалы к своду правил.md",
    "Приложение Б": "Приложение Б Варианты рекомендованных конструктивных решений.md",
}

SUBSECTION_HEADINGS: set[str] = {
    "5.1 Пожарно-техническая классификация",
    "5.2 Строительные конструкции",
    "5.3 Противопожарные преграды",
    "5.4 Здания, пожарные отсеки, помещения",
    "5.5. Требования к кровлям",
    "6.1 Производственные здания и здания сельскохозяйственного назначения",
    "6.2 Складские здания и здания холодильников",
    "6.3. Стоянки легковых автомобилей",
    "6.4 Надземные стоянки открытого типа для легковых автомобилей",
    "6.5 Жилые здания (дома) и общежития квартирного типа",
    "6.6 Административно-бытовые здания",
    "6.7 Общественные здания",
}


def extract_run_text(elem, rid_map: dict[str, str], stats: dict, zf: zipfile.ZipFile) -> str:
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
                            elif fname in PNG_NAMES:
                                out_name = PNG_NAMES[fname]
                                IMG_DIR.mkdir(parents=True, exist_ok=True)
                                (IMG_DIR / out_name).write_bytes(zf.read(f"word/media/{fname}"))
                                alt = out_name[:-4]
                                parts.append(f"![{alt}](images/{quote(out_name)})")
                                stats["png"] += 1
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
        parts.append(extract_run_text(ch, rid_map, stats, zf))
    return "".join(parts)


def para_to_text(p_elem, rid_map: dict[str, str], stats: dict, zf: zipfile.ZipFile) -> str:
    parts = [
        extract_run_text(ch, rid_map, stats, zf)
        for ch in p_elem
        if ch.tag in (W + "r", W + "hyperlink", W + "smartTag", W + "ins")
    ]
    txt = "".join(parts).replace("\u00a0", " ")
    return re.sub(r"[ \t]+", " ", txt).strip()


def table_to_markdown(tbl_elem, rid_map: dict[str, str], stats: dict, zf: zipfile.ZipFile) -> str:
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
            paras = [para_to_text(p, rid_map, stats, zf) for p in tc.findall(W + "p")]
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

    # Detect ConsultantPlus callout boxes (1-row table with empty leading cells)
    if len(grid) == 1:
        non_empty = [c for c in grid[0] if c.strip()]
        if len(non_empty) == 1 and (
            non_empty[0].startswith("КонсультантПлюс:")
            or non_empty[0].startswith("Список изменяющих документов")
        ):
            return f"> *{non_empty[0]}*"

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
    txt = re.sub(r" \.", ".", txt)
    txt = re.sub(r" ,", ",", txt)
    if txt in SUBSECTION_HEADINGS:
        return f"## {txt}"
    m = re.match(r"^([А-ЯЁ\d]+(?:\.\d+)+\.?)\s+(.+)$", txt, re.S)
    if m and not txt.startswith("#") and not txt.startswith("!["):
        return f"**{m.group(1)}** {m.group(2)}"
    if re.match(r"^Таблица\s+[А-ЯЁ\d]+(?:\.\d+)*\b", txt):
        return f"**{txt}**"
    if re.match(r"^Рисунок\s+[А-ЯЁ\d]+", txt):
        return f"**{txt}**"
    if re.match(r"^Примечани[ея]\b", txt):
        return f"*{txt}*"
    return txt


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    stats = {"wmf": 0, "png": 0, "unmapped": [], "tables": 0, "sections": 0}

    with zipfile.ZipFile(DOCX) as zf:
        root = ET.fromstring(zf.read("word/document.xml"))
        rels = ET.fromstring(zf.read("word/_rels/document.xml.rels"))
        rid_map = {
            r.attrib["Id"]: os.path.basename(r.attrib["Target"])
            for r in rels
            if "media/" in r.attrib.get("Target", "")
        }

        body = root.find(W + "body")
        sections: list[tuple[str, list[str]]] = []
        current_fn: str | None = None
        current_blocks: list[str] = []

        def flush():
            if current_fn is not None and current_blocks:
                sections.append((current_fn, current_blocks.copy()))

        for ch in body:
            if ch.tag == W + "p":
                txt = para_to_text(ch, rid_map, stats, zf)
                if not txt:
                    continue
                plain = re.sub(r"\s+", " ", txt).strip()
                fn = SECTION_EXACT.get(plain)
                if fn:
                    flush()
                    current_fn = fn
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
                md_tbl = table_to_markdown(ch, rid_map, stats, zf)
                if md_tbl:
                    current_blocks.append(md_tbl)
                    if md_tbl.startswith("| "):
                        stats["tables"] += 1

        flush()

    stats["sections"] = len(sections)

    for fn, blocks in sections:
        content = "\n\n".join(blocks).strip() + "\n"
        content = re.sub(r"\n{3,}", "\n\n", content)
        (OUT_DIR / fn).write_text(content, encoding="utf-8")

    # Write Содержание.md
    toc_lines = [
        "# СП 2.13130.2020 Системы противопожарной защиты. Обеспечение огнестойкости объектов защиты",
        "",
        "Утвержден приказом МЧС России от 12 марта 2020 г. N 151. Дата введения — 12 сентября 2020 года.",
        "",
        "Редакция от 06.11.2025 с Изменением N 1 (приказ МЧС России от 20.06.2023 N 641) и Изменением N 2 (приказ МЧС России от 06.11.2025 N 999, введено с 01.01.2026).",
        "",
        "> Состояние оцифровки и сверки: [[_Состояние сверки СП 2.13130.2020]].",
        "",
        "## Содержание",
        "",
    ]
    for fn, _ in sections:
        toc_lines.append(f"- [[{fn[:-3]}]]")
    (OUT_DIR / "Содержание.md").write_text("\n".join(toc_lines) + "\n", encoding="utf-8")

    # Write _Состояние сверки
    status_md = """# Состояние сверки СП 2.13130.2020 «Системы противопожарной защиты. Обеспечение огнестойкости объектов защиты» (изм. 1–2)

**Статус:** перенесён целиком (9 разделов и приложений, 3 WMF-символа → LaTeX, 9 PNG-рисунков Приложения А), подготовлено 23.12.2026. Со СтройКонсультантом и PDF не сверялся.

## Источники

- Основной: КонсультантПлюс, `.docx`, сводная редакция от 06.11.2025 с Изменением № 1 (приказ МЧС России от 20.06.2023 № 641) и Изменением № 2 (приказ МЧС России от 06.11.2025 № 999, действует с 01.01.2026).
  Путь: `D:\\C_All\\SP\\sources\\СП 2\\СП 2.docx`; только читался.
- В той же папке лежат отдельные `.docx` Изменения № 1 и Изменения № 2 для контрольной сверки.
- Перенос: скрипт `tools/export_norms/export_sp2.py` (проект SP): текст, таблицы и рисунки взяты напрямую из `word/document.xml` без OCR.

## Что сделано (23.12.2026)

- Все 9 частей (Предисловие, разделы 1–6, приложения А и Б) выгружены в отдельные файлы Markdown.
- Все 3 WMF-символа (`image2.wmf` = `$\\pm$`, `image6.wmf` = `$\\ge$`, `image7.wmf` = `$\\le$`) отрисованы в PNG через System.Drawing, визуально проверены и подставлены в LaTeX.
- Все 9 рисунков Приложения А (`Рисунок А1 1.png` … `Рисунок А6.png`) извлечены в `images/` без пережатия (6,7–21 КБ каждый).
- Объединённые по вертикали ячейки таблиц повторены; сквозные строки «Примечание — …» вынесены под таблицы; ячейки со знаком повтора `"` заменены на «То же»; служебные плашки КонсультантПлюс оформлены цитатами.

## Найденные особенности оригинала (не исправлялись молча)

- Пункты 6.5 и 6.7 (примечания КонсультантПлюс): в официальном тексте приведена ссылка на п. 5.6.2 вместо п. 5.5.2 (примечания КонсультантПлюс сохранены в тексте).
- Рисунок А3 (подпись): в оригинале напечатано «rнорм - нормируемое противопожарное состояние» (вероятно, опечатка вместо «расстояние»).
"""
    (OUT_DIR / "_Состояние сверки СП 2.13130.2020.md").write_text(status_md, encoding="utf-8")

    print("SP 2 export complete!")
    print(f"  Sections written: {stats['sections']}")
    print(f"  Tables converted: {stats['tables']}")
    print(f"  WMF -> LaTeX:     {stats['wmf']}")
    print(f"  PNG extracted:    {stats['png']}")
    print(f"  Unmapped images:  {stats['unmapped']}")
    print(f"  Output dir:       {OUT_DIR}")


if __name__ == "__main__":
    main()
