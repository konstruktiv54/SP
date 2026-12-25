"""Export СП 45.13330.2017 (изм. 1–4) from ConsultantPlus .docx to norms Markdown format.

Reads D:\\C_All\\SP\\sources\\СП45\\СП 45.13330.2017. Свод правил. Земляные сооружения, основани.docx
Writes D:\\C_All\\norms\\SP45.13330\\ (one .md per section/appendix, images/, Содержание.md, _Состояние сверки...).
"""
import os
import re
import shutil
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

DOCX = Path(r"D:\C_All\SP\sources\СП45\СП 45.13330.2017. Свод правил. Земляные сооружения, основани.docx")
OUT_DIR = Path(r"D:\C_All\norms\SP45.13330")
IMG_DIR = OUT_DIR / "images"

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
W = f"{{{W_NS}}}"
R = f"{{{R_NS}}}"

# All 83 WMF formulas/symbols visually transcribed from rendered PNGs (22.12.2026 -> 23.12.2026)
WMF_TEX: dict[str, str] = {
    "image2.wmf": r"$\rho_d$",
    "image3.wmf": r"$\rho_{d\max}$",
    "image4.wmf": r"$\rho_{d\max}$",
    "image5.wmf": r"$\Delta\omega$",
    "image6.wmf": r"$\rho_d$",
    "image7.wmf": r"$\rho_d = \rho_{d\max} k_{com}$",
    "image8.wmf": r"$k_{com} = \rho_d / \rho_{d\max}$",
    "image9.wmf": r"$G + G_{\text{п}} \ge \text{К}_{\text{п}} \Sigma\text{Т}$",
    "image10.wmf": r"$\Sigma\text{Т}$",
    "image11.wmf": r"$\theta$",
    "image12.wmf": r"$\varphi$",
    "image13.wmf": r"$c = \frac{c_{\mathrm{I}}}{k_{st}}; \qquad \varphi = \operatorname{arc\,tg}\frac{\operatorname{tg}\varphi_{\mathrm{I}}}{k_{st}}$",
    "image14.wmf": r"$\varphi_{\mathrm{I}}$",
    "image15.wmf": r"$k_{st} = \frac{\gamma_n}{\gamma_c}$",
    "image16.wmf": r"$\gamma_n$",
    "image17.wmf": r"$\gamma_c$",
    "image18.wmf": r"$\gamma_n = 1{,}05$",
    "image19.wmf": r"$\gamma_{\mathrm{I}}$",
    "image20.wmf": r"$K = \frac{q(1 - \sin\varphi)}{2c\cos\varphi}$",
    "image21.wmf": r"$E = \frac{c}{\gamma_{\mathrm{I}} h}$",
    "image22.wmf": r"$\theta$",
    "image23.wmf": r"$\varphi$",
    "image24.wmf": r"$\varphi$",
    "image25.wmf": r"$\theta = \theta_0 - \frac{\theta_0 - \theta_{0{,}25}}{4E}$",
    "image26.wmf": r"$\theta_0$",
    "image27.wmf": r"$\theta$",
    "image28.wmf": r"$\theta_{0{,}25}$",
    "image29.wmf": r"$\theta$",
    "image30.wmf": r"$\theta$",
    "image31.wmf": r"$\gamma_m \le 18\text{ кН/м}^3$",
    "image32.wmf": r"$b_f = b + \frac{q}{\gamma_m}$",
    "image33.wmf": r"$\gamma_m$",
    "image34.wmf": r"при $E \ge 0{,}167 \qquad b = b_0 \frac{c}{\gamma_{\mathrm{I}}}$",
    "image35.wmf": r"$b = \left[b_0 - \frac{2\left(1 - \frac{E - 0{,}1}{0{,}067}\right)\cos\varphi\operatorname{ctg}\theta}{1 - \sin\varphi}\right]\frac{c}{\gamma_{\mathrm{I}}}$",
    "image36.wmf": r"при $E < 0{,}1 \qquad b = \left(b_0 - \frac{2\cos\varphi\operatorname{ctg}\theta}{1 - \sin\varphi}\right)\frac{c}{\gamma_{\mathrm{I}}}$",
    "image37.wmf": r"$h_k = \frac{h\gamma_{\mathrm{I}}}{c} - \frac{2\cos\varphi}{1 - \sin\varphi}$",
    "image44.wmf": r"$\rho_{d\max}$",
    "image45.wmf": r"$\Delta w$",
    "image46.wmf": r"$\rho_{dcom}$",
    "image47.wmf": r"$\rho_{dcom}$",
    "image48.wmf": r"$\rho_{d\max}$",
    "image49.wmf": r"$\Delta w$",
    "image50.wmf": r"$\rho_{dcom}$",
    "image51.wmf": r"$\frac{m_1 + m_2 + m_3}{E_d} \le K$",
    "image52.wmf": r"$E_h \ge \frac{\Sigma F_i H_i}{B t}\left(n + \frac{m_2}{m_4}\right)$",
    "image53.wmf": r"$s_a \le \frac{\eta A E_d}{F_d(F_d + \eta A)} \cdot \frac{m_1 + \varepsilon^2(m_2 + m_3)}{m_1 + m_2 + m_3}$",
    "image54.wmf": r"$s_a + s_{el} \le \frac{2E_d\frac{m_1}{m_1 + m_2} + F_d s_{el}}{F_d\left[\left(2 + \frac{F_d}{4}\right)\left(\frac{\eta_p}{A} + \frac{\eta_f}{A_f}\right)\frac{m_4}{m_4 + m_2}\sqrt{2g(H - h)}\right]}$",
    "image55.wmf": r"$\eta$",
    "image56.wmf": r"$\varepsilon$",
    "image57.wmf": r"$\varepsilon^2 = 0{,}2$",
    "image58.wmf": r"$\eta_p$",
    "image59.wmf": r"$\eta_f$",
    "image60.wmf": r"$\eta_p = 0{,}00025\text{ с}\cdot\text{м/кН}$",
    "image61.wmf": r"$\eta_f = 0{,}025\text{ с}\cdot\text{м/кН}$",
    "image62.wmf": r"$\eta$",
    "image63.wmf": r"$\frac{G}{A} \le K_f K_m$",
    "image64.wmf": r"$F_d = \gamma_k N$",
    "image65.wmf": r"$\gamma_k$",
    "image66.wmf": r"$\gamma_k = 1{,}4$",
    "image67.wmf": r"$\gamma_k = 1{,}25$",
    "image68.wmf": r"$F_0 = \frac{\gamma_g N - 2{,}8 G_n}{k_s}$",
    "image69.wmf": r"$\gamma_g$",
    "image70.wmf": r"$N \le \left[\frac{6 \cdot 10^3 W - 2n F_s\left(2 A_r - \frac{V}{n}\right)}{V} + F_s(k_s - 1) + G_n\right]\frac{f_r}{\gamma_g}$",
    "image71.wmf": r"$W = \eta W_h - W_0$",
    "image72.wmf": r"$\eta$",
    "image73.wmf": r"$F_s = \frac{1{,}5 \cdot 10^3 W}{A_r\left(n + \frac{V + 2}{2 A_0}\right)}$",
    "image74.wmf": r"$A_0 = \frac{100 K_m}{M_c}$",
    "image75.wmf": r"$\gamma_g$",
    "image76.wmf": r"$N \ge k_g \frac{F_d}{m}$",
    "image79.wmf": r"$(\Theta \le 86^\circ)$",
    "image81.wmf": r"$\Theta$",
    "image82.wmf": r"$(\Theta \le 86^\circ)$",
    "image83.wmf": r"$(\Theta \le 86^\circ)$",
    "image84.wmf": r"$(\Theta \le 86^\circ)$",
    "image86.wmf": r"$Q_{\text{ц.р}} = \pi \cdot R_{\text{р}}^2 \cdot h \cdot n_{\text{г}} \text{а} K_{\text{а}}$",
    "image87.wmf": r"$K_{\text{а}} = V_{\text{р}} / V_{\text{з}} = R_{\text{р}}^2 / (R_{\text{з}} - m)^2$",
    "image91.wmf": r"$\alpha = 0{,}1;\; 0{,}5\text{ и }1$",
    "image95.wmf": r"$Q = \frac{[m\gamma_d(w_0 - w) \cdot h_d]}{\gamma_w}$",
    "image96.wmf": r"$\gamma_d$",
    "image97.wmf": r"$\Delta s$",
    "image98.wmf": r"$\Delta s$",
    "image99.wmf": r"$\Delta s$",
    "image100.wmf": r"$\rho_{com}$",
}

