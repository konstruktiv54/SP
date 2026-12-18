from difflib import SequenceMatcher
from pathlib import Path
import re
import sys

import pdfplumber


PDF = Path(r'D:\_Библиотека\СНиП\СП 63.pdf')
FIGURE_BOUNDS = {117: (532, 887), 118: (671, 1331), 119: (250, 585),
                 131: (299, 586), 137: (212, 730), 138: (1142, 1488),
                 139: (1010, 1346), 140: (960, 1274),
                 141: (1004, 1513), 142: (334, 900), 148: (826, 1381)}


def normalize(text):
    text = re.sub(r'(?<=[а-яё])-\s*\n\s*(?=[а-яё])', '', text)
    text = re.sub(r'(?<=[а-яё])[\u0301\u00b4](?=[а-яё])', '', text)
    return re.findall(r'[а-яё]{2,}', text.casefold())


def source_text(page):
    page = page.crop((0, 54, page.width, 785))
    if page.page_number not in FIGURE_BOUNDS:
        return page.extract_text()
    y0, y1 = [value * 72 / 150 for value in FIGURE_BOUNDS[page.page_number]]
    before = page.crop((0, 54, page.width, y0)).extract_text()
    after = page.crop((0, y1, page.width, 785)).extract_text()
    return before + '\n' + after


def note_text(text):
    text = re.sub(r'^> Примечание к сверке:.*$', '', text, flags=re.M)
    text = re.sub(r'^>?\s*!\[[^\n]*?\]\([^\n]*?\)\s*$', '', text, flags=re.M)
    text = re.sub(r'\$[^$]*\$', '', text)
    return text


path = Path(sys.argv[1])
if path.is_dir():
    pages = {
        int(item.stem.split('-')[1]): item.read_text(encoding='utf-8-sig')
        for item in path.glob('page-???.md')
    }
else:
    text = path.read_text(encoding='utf-8-sig')
    chunks = re.split(r'^\[Страница (\d+) исходного PDF\]\([^\n]+\)\n', text, flags=re.M)
    pages = {int(number): body for number, body in zip(chunks[1::2], chunks[2::2])}

with pdfplumber.open(PDF, pages=list(pages)) as pdf:
    for page in pdf.pages:
        source = normalize(source_text(page))
        note = normalize(note_text(pages[page.page_number]))
        print(f'{page.page_number}: {len(source)} / {len(note)}')
        diffs = SequenceMatcher(None, source, note, autojunk=False)
        for op, start, end, other_start, other_end in diffs.get_opcodes():
            if op != 'equal':
                context = ' '.join(source[max(0, start - 3):end + 3])
                actual = ' '.join(note[other_start:other_end])
                print(f'  {op} {source[start:end]} -> {actual!r} ({context})')
