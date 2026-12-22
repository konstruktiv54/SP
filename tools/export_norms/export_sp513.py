#!/usr/bin/env python3
"""Export СП 513.1325800.2022 (издание 2022) from ObsidianVault paged format to rumata-ap/norms per-section format.

Reuses core merging/sanitization helpers from export_sp28.py.
- Does NOT modify source files in ObsidianVault.
- Replaces `[Страница N исходного PDF](file:///...#page=N)` with `<!-- page: N -->`.
- Merges tables and paragraphs split across pages.
- Splits into per-section `.md` files (`Предисловие.md`, `Введение.md`, `1 ...md`, ..., `8 ...md`).
- Generates `Содержание.md` and `_Состояние сверки СП 513.1325800.2022.md`.
- Copies/optimizes PNG images into `<out>/images/`.
- Runs QA checks (no file://, no FREENAS, no `(продолжение)`, valid image refs, balanced $$).
"""

from __future__ import annotations

import argparse
import re
import shutil
from pathlib import Path
from typing import List, Tuple
from urllib.parse import unquote

from PIL import Image

from export_sp28 import (
    PAGE_LINK_RE,
    REVIEW_NOTE_RE,
    convert_image_links,
    merge_tables_and_pages,
    parse_yaml_and_body,
    sanitize_filename,
)

DEFAULT_SRC = Path(r"D:\CloudDisk\Документы\ObsidianVault\Нормативы\СП 513.1325800.2022 (издание 2022)")
DEFAULT_OUT = Path(r"d:\C_All\norms\SP513.1325800")


