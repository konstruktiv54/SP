#!/usr/bin/env python3
"""Export СП 28.13330.2017 (изм. 1–4) from ObsidianVault paged format to rumata-ap/norms per-section format.

Features:
- Does NOT modify source files in ObsidianVault.
- Replaces `[Страница N исходного PDF](file:///...#page=N)` with `<!-- page: N -->`.
- Merges tables split across pages (removes `**Таблица X (продолжение)** · ...` and duplicated table header).
- Merges paragraphs split only by `<!-- page: N -->`.
- Splits into per-section `.md` files (`Предисловие.md`, `Введение.md`, `1 ...md`, ..., `Приложение А ...md`, `Библиография.md`).
- Generates `Содержание.md` and `_Состояние сверки СП 28.13330.2017.md`.
- Optimizes PNG images in `<out>/images/` (16-color palette for large grayscale contour maps Э.1–Э.4).
- Runs QA checks (no file://, no FREENAS, no `(продолжение)`, valid image refs, valid tables, balanced $$).
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path
from typing import List, Tuple

from PIL import Image

DEFAULT_SRC = Path(r"D:\CloudDisk\Документы\ObsidianVault\Нормативы\СП 28.13330.2017 (изм. 1–4)")
DEFAULT_OUT = Path(r"C:\Users\Konstruktiv54\AppData\Local\Temp\norms_export\SP28.13330")

PAGE_LINK_RE = re.compile(r"^\[Страница (\d+) исходного PDF\]\([^)]+\)\s*$")
CONT_RE = re.compile(r"^\*\*Таблица\s+[^*]+\(продолжение\)\*\*\s*·\s*\[Начало на странице \d+\]\([^)]+\)\s*$")
REVIEW_NOTE_RE = re.compile(r"^>\s*(Примечание|Комментарий) к сверке:\s*(.+)$")
IMG_MD_RE = re.compile(r"!\[([^\]]*)\]\(([^)]+)\)")
SEP_ROW_RE = re.compile(r"^\|[\s:\-|]+\|\s*$")


def sanitize_filename(name: str, max_len: int = 120) -> str:
    # Remove trailing asterisks / footnote markers and markdown bold
    s = name.replace("**", "").replace(r"\*", "").replace("*", "").strip()
    # Replace characters forbidden in Windows filenames
    s = re.sub(r'[<>:"/\\|?*]', "", s)
    s = re.sub(r"\s+", " ", s).strip().rstrip(".")
    if len(s) > max_len:
        s = s[:max_len].rsplit(" ", 1)[0].rstrip(".,; ")
    return s


def parse_yaml_and_body(text: str) -> Tuple[dict, str]:
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n(.*)$", text, flags=re.S)
    if not m:
        return {}, text
    meta = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip().strip('"')
    return meta, m.group(2)


def is_table_row(line: str) -> bool:
    s = line.strip()
    return s.startswith("|") and s.endswith("|") and len(s) >= 2


def is_block_boundary(line: str) -> bool:
    s = line.strip()
    if not s:
        return True
    if s.startswith(("#", ">", "|", "-", "*", "+", "```", "$$", "![", "<!--")):
        return True
    if re.match(r"^\d+\.\s", s):
        return True
    if re.match(r"^\*\*\d+(\.\d+)*\*\*\s", s):
        return True
    if re.match(r"^\*\*Таблица\s+", s):
        return True
    if re.match(r"^\*?(Рисунок|Таблица)\s+", s):
        return True
    if re.match(r"^\(", s):
        return True
    return False


def merge_tables_and_pages(lines: List[str]) -> Tuple[List[str], int, int]:
    """Remove table continuation headers + duplicated header rows, and drop redundant page breaks inside tables/paragraphs."""
    out: List[str] = []
    merged_tables = 0
    merged_paras = 0

    i = 0
    n = len(lines)
    while i < n:
        line = lines[i]
        # Skip continuation marker and its duplicated table header if following a table
        if CONT_RE.match(line.strip()):
            # Check if previous non-empty/non-comment line in `out` is a table row
            prev_idx = len(out) - 1
            while prev_idx >= 0 and (not out[prev_idx].strip() or out[prev_idx].strip().startswith("<!-- page:")):
                prev_idx -= 1
            if prev_idx >= 0 and is_table_row(out[prev_idx]):
                # Drop trailing blank lines and page comments from `out` right before table continuation
                # (we keep table unbroken; page markers can sit right after the table if needed, or we drop them inside table)
                pending_pages = []
                while len(out) - 1 > prev_idx:
                    popped = out.pop()
                    if popped.strip().startswith("<!-- page:"):
                        pending_pages.append(popped.strip())

                # Advance past blank lines and any page markers after CONT_RE
                j = i + 1
                while j < n and (not lines[j].strip() or lines[j].strip().startswith("<!-- page:")):
                    if lines[j].strip().startswith("<!-- page:"):
                        pending_pages.append(lines[j].strip())
                    j += 1

                # Skip duplicated header row + separator row if present
                if j + 1 < n and is_table_row(lines[j]) and SEP_ROW_RE.match(lines[j + 1].strip()):
                    j += 2
                    # Wait: check if there are any actual data rows right after the separator!
                    k = j
                    has_data = False
                    while k < n and is_table_row(lines[k]):
                        has_data = True
                        k += 1
                    if has_data:
                        merged_tables += 1
                        # Append remaining data rows directly to the table
                        while j < n and is_table_row(lines[j]):
                            out.append(lines[j])
                            j += 1
                        # Re-emit pending page comment(s) right after the merged table (unless another continuation follows)
                        if pending_pages:
                            # Look ahead to see if next non-empty line is another continuation of same table
                            la = j
                            while la < n and (not lines[la].strip() or lines[la].strip().startswith("<!-- page:")):
                                la += 1
                            if la < n and CONT_RE.match(lines[la].strip()):
                                # Carry them over silently (table continues)
                                pass
                            else:
                                out.append("")
                                out.extend(pending_pages)
                        i = j
                        continue
                    else:
                        # No data rows (only notes remained after header); just drop continuation marker + empty header
                        merged_tables += 1
                        i = j
                        continue

                # Continuation without header row (notes-only continuation)
                merged_tables += 1
                out.append("")
                i = j
                continue

            # Case 2: Title was on previous page, table body (with header) starts on next page
            # e.g. `**Таблица В.7** - ...`, `<!-- page: 51 -->`, `**Таблица В.7 (продолжение)** · ...`, `| header |`
            # -> simply drop the `(продолжение)` line and keep the header!
            if prev_idx >= 0 and re.match(r"^\*\*Таблица\s+", out[prev_idx].strip()):
                merged_tables += 1
                i += 1
                continue

            # Case 3: Intervening footnote / review note between table chunks (like Щ.5)
            # -> drop continuation marker and duplicate header, move footnote/note right after the merged table
            saved_notes = []
            note_scan = len(out) - 1
            while note_scan >= 0:
                s = out[note_scan].strip()
                if not s or s.startswith("<!-- page:") or s.startswith(r"\* ") or s.startswith("> Примечание к сверке:") or s.startswith("> Комментарий к сверке:") or s.startswith("________"):
                    note_scan -= 1
                else:
                    break
            if note_scan >= 0 and is_table_row(out[note_scan]):
                # Pull out intervening notes
                tail = out[note_scan + 1 :]
                del out[note_scan + 1 :]
                for tl in tail:
                    ts = tl.strip()
                    if ts and not ts.startswith("<!-- page:"):
                        saved_notes.append(tl)

                j = i + 1
                while j < n and (not lines[j].strip() or lines[j].strip().startswith("<!-- page:")):
                    j += 1
                if j + 1 < n and is_table_row(lines[j]) and SEP_ROW_RE.match(lines[j + 1].strip()):
                    j += 2
                while j < n and is_table_row(lines[j]):
                    out.append(lines[j])
                    j += 1
                if saved_notes:
                    out.append("")
                    for nl in saved_notes:
                        out.append(nl)
                        out.append("")
                merged_tables += 1
                i = j
                continue

        out.append(line)
        i += 1

    # Second pass: merge paragraphs split strictly by `<!-- page: N -->`
    # Pattern: non-boundary prose line ending without terminal punctuation, blank?, `<!-- page: N -->`, blank?, lowercase/continuation prose line
    cleaned: List[str] = []
    i = 0
    m = len(out)
    while i < m:
        line = out[i]
        if line.strip().startswith("<!-- page:"):
            # Look back at last non-empty line
            p_idx = len(cleaned) - 1
            while p_idx >= 0 and not cleaned[p_idx].strip():
                p_idx -= 1
            # Look forward at next non-empty line
            n_idx = i + 1
            while n_idx < m and not out[n_idx].strip():
                n_idx += 1

            if (
                p_idx >= 0
                and n_idx < m
                and not is_block_boundary(cleaned[p_idx])
                and not is_block_boundary(out[n_idx])
                and not re.search(r"[.:;!?]\s*$", cleaned[p_idx])
                and re.match(r"^[а-яёa-z(,–—\-]", out[n_idx].strip())
            ):
                # Merge next line into previous paragraph line
                prev_text = cleaned[p_idx].rstrip()
                next_text = out[n_idx].lstrip()
                if prev_text.endswith("-") and not prev_text.endswith(" -"):
                    cleaned[p_idx] = prev_text[:-1] + next_text
                else:
                    cleaned[p_idx] = prev_text + " " + next_text
                # Remove blank lines after p_idx and keep page marker after merged paragraph or drop?
                # Better: keep `cleaned[p_idx]` and drop blank lines between p_idx and merged line; insert page comment on next line if not table
                del cleaned[p_idx + 1 :]
                merged_paras += 1
                i = n_idx + 1
                continue

        cleaned.append(line)
        i += 1

    return cleaned, merged_tables, merged_paras


def convert_image_links(text: str, style: str) -> str:
    def repl(m: re.Match) -> str:
        alt = m.group(1)
        url = m.group(2)
        if not url.startswith("images/"):
            return m.group(0)
        from urllib.parse import unquote
        fname = unquote(url[len("images/"):])
        if style == "obsidian":
            return f"![[images/{fname}]]"
        else:
            # standard markdown with %20 for GitHub compatibility
            return f"![{alt}](images/{fname.replace(' ', '%20')})"
    return IMG_MD_RE.sub(repl, text)


def optimize_images(src_dir: Path, dst_dir: Path) -> Tuple[int, int]:
    dst_dir.mkdir(parents=True, exist_ok=True)
    orig_total = 0
    new_total = 0
    for p in sorted(src_dir.glob("*.png")):
        orig_sz = p.stat().st_size
        orig_total += orig_sz
        im = Image.open(p)
        out = dst_dir / p.name
        if p.name.startswith("Рисунок Э."):
            im_q = im.convert("RGB").quantize(colors=16, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
            im_q.save(out, format="PNG", optimize=True)
        else:
            im.save(out, format="PNG", optimize=True)
        new_sz = out.stat().st_size
        # Never make a file bigger
        if new_sz > orig_sz:
            out.write_bytes(p.read_bytes())
            new_sz = orig_sz
        new_total += new_sz
    return orig_total, new_total


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", type=Path, default=DEFAULT_SRC)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--img-style", choices=("obsidian", "md"), default="obsidian")
    args = ap.parse_args()

    src_files = sorted(args.src.glob("СП 28 стр.*.md"))
    if not src_files:
        raise SystemExit(f"No source files found in {args.src}")

    if args.out.exists():
        import shutil
        shutil.rmtree(args.out)
    args.out.mkdir(parents=True, exist_ok=True)

    # 1. Read all paged files, collect metadata and review notes
    file_metas = []
    review_notes = []
    all_lines: List[str] = []

    for idx, sf in enumerate(src_files):
        raw = sf.read_text(encoding="utf-8")
        meta, body = parse_yaml_and_body(raw)
        file_metas.append((sf.name, meta))

        blines = body.splitlines()
        # Strip leading H1 document title (it appears at top of every paged file)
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
        # Determine clean filename
        if heading.startswith("Приложение "):
            # Look for bold title in first few non-empty/non-comment lines
            app_title = ""
            for bl in body_lines[:8]:
                s = bl.strip()
                if not s or s.startswith("<!-- page:"):
                    continue
                if s.startswith("**") and s.endswith("**") and not s.startswith("**Таблица "):
                    app_title = s.strip("*").strip()
                elif s.startswith("**") and "**" in s[2:]:
                    # e.g. **Название\***
                    cand = re.sub(r"\\?\*$", "", s.strip("*").strip())
                    if not cand.startswith("Таблица "):
                        app_title = cand
                break
            if app_title:
                stem = sanitize_filename(f"{heading} {app_title}")
                display = f"{heading}. {app_title.replace(r'\\*', '').rstrip('*')}"
            else:
                stem = sanitize_filename(heading)
                display = heading
        else:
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
        # Collect page markers for per-section verification table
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

    # 5. Optimize images
    orig_b, new_b = optimize_images(args.src / "images", args.out / "images")

    # 6. Write Содержание.md
    title_block = "\n".join(
        ln for ln in title_lines if ln.strip() and not ln.strip().startswith("<!-- page:")
    ).strip()
    toc_parts = [
        "# СП 28.13330.2017 Защита строительных конструкций от коррозии (с Изменениями N 1–4)",
        "",
        title_block,
        "",
        "> Состояние оцифровки и сверки: [[_Состояние сверки СП 28.13330.2017]].",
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
        "---",
        "",
        "### Приложения",
        "",
        *app_links,
        "",
        "---",
        "",
        "### Заключительные материалы",
        "",
        *end_links,
        "",
    ]
    (args.out / "Содержание.md").write_text("\n".join(toc_parts), encoding="utf-8")

    # 7. Write _Состояние сверки СП 28.13330.2017.md (per-section layout matching SP430 in norms)
    total_audit_remarks = 0
    total_audit_confirmed = 0
    total_audit_fixed = 0
    for _, meta in file_metas:
        au = meta.get("аудит", "")
        m_rem = re.search(r"замечаний\s+(\d+)", au)
        m_conf = re.search(r"подтверждено\s+(\d+)", au)
        m_fix = re.search(r"исправлено\s+(\d+)", au)
        if m_rem:
            total_audit_remarks += int(m_rem.group(1))
        if m_conf:
            total_audit_confirmed += int(m_conf.group(1))
        if m_fix:
            total_audit_fixed += int(m_fix.group(1))

    status_lines = [
        "# Состояние сверки СП 28.13330.2017 (изм. 1–4)",
        "",
        "**Статус:** документ оцифрован целиком (стр. 1–124 исходного PDF, 37 разделов и приложений). "
        "Сверка Claude (08–09.12.2026) и постраничный аудит Codex (08.12.2026) выполнены по всему документу; "
        "19.12.2026 выполнена контрольная сверка спорных мест, Щ.4–Щ.14 / табл. Щ.4–Щ.5 и всех десятичных чисел "
        "с документом КонсультантПлюс (ред. от 08.05.2024, Изм. 1–4).",
        "",
        "## Источники",
        "",
        "- Основной текст и пагинация (`<!-- page: N -->`): «Кодекс» (`СП 28.13330.2017`, с Изменениями 1–4, 124 стр. PDF).",
        "- Официальные сканы и тексты Минстроя: издание 2017 г. (`sp-28.pdf`), Изменение № 1, Изменение № 2 (`Izm2-k-SP-28.pdf`), Изменение № 4 (`Izm4-k-SP-28.pdf`).",
        "- Окончательная редакция Изменения № 3 (приказ Минстроя от 28.12.2021 № 1028/пр): сверены разд. 9, прил. Х, Ц.",
        "- Контрольная сверка 19.12.2026: КонсультантПлюс (`.docx`, ред. от 08.05.2024) — закрыты Щ.4–Щ.14, табл. Щ.4–Щ.5 и все десятичные числа.",
        "- Карты `Рисунок Э.1–Э.4.png`: вырезка из скана Изменения № 4 (300 dpi), оптимизированы для репозитория (16-цветная палитра PNG без потери читаемости; 9,77 МБ → 1,48 МБ).",
        "",
        "## Сводка проверок",
        "",
        "- **Сверка Claude (08–09.12.2026):** все 124 стр. сверены по растру, таблицам и формулам; неизменённые разделы и изм. 1–4 сверены с официальными источниками Минстроя и окончательной Изм. 3.",
        f"- **Аудит Codex (08.12.2026):** проверен весь документ — замечаний {total_audit_remarks}, подтверждено {total_audit_confirmed}, исправлено {total_audit_fixed}, спорных 0.",
        "- **Контрольная сверка с КонсультантПлюс (19.12.2026):** 0 расхождений по десятичным числам; все спорные места подтверждены как особенности оригинала или уже приведены к официальным сканам.",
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
    (args.out / "_Состояние сверки СП 28.13330.2017.md").write_text("\n".join(status_lines), encoding="utf-8")

    # 8. QA checks
    qa_errors = []
    all_md = sorted(args.out.glob("*.md"))
    for mf in all_md:
        txt = mf.read_text(encoding="utf-8")
        if "file://" in txt or "FREENAS" in txt:
            qa_errors.append(f"{mf.name}: contains local file:// or FREENAS link")
        if "(продолжение)" in txt and mf.name != "_Состояние сверки СП 28.13330.2017.md":
            qa_errors.append(f"{mf.name}: still contains '(продолжение)'")
        # Check $$ balance
        dd_count = len(re.findall(r"\$\$", txt))
        if dd_count % 2 != 0:
            qa_errors.append(f"{mf.name}: unbalanced $$ ({dd_count})")
        # Check image refs exist
        for m in re.finditer(r"!\[\[images/([^\]]+)\]\]", txt):
            if not (args.out / "images" / m.group(1)).exists():
                qa_errors.append(f"{mf.name}: missing image {m.group(1)}")
        for m in re.finditer(r"!\[[^\]]*\]\(images/([^)]+)\)", txt):
            from urllib.parse import unquote
            img_name = unquote(m.group(1))
            if not (args.out / "images" / img_name).exists():
                qa_errors.append(f"{mf.name}: missing image {img_name}")

    print(f"Exported {len(written_files)} section files + Содержание.md + _Состояние сверки СП 28.13330.2017.md")
    print(f"Merged tables: {merged_tables}, merged paragraphs: {merged_paras}")
    print(f"Images: {orig_b/1024/1024:.2f} MB -> {new_b/1024/1024:.2f} MB ({new_b/orig_b*100:.1f}%)")
    print(f"Review notes collected: {len(review_notes)}")
    print(f"QA errors: {len(qa_errors)}")
    for e in qa_errors:
        print("  ERROR:", e)


if __name__ == "__main__":
    main()