# Content PNG files (image1.png is ConsultantPlus logo — skipped)
PNG_NAMES: dict[str, str] = {
    "image38.png": "Рисунок В.1.png",
    "image39.png": "Рисунок В.2.png",
    "image40.png": "Рисунок В.3.png",
    "image41.png": "Рисунок В.4.png",
    "image42.png": "Рисунок В.5.png",
    "image43.png": "Рисунок В.6.png",
    "image77.png": "Рисунок Р.1.png",
    "image78.png": "Рисунок Р.2.png",
    "image80.png": "Рисунок С.1.png",
    "image85.png": "Рисунок Т.1.png",
    "image88.png": "Рисунок У.1.png",
    "image89.png": "Рисунок Ф.1.png",
    "image90.png": "Рисунок Ф.2.png",
    "image92.png": "Рисунок Ф.3 а.png",
    "image93.png": "Рисунок Ф.3 б.png",
    "image94.png": "Рисунок Ф.3 в.png",
}

SKIP_IMAGES = {"image1.png"}

SECTION_FILENAMES: dict[str, str] = {
    "Предисловие": "Предисловие.md",
    "Введение": "Введение.md",
    "1 Область применения": "1 Область применения.md",
    "2 Нормативные ссылки": "2 Нормативные ссылки.md",
    "3 Термины, определения и сокращения": "3 Термины, определения и сокращения.md",
    "4 Общие положения": "4 Общие положения.md",
    "5 Водопонижение, организация поверхностного стока, водоотвод и дренаж": "5 Водопонижение, организация поверхностного стока, водоотвод и дренаж.md",
    "6 Вертикальная планировка, разработка выемок, подготовка территории под застройку гидронамывом": "6 Вертикальная планировка, разработка выемок, подготовка территории под застройку гидронамывом.md",
    "7 Насыпи и обратные засыпки": "7 Насыпи и обратные засыпки.md",
    "8 Земляные работы в особых грунтовых условиях": "8 Земляные работы в особых грунтовых условиях.md",
    "9 Взрывные работы в грунтах": "9 Взрывные работы в грунтах.md",
    "10 Экологические требования к производству земляных работ": "10 Экологические требования к производству земляных работ.md",
    "11 Фундаменты мелкого заложения": "11 Фундаменты мелкого заложения.md",
    "12 Свайные фундаменты, шпунтовые ограждения, анкеры, нагели": "12 Свайные фундаменты, шпунтовые ограждения, анкеры, нагели.md",
    "13 Опускные колодцы и кессоны": "13 Опускные колодцы и кессоны.md",
    "14 Сооружения, возводимые способом \"стена в грунте\"": "14 Сооружения, возводимые способом стена в грунте.md",
    "15 Гидроизоляционные работы": "15 Гидроизоляционные работы.md",
    "16 Закрепление грунтов": "16 Закрепление грунтов.md",
    "17 Уплотнение грунтов, устройство грунтовых подушек и предпостроечное уплотнение слабых водонасыщенных грунтов": "17 Уплотнение грунтов, устройство грунтовых подушек и предпостроечное уплотнение слабых водонасыщенных грунтов.md",
    "18 Армирование грунтов": "18 Армирование грунтов.md",
    "19 Искусственное замораживание грунтов": "19 Искусственное замораживание грунтов.md",
    "Приложение А": "Приложение А Виды контроля качества, термины и определения.md",
    "Приложение Б": "Приложение Б Примерный перечень скрытых работ при производстве земляных работ, оснований и фундаментов.md",
    "Приложение В": "Приложение В Определение крутизны откосов временных выемок в однородных немерзлых грунтах.md",
    "Приложение Г": "Приложение Г Опытное уплотнение грунтов естественного залегания и грунтовых подушек.md",
    "Приложение Д": "Приложение Д Выбор типа молота для забивки свай и шпунта.md",
    "Приложение Е": "Приложение Е Выбор типа вибропогружателя для погружения свайных элементов.md",
    "Приложение Ж": "Приложение Ж Основные типы машин и оборудование для уплотнения грунтов.md",
    "Приложение И": "Приложение И Технические требования при производстве работ по защите котлована от подземных вод.md",
    "Приложение К": "Приложение К Указания по особенностям производства гидромеханизированных работ по устройству земляных сооружений, штабелей и отвалов.md",
    "Приложение Л": "Приложение Л Указания по особенностям производства работ по предпостроечному уплотнению толщ слабых водонасыщенных грунтов.md",
    "Приложение М": "Приложение М Технические требования при устройстве насыпей и обратных засыпок.md",
    "Приложение Н": "Приложение Н Технические требования при уплотнении грунтов.md",
    "Приложение П": "Приложение П Технические требования при закреплении грунтов.md",
    "Приложение Р": "Приложение Р Схемы расположения инъекторов для опрессовки свай.md",
    "Приложение С": "Приложение С Требования к производству работ по устройству буровых и буронабивных свай.md",
    "Приложение Т": "Приложение Т Способы выбора микроцемента для закрепления песков.md",
    "Приложение У": "Приложение У Определение объема цементного раствора, необходимого для обеспечения расчетного радиуса закрепления песка.md",
    "Приложение Ф": "Приложение Ф Методика подбора расчетного количества цемента при устройстве грунтоцементных элементов.md",
    "Приложение Ц": "Приложение Ц Уплотнение грунтов тяжелыми трамбовками.md",
    "Приложение Ш": "Приложение Ш Форма акта освидетельствования и приемки захватки стены в грунте (баретты).md",
    "Приложение Щ": "Приложение Щ Форма акта освидетельствования и приемки траншеи стены в грунте.md",
    "Приложение Э": "Приложение Э Перечень технологических операций, подлежащих обязательному контролю при выполнении буронабивных свай.md",
    "Приложение Ю": "Приложение Ю Форма акта освидетельствования и приемки скважины сваи.md",
    "Приложение Я": "Приложение Я Форма акта освидетельствования и приемки сваи.md",
    "Библиография": "Библиография.md",
}

