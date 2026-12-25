"""Export СП 446.1325800.2019 (изм. 1) from ConsultantPlus .docx to norms Markdown format.

Reads D:\\C_All\\SP\\sources\\СП446\\СП 446.1325800.2019. Свод правил. Инженерно-геологические из.docx
Writes D:\\C_All\\norms\\SP446.1325800\\ (one .md per section/appendix, Содержание.md, _Состояние сверки...).
"""
import os
import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

DOCX = Path(r"D:\C_All\SP\sources\СП446\СП 446.1325800.2019. Свод правил. Инженерно-геологические из.docx")
OUT_DIR = Path(r"D:\C_All\norms\SP446.1325800")

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"

# All 28 WMF objects visually transcribed from rendered PNGs (23.12.2026)
WMF_TEX: dict[str, str] = {
    "image2.wmf": "Бо\u0301льшие",
    "image3.wmf": "Бо\u0301льшая",
    "image4.wmf": r"$\varepsilon_{sl} \ge 0{,}01$",
    "image5.wmf": r"$\varepsilon_{sw} \ge 0{,}04$",
    "image6.wmf": r"$E = 11 + 0{,}03 E_{\text{д}} + 12\mu + 0{,}1 Z$",
    "image7.wmf": r"$\mu$",
    "image8.wmf": r"$E = 2 + 0{,}03 E_{\text{д}} + 10\mu + 0{,}1 Z$",
    "image9.wmf": r"$\rho$",
    "image10.wmf": r"$E = \rho e^{V_p / (0{,}126 + 34)} \cdot 10^{-1}$",
    "image11.wmf": r"$E = 2{,}7 + 0{,}014 E_{\text{д}} + 9{,}3\mu + 0{,}046 Z$",
    "image12.wmf": r"$E = 10{,}3 + 0{,}016 E_{\text{д}} + 0{,}11\mu + 0{,}047 Z$",
    "image13.wmf": r"$E = 12{,}2 + 0{,}007 E_{\text{д}} + 8{,}6\mu + 0{,}03 Z$",
    "image14.wmf": r"$\varphi$",
    "image15.wmf": r"$\varphi = 5{,}64 \cdot 10^{-2} G - 29$",
    "image16.wmf": r"$\varphi = 4{,}98 \cdot 10^{-2} V_s + 23{,}3$",
    "image17.wmf": r"$\varphi = 0{,}378 \cdot 10^{-4} G - 28{,}6$",
    "image18.wmf": r"$\varphi = 8{,}468 \cdot 10^{-5} V_s^3 + 27{,}8$",
    "image19.wmf": r"$\sigma_{\text{сж}}$",
    "image20.wmf": r"$\mu_{\text{д}}$",
    "image21.wmf": r"$\sigma_{\text{сж}} = \frac{V_p^2 \rho (1 - 2\mu_{\text{д}})}{2C(1 - 2\mu_{\text{д}})} \cdot 10^{-3}$",
    "image22.wmf": r"$\sigma_{\text{сж}} = \frac{r V_s^2}{C} \cdot 10^{-3}$",
    "image23.wmf": r"$\rho_d$",
    "image24.wmf": r"$\rho_d = 1{,}013 V_p^{0{,}125} - 0{,}390$",
    "image25.wmf": r"$\rho_d = 0{,}332 \cdot 10^{-3} V_p + 1{,}660$",
    "image26.wmf": r"$\rho_d = 1{,}19 + 475 \cdot 10^{-6} V_s$",
    "image27.wmf": r"$\varphi$",
    "image28.wmf": r"$\varphi$",
    "image29.wmf": r"$\varphi$",
}

SKIP_IMAGES = {"image1.png"}

# Map exact heading text -> output filename
SECTION_EXACT: dict[str, str] = {
    "Предисловие": "Предисловие.md",
    "Введение": "Введение.md",
    "1 Область применения": "1 Область применения.md",
    "2 Нормативные ссылки": "2 Нормативные ссылки.md",
    "3 Термины и определения": "3 Термины и определения.md",
    "4 Общие положения": "4 Общие положения.md",
    "5 Состав инженерно-геологических изысканий. Общие технические требования": "5 Состав инженерно-геологических изысканий. Общие технические требования.md",
    "8 Инженерно-геологические изыскания при строительстве и реконструкции зданий и сооружений": "8 Инженерно-геологические изыскания при строительстве и реконструкции зданий и сооружений.md",
    "Приложение А": "Приложение А Виды специфических грунтов и их основные характеристики.md",
    "Приложение Б": "Приложение Б Виды, глубины и назначение инженерно-геологических выработок.md",
    "Приложение В": "Приложение В Способы и разновидности бурения инженерно-геологических скважин.md",
    "Приложение Г": "Приложение Г Методы и задачи инженерно-геофизических исследований.md",
    "Приложение Д": "Приложение Д Виды и объемы инженерно-геофизических исследований.md",
    "Приложение Е": "Приложение Е Методы полевых испытаний грунтов и задачи, решаемые при их использовании.md",
    "Приложение Ж": "Приложение Ж Определение физико-механических характеристик грунтов по результатам статического и динамического зондирования.md",
    "Приложение И": "Приложение И Виды и продолжительность откачек и наливов в гидрогеологических скважинах.md",
    "Приложение К": "Приложение К Методы определения гидрогеологических параметров и характеристик.md",
    "Приложение Л": "Приложение Л Виды лабораторных определений состава, характеристик физических и механических свойств грунтов.md",
    "Приложение М": "Приложение М Показатели физических свойств и химического состава природных вод и методы их лабораторных определений.md",
    "Приложение Н": "Приложение Н Виды инженерно-геологических исследований в составе специальных инженерных изысканий.md",
    "Приложение П": "Приложение П Оценка степени трещиноватости скальных грунтов.md",
    "Приложение Р": "Приложение Р Правила производства инженерно-геологических работ при эксплуатации зданий и сооружений.md",
    "Приложение С": "Приложение С Правила производства инженерно-геологических работ для подготовки проекта организации работ по сносу.md",
    "БИБЛИОГРАФИЯ": "Библиография.md",
    "Библиография": "Библиография.md",
}