def copy_and_optimize_images(src_dir: Path, dst_dir: Path) -> Tuple[int, int]:
    dst_dir.mkdir(parents=True, exist_ok=True)
    orig_total = 0
    new_total = 0
    for p in sorted(src_dir.glob("*.png")):
        orig_sz = p.stat().st_size
        orig_total += orig_sz
        out = dst_dir / p.name
        try:
            im = Image.open(p)
            im.save(out, format="PNG", optimize=True)
            new_sz = out.stat().st_size
            if new_sz > orig_sz:
                shutil.copy2(p, out)
                new_sz = orig_sz
        except Exception:
            shutil.copy2(p, out)
            new_sz = orig_sz
        new_total += new_sz
    return orig_total, new_total


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", type=Path, default=DEFAULT_SRC)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--img-style", choices=("obsidian", "md"), default="obsidian")
    args = ap.parse_args()

    src_files = sorted(args.src.glob("СП 513 стр.*.md"))
    if not src_files:
        raise SystemExit(f"No source files found in {args.src}")

    if args.out.exists():
        shutil.rmtree(args.out)
    args.out.mkdir(parents=True, exist_ok=True)

    # 1. Read all paged files, collect metadata and review notes
    file_metas = []
    review_notes = []
    all_lines: List[str] = []

    for sf in src_files:
        raw = sf.read_text(encoding="utf-8")
        meta, body = parse_yaml_and_body(raw)
        file_metas.append((sf.name, meta))

        blines = body.splitlines()
        # Strip leading H1 document title (appears at top of paged files)
        start = 0
        while start < len(blines) and not blines[start].strip():
            start += 1
        if start < len(blines) and blines[start].startswith("# "):
            start += 1
        blines = blines[start:]

        for ln in blines:
            pm = PAGE_LINK_RE.match(ln.strip())
            if pm:
                all_lines.append(f"<!-- page: {pm.group(1)} -->")
            else:
                rm = REVIEW_NOTE_RE.match(ln.strip())
                if rm:
                    review_notes.append((sf.name, rm.group(1), rm.group(2)))
                all_lines.append(ln)

    # 2. Merge tables & paragraphs split by page breaks
    merged_lines, merged_tables, merged_paras = merge_tables_and_pages(all_lines)

    # 3. Split by `## ` headings into sections
    title_lines: List[str] = []
    sections: List[Tuple[str, List[str]]] = []
    cur_heading = None
    cur_lines: List[str] = []

    for ln in merged_lines:
        if ln.startswith("## "):
            if cur_heading is None:
                title_lines = cur_lines
            else:
                sections.append((cur_heading, cur_lines))
            cur_heading = ln[3:].strip()
            cur_lines = []
        else:
            cur_lines.append(ln)
    if cur_heading is not None:
        sections.append((cur_heading, cur_lines))

    # 4. Write section files & collect TOC entries
    intro_links = []
    main_links = []
    app_links = []
    end_links = []

    used_names = set()
    written_files = []

    for heading, body_lines in sections:
        stem = sanitize_filename(heading)
        display = heading
        if stem in used_names:
            raise ValueError(f"Duplicate filename stem: {stem}")
        used_names.add(stem)

        # Lower heading levels by 1 (`###` -> `##`, `####` -> `###`, ...)
        sec_lines = [f"# {heading}", ""]
        for bl in body_lines:
            if bl.startswith("###"):
                sec_lines.append(bl[1:])
            else:
                sec_lines.append(bl)

        content = "\n".join(sec_lines).strip() + "\n"
        content = re.sub(r"\n{3,}", "\n\n", content)
        content = convert_image_links(content, args.img_style)

        out_path = args.out / f"{stem}.md"
        out_path.write_text(content, encoding="utf-8")
        pages_in_sec = [int(m.group(1)) for m in re.finditer(r"<!-- page:\s*(\d+)\s*-->", content)]
        written_files.append((out_path, pages_in_sec))

        link = f"[[{stem}|{display}]]" if display != stem else f"[[{stem}]]"
        if heading in ("Предисловие", "Введение"):
            intro_links.append(f"- {link}")
        elif re.match(r"^\d+\s", heading):
            main_links.append(f"- {link}")
        elif heading.startswith("Приложение "):
            app_links.append(f"- {link}")
        else:
            end_links.append(f"- {link}")

    # 5. Copy/optimize images
    orig_b, new_b = copy_and_optimize_images(args.src / "images", args.out / "images")

    # 6. Write Содержание.md
    title_block = "\n".join(
        ln for ln in title_lines if ln.strip() and not ln.strip().startswith("<!-- page:")
    ).strip()
    toc_parts = [
        "# СП 513.1325800.2022 Анкерные крепления к бетону. Правила проектирования",
        "",
        title_block,
        "",
        "> Состояние оцифровки и сверки: [[_Состояние сверки СП 513.1325800.2022]].",
        "",
        "---",
        "",
        "## Содержание",
        "",
        "### Вводная часть",
        "",
        *intro_links,
        "",
        "---",
        "",
        "### Разделы",
        "",
        *main_links,
        "",
    ]
    if app_links:
        toc_parts.extend(["---", "", "### Приложения", "", *app_links, ""])
    if end_links:
        toc_parts.extend(["---", "", "### Заключительные материалы", "", *end_links, ""])
    (args.out / "Содержание.md").write_text("\n".join(toc_parts), encoding="utf-8")

    # 7. Write _Состояние сверки СП 513.1325800.2022.md
    total_audit_remarks = 0
    total_audit_confirmed = 0
    for _, meta in file_metas:
        au = meta.get("аудит", "")
        m_rem = re.search(r"замечаний\s+(\d+)", au)
        m_conf = re.search(r"подтверждено\s+(\d+)", au)
        if m_rem:
            total_audit_remarks += int(m_rem.group(1))
        if m_conf:
            total_audit_confirmed += int(m_conf.group(1))

    status_lines = [
        "# Состояние сверки СП 513.1325800.2022 (издание 2022)",
        "",
        f"**Статус:** документ оцифрован целиком (стр. 1–35 исходного PDF, {len(written_files)} разделов). "
        "Сверка Claude (03.12.2026), постраничный аудит Codex и повторный аудит Claude + Codex (слепая расшифровка формул) "
        "выполнены по всему документу; 20.12.2026 выполнена контрольная сверка десятичных чисел и примечаний к сверке "
        "с документом КонсультантПлюс (`.docx`, дата сохранения 20.12.2026), 37 PNG заменены на более чёткие изображения "
        f"из `.docx` (`Рисунок 7.5.png` оставлен из PDF), размер `images/`: 5,15 МБ → {new_b/1024/1024:.2f} МБ.",
        "",
        "## Источники",
        "",
        "- Основной текст, формулы и пагинация (`<!-- page: N -->`): исходный PDF СП 513.1325800.2022 (официальное издание 2022 г., 35 стр.).",
        "- Контрольная сверка 20.12.2026: КонсультантПлюс (`.docx`, утв. приказом Минстроя России от 24.03.2022 № 188/пр).",
        f"- Изображения (38 PNG): 37 PNG из `.docx` КонсультантПлюс (на 22 подрисунка добавлена курсивная литера *а/б/в/г* слева), `Рисунок 7.5.png` оставлен из PDF; суммарный размер {new_b/1024/1024:.2f} МБ.",
        "",
        "## Сводка проверок",
        "",
        "- **Сверка Claude (03.12.2026):** все 35 стр. сверены по растрам, таблицам и формулам.",
        f"- **Аудит Codex (03.12.2026):** проверен весь документ — замечаний {total_audit_remarks}, подтверждено {total_audit_confirmed}; повторный аудит Claude + Codex (слепая расшифровка формул по всему документу) — все подтверждённые исправлены.",
        "- **Контрольная сверка с КонсультантПлюс (20.12.2026):** 0 потерянных десятичных чисел (`DOCX − MD = ∅`); особенности оригинала (в т. ч. `ГОСТ 3408` вместо `ГОСТ 34028`) подтверждены. В `Рисунок 6.4.png` из `.docx` легенда исправлена (`точка приложения…`) и снизу добавлены формулы $N_{an,tot}=\\sum N_{an,i}$, $N_{an,\\max}=N_{an,1}$ (напечатано `l`).",
        "",
        "## Карта документа и состояние",
        "",
        "| Заметка | Страницы PDF | Статус |",
        "|---|---|---|",
        "| `Содержание.md` | 1 | готово (титул + оглавление со ссылками) |",
    ]
    prev_page = 1
    for out_path, pages_in_sec in written_files:
        if pages_in_sec:
            p_start = prev_page
            p_end = max(prev_page, max(pages_in_sec))
            prange = f"{p_start}" if p_start == p_end else f"{p_start}–{p_end}"
            prev_page = p_end
        else:
            prange = f"{prev_page}"
        status_lines.append(f"| `{out_path.name}` | {prange} | готово (сверено, аудит Codex) |")

    status_lines.extend([
        "",
        "## Сводка примечаний к сверке",
        "",
    ])
    for fname, kind, note in review_notes:
        status_lines.append(f"- `{fname}` — **{kind} к сверке:** {note}")
    status_lines.append("")
    (args.out / "_Состояние сверки СП 513.1325800.2022.md").write_text("\n".join(status_lines), encoding="utf-8")

    # 8. QA checks
    qa_errors = []
    all_md = sorted(args.out.glob("*.md"))
    for mf in all_md:
        txt = mf.read_text(encoding="utf-8")
        if "file://" in txt or "FREENAS" in txt:
            qa_errors.append(f"{mf.name}: contains local file:// or FREENAS link")
        if "(продолжение)" in txt and mf.name != "_Состояние сверки СП 513.1325800.2022.md":
            qa_errors.append(f"{mf.name}: still contains '(продолжение)'")
        dd_count = len(re.findall(r"\$\$", txt))
        if dd_count % 2 != 0:
            qa_errors.append(f"{mf.name}: unbalanced $$ ({dd_count})")
        for m in re.finditer(r"!\[\[images/([^\]]+)\]\]", txt):
            if not (args.out / "images" / m.group(1)).exists():
                qa_errors.append(f"{mf.name}: missing image {m.group(1)}")
        for m in re.finditer(r"!\[[^\]]*\]\(images/([^)]+)\)", txt):
            img_name = unquote(m.group(1))
            if not (args.out / "images" / img_name).exists():
                qa_errors.append(f"{mf.name}: missing image {img_name}")

    print(f"Exported {len(written_files)} section files + Содержание.md + _Состояние сверки СП 513.1325800.2022.md")
    print(f"Merged tables: {merged_tables}, merged paragraphs: {merged_paras}")
    print(f"Images: {orig_b/1024/1024:.2f} MB -> {new_b/1024/1024:.2f} MB ({new_b/orig_b*100:.1f}%)")
    print(f"Review notes collected: {len(review_notes)}")
    print(f"QA errors: {len(qa_errors)}")
    for e in qa_errors:
        print("  ERROR:", e)


if __name__ == "__main__":
    main()