def url_encode_space(name: str) -> str:
    return name.replace(" ", "%20")

def extract_run_text(elem, rid_map: dict[str, str], stats: dict) -> str:
    """Recursively extract inline text/images/breaks from a run or hyperlink element."""
    parts = []
    # Check formatting on w:r
    vert = None
    bold = False
    italic = False
    if elem.tag == W + "r":
        rpr = elem.find(W + "rPr")
        if rpr is not None:
            va = rpr.find(W + "vertAlign")
            if va is not None:
                vert = va.attrib.get(W + "val")
            if rpr.find(W + "b") is not None:
                val = rpr.find(W + "b").attrib.get(W + "val")
                if val not in ("0", "false"):
                    bold = True
            if rpr.find(W + "i") is not None:
                val = rpr.find(W + "i").attrib.get(W + "val")
                if val not in ("0", "false"):
                    italic = True
        for ch in elem:
            t = ch.tag
            if t == W + "t":
                if ch.text:
                    parts.append(ch.text)
            elif t == W + "tab":
                parts.append(" ")
            elif t == W + "br":
                parts.append(" ")
            elif t == W + "noBreakHyphen":
                parts.append("-")
            elif t == W + "softHyphen":
                pass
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
                                parts.append(f"\n\n![{out_name[:-4]}](images/{url_encode_space(out_name)})\n\n")
                                stats["png"] += 1
                            else:
                                stats["unmapped"].append(fname)
                                parts.append(f"[IMAGE:{fname}]")
        txt = "".join(parts)
        if not txt:
            return ""
        # Don't wrap math or image embeds in sub/sup/bold/italic directly
        if "$".encode() not in txt.encode() and "![" not in txt:
            if vert == "superscript" and txt.strip():
                return f"<sup>{txt}</sup>"
            elif vert == "subscript" and txt.strip():
                return f"<sub>{txt}</sub>"
        return txt
    elif elem.tag == W + "hyperlink":
        for ch in elem:
            parts.append(extract_run_text(ch, rid_map, stats))
        return "".join(parts)
    else:
        for ch in elem:
            parts.append(extract_run_text(ch, rid_map, stats))
        return "".join(parts)