def match_section(plain: str) -> str | None:
    if plain in SECTION_EXACT:
        return SECTION_EXACT[plain]
    if plain.startswith("6 Инженерно-геологические изыскания для подготовки документов"):
        return "6 Инженерно-геологические изыскания для подготовки документов территориального планирования.md"
    if plain.startswith("7 Инженерно-геологические изыскания для архитектурно-строительного"):
        return "7 Инженерно-геологические изыскания для архитектурно-строительного проектирования.md"
    return None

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
                            else:
                                stats["unmapped"].append(fname)
                                parts.append(f"[IMAGE:{fname}]")
        txt = "".join(parts)
        if not txt:
            return ""
        if "$" not in txt and txt.strip():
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
    return re.sub(r"[ \t]+", " ", txt).strip()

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
    stats = {"wmf": 0, "unmapped": [], "tables": 0, "sections": 0}

    with zipfile.ZipFile(DOCX) as z:
        root = ET.fromstring(z.read("word/document.xml"))
        rels = ET.fromstring(z.read("word/_rels/document.xml.rels"))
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
            txt = para_to_text(ch, rid_map, stats)
            if not txt:
                continue
            plain = re.sub(r"\s+", " ", txt).strip()
            fn = match_section(plain)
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
        "# СП 446.1325800.2019 Инженерно-геологические изыскания для строительства",
        "",
        "**Общие правила производства работ**",
        "",
        "Утвержден приказом Минстроя России от 5 июня 2019 г. N 329/пр. Дата введения — 6 декабря 2019 года.",
        "",
        "Редакция с Изменением N 1 (утв. приказом Минстроя России от 23.05.2022 N 400/пр, введено с 24.06.2022).",
        "",
        "> Состояние оцифровки и сверки: [[_Состояние сверки СП 446.1325800.2019]].",
        "",
        "## Содержание",
        "",
    ]
    for fn, _ in sections:
        toc_lines.append(f"- [[{fn[:-3]}]]")
    (OUT_DIR / "Содержание.md").write_text("\n".join(toc_lines) + "\n", encoding="utf-8")

    # Write _Состояние сверки
    status_md = """# Состояние сверки СП 446.1325800.2019 «Инженерно-геологические изыскания для строительства» (изм. 1)

**Статус:** перенесён целиком (26 разделов и приложений, 28 WMF-объектов → LaTeX/текст, 0 рисунков), подготовлено 23.12.2026. Со СтройКонсультантом и PDF не сверялся.

## Источники

- Основной: КонсультантПлюс, `.docx`, сводная редакция с изм. 1 (приказ Минстроя России от 23.05.2022 № 400/пр), дата сохранения 22.12.2026.
  Путь: `D:\\C_All\\SP\\sources\\СП446\\СП 446.1325800.2019. Свод правил. Инженерно-геологические из.docx`; только читался.
- В той же папке лежит отдельный `.docx` Изменения № 1 для контрольной сверки.
- Перенос: скрипт `tools/export_norms/export_sp446.py` (проект SP): текст и таблицы взяты напрямую из `word/document.xml` без OCR.

## Что сделано (23.12.2026)

- Все 26 частей (Предисловие, Введение, разделы 1–8, приложения А–С, Библиография) выгружены в отдельные файлы Markdown.
- Все 28 WMF-объектов (формулы, обозначения, слова с ударением «Бо́льшие» / «Бо́льшая») отрисованы в PNG через System.Drawing, визуально расшифрованы и подставлены в текст / LaTeX.
- Объединённые по вертикали ячейки таблиц повторены; сквозные строки «Примечание — …» вынесены под таблицы; ячейки со знаком повтора `"` заменены на «То же».

## Найденные особенности оригинала (не исправлялись молча)

- Приложение Г (формула в таблице для $\\sigma_{\\text{сж}}$, `image21.wmf`): в `.docx` напечатано $(1 - 2\\mu_{\\text{д}})$ одновременно в числителе и знаменателе.
- Приложение Г (формула для $\\sigma_{\\text{сж}}$ через $V_s$, `image22.wmf`): в `.docx` напечатано латинское $r$ вместо $\\rho$.
"""
    (OUT_DIR / "_Состояние сверки СП 446.1325800.2019.md").write_text(status_md, encoding="utf-8")

    print("SP 446 export complete!")
    print(f"  Sections written: {stats['sections']}")
    print(f"  Tables converted: {stats['tables']}")
    print(f"  WMF -> LaTeX:     {stats['wmf']}")
    print(f"  Unmapped images:  {stats['unmapped']}")
    print(f"  Output dir:       {OUT_DIR}")

if __name__ == "__main__":
    main()