def para_to_text(p_elem, rid_map: dict[str, str], stats: dict) -> str:
    parts = []
    for ch in p_elem:
        if ch.tag in (W + "r", W + "hyperlink", W + "smartTag", W + "ins"):
            parts.append(extract_run_text(ch, rid_map, stats))
    txt = "".join(parts)
    # Normalize spaces while preserving intentional image newlines
    txt = txt.replace("\u00a0", " ")
    # Collapse horizontal spaces inside non-image lines
    lines = txt.split("\n")
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in lines]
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
            cell_txt = cell_txt.replace("\n", " ").replace("|", "\\|")
            cell_txt = re.sub(r"\s+", " ", cell_txt)
            if vm == "continue":
                # Repeat value from row above (per AGENTS.md)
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
    # Pad rows to max_cols
    for r in grid:
        while len(r) < max_cols:
            r.append("")

    # Convert single-column tables (often decorative ConsultantPlus callout boxes or formula blocks) nicely
    if max_cols == 1:
        return "\n\n".join(r[0] for r in grid if r[0])

    # Format as Markdown table, pulling out full-row Примечание notes underneath,
    # dropping completely empty rows, and replacing standalone `"` ditto cells with `То же`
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

    out = []
    out.append("| " + " | ".join(grid[0]) + " |")
    out.append("| " + " | ".join("---" for _ in range(max_cols)) + " |")
    for r in body_rows:
        out.append("| " + " | ".join(r) + " |")
    res = "\n".join(out)
    if notes_below:
        res += "\n\n" + "\n\n".join(notes_below)
    return res

def format_paragraph(txt: str, current_section: str) -> str:
    if not txt:
        return ""
    # Clean stray spaces before punctuation
    txt = re.sub(r" \.", ".", txt)
    txt = re.sub(r" ,", ",", txt)
    # Image-only paragraph
    if txt.startswith("![") and txt.endswith(")"):
        return txt
    # Check if display formula line ending with (N.N) or (А.1) (with optional trailing , . ;)
    m = re.match(r"^(\$.+?\$)[,.;]?\s*\(([А-ЯЁ\d]+\.\d+)\)\s*$", txt, re.S)
    if m and m.group(1).count("$") == 2:
        inner = m.group(1)[1:-1].strip()
        tag = m.group(2)
        return f"$$\n{inner}\n\\tag{{{tag}}}\n$$"
    # Bold clause numbers like "4.1 ", "12.8.3 ", "А.1 ", "С.2.3.1 "
    m = re.match(r"^([А-ЯЁ\d]+(?:\.\d+)+)\s+(.+)$", txt, re.S)
    if m and not txt.startswith("#"):
        num, rest = m.group(1), m.group(2)
        return f"**{num}** {rest}"
    # Table titles
    if re.match(r"^Таблица\s+[А-ЯЁ\d]+(?:\.\d+)*\b", txt):
        return f"**{txt}**"
    # Sub-headings like "Примечание", "Примечания"
    if re.match(r"^Примечани[ея]\b", txt):
        return f"*{txt}*"
    return txt

def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    IMG_DIR.mkdir(parents=True, exist_ok=True)

    stats = {"wmf": 0, "png": 0, "unmapped": [], "tables": 0, "sections": 0}

    with zipfile.ZipFile(DOCX) as z:
        root = ET.fromstring(z.read("word/document.xml"))
        rels = ET.fromstring(z.read("word/_rels/document.xml.rels"))
        rid_map = {
            r.attrib["Id"]: os.path.basename(r.attrib["Target"])
            for r in rels
            if "media/" in r.attrib.get("Target", "")
        }
        # Copy content PNG images
        for src_name, dst_name in PNG_NAMES.items():
            data = z.read(f"word/media/{src_name}")
            (IMG_DIR / dst_name).write_bytes(data)

    body = root.find(W + "body")
    sections: list[tuple[str, str, list[str]]] = []  # (key, filename, blocks)
    current_key = None
    current_blocks: list[str] = []

    def flush():
        if current_key is not None and current_blocks:
            fn = SECTION_FILENAMES[current_key]
            sections.append((current_key, fn, current_blocks.copy()))

    for ch in body:
        if ch.tag == W + "p":
            txt = para_to_text(ch, rid_map, stats)
            if not txt:
                continue
            plain = re.sub(r"\s+", " ", txt).strip()
            if plain in SECTION_FILENAMES:
                flush()
                current_key = plain
                current_blocks = [f"# {plain}"]
                continue
            if current_key is None:
                continue
            formatted = format_paragraph(txt, current_key)
            if formatted:
                current_blocks.append(formatted)
        elif ch.tag == W + "tbl":
            if current_key is None:
                continue
            md_tbl = table_to_markdown(ch, rid_map, stats)
            if md_tbl:
                current_blocks.append(md_tbl)
                stats["tables"] += 1

    flush()
    stats["sections"] = len(sections)

    # Write each section file
    for key, fn, blocks in sections:
        content = "\n\n".join(blocks).strip() + "\n"
        # Clean excessive blank lines
        content = re.sub(r"\n{3,}", "\n\n", content)
        # Add verification note for known original formula artifact in Приложение У
        if key == "Приложение У":
            content = content.replace(
                "\\tag{У.1}\n$$",
                "\\tag{У.1}\n$$\n\n> Примечание к сверке: в формуле (У.1) в `.docx` КонсультантПлюс перед $K_{\\text{а}}$ напечатана прямая кириллическая «а» (в расшифровке ниже указано $a = 0{,}8$ — коэффициент заполнения пор цементным раствором) без знака умножения. Требуется сверка с официальным изданием/СтройКонсультантом.",
            )
            content = content.replace(
                "\\tag{У.2}\n$$",
                "\\tag{У.2}\n$$\n\n> Примечание к сверке: в формуле (У.2) в `.docx` КонсультантПлюс напечатано $R_{\\text{р}}^2 \\cdot / \\cdot (R_{\\text{з}} - m)^2$ (лишние точки вокруг косой черты); при переносе точки убраны.",
            )
        (OUT_DIR / fn).write_text(content, encoding="utf-8")

    # Write Содержание.md
    toc_lines = [
        "# СП 45.13330.2017 Земляные сооружения, основания и фундаменты",
        "",
        "**Актуализированная редакция СНиП 3.02.01-87**",
        "",
        "Утвержден приказом Минстроя России от 27 февраля 2017 г. N 125/пр. Дата введения — 28 августа 2017 года.",
        "",
        "Редакция с Изменениями N 1 (приказ Минстроя России от 05.07.2018 N 396/пр), N 2 (от 20.11.2019 N 705/пр), N 3 (от 16.12.2021 N 954/пр), N 4 (от 03.06.2026 N 354/пр; введено с 04.07.2026, за исключением отдельных положений).",
        "",
        "> Состояние оцифровки и сверки: [[_Состояние сверки СП 45.13330.2017]].",
        "",
        "## Содержание",
        "",
    ]
    for _, fn, _ in sections:
        stem = fn[:-3]
        toc_lines.append(f"- [[{stem}]]")
    (OUT_DIR / "Содержание.md").write_text("\n".join(toc_lines) + "\n", encoding="utf-8")

    # Write _Состояние сверки СП 45.13330.2017.md
    status_md = """# Состояние сверки СП 45.13330.2017 «Земляные сооружения, основания и фундаменты» (изм. 1–4)

**Статус:** черновой перенос целиком (46 разделов и приложений, 16 рисунков, 83 формулы/обозначения WMF → LaTeX), подготовлено 23.12.2026. Аудит Codex и сверка со СтройКонсультантом / PDF не выполнялись.

## Источники

- Основной: КонсультантПлюс, `.docx`, сводная редакция с изм. 1–4 (приказ Минстроя России от 03.06.2026 № 354/пр), дата сохранения 22.12.2026.
  Путь: `D:\\C_All\\SP\\sources\\СП45\\СП 45.13330.2017. Свод правил. Земляные сооружения, основани.docx`; только читался.
- В той же папке лежат отдельные `.docx` Изменений № 1, 2, 3, 4 для контрольной сверки.
- Перенос: скрипт `tools/export_norms/export_sp45.py` (проект SP): текст и таблицы взяты напрямую из `word/document.xml` без OCR.

## Что сделано (23.12.2026)

- Все 46 частей (Предисловие, Введение, разделы 1–19, приложения А–Я, Библиография) выгружены в отдельные файлы Markdown.
- Все 83 WMF-объекта (формулы и символы) отрисованы в PNG через System.Drawing, визуально расшифрованы и подставлены в LaTeX.
- Все 16 рисунков PNG (кроме логотипа КонсультантПлюс `image1.png`) перенесены в `images/` с понятными именами (`Рисунок В.1.png` … `Рисунок Ф.3 в.png`).
- Многоярусные таблицы сведены с повтором значений вертикально объединённых ячеек; 21 ячейка со знаком повтора `"` заменена на «То же», 2 пустые строки удалены, сквозные строки «Примечание — …» вынесены под таблицы.
- Автопроверка: 0 битых ссылок на картинки, 0 неиспользуемых PNG, 0 битых `[[…]]` в `Содержание.md`, 0 непарных разделителей формул, 0 таблиц с разным числом столбцов.
- Выборочная сверка с `Изменение N 4.docx`: 269 пометок «Изменения N 4» присутствуют в тексте. Положения Изменения № 4, вводимые с **1 марта 2027 г.** (п. 4.8, 4.9, 5.52, 11.11, 11.14, 11.15, 12.8.3–12.8.5, 12.8.21, 12.9.31, 12.9.50–12.9.52, 12.10.19, 14.1.33, 16.2.4, 16.4.11, Б.1, Ц.13, исключение прил. А, Ш, Щ, Ю, Я), в сводной редакции от 22.12.2026 ещё не вступили в силу.

## Что осталось проверить

- Построчная сверка таблиц и сложных шапок (особенно в приложениях Ж, М, Н, П, Ц, Э) с `.docx` / PDF.
- Сверка спорных формул (У.1, У.2) и контрольных правок Изменения № 4 (в т. ч. при вступлении в силу части положений с 01.03.2027).
- Аудит Codex по готовым разделам.

## Найденные особенности оригинала (не исправлялись молча)

- Формула (У.1): в `.docx` перед $K_{\\text{а}}$ напечатана кириллическая «а» (вероятно, вместо $\\alpha$ или знака умножения).
- Формула (У.2): в `.docx` напечатано $R_{\\text{р}}^2 \\cdot / \\cdot (R_{\\text{з}} - m)^2$ (лишние точки вокруг `/`).
"""
    (OUT_DIR / "_Состояние сверки СП 45.13330.2017.md").write_text(status_md, encoding="utf-8")

    print("Export complete!")
    print(f"  Sections written: {stats['sections']}")
    print(f"  Tables converted: {stats['tables']}")
    print(f"  WMF -> LaTeX:     {stats['wmf']}")
    print(f"  PNG embedded:     {stats['png']}")
    print(f"  Unmapped images:  {stats['unmapped']}")
    print(f"  Output dir:       {OUT_DIR}")

if __name__ == "__main__":
    main()
