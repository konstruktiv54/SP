from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

from PIL import Image, ImageChops


WORK = Path('.sp63')
PDF = Path(r'D:\_Библиотека\СНиП\СП 63.pdf')
FIRST, LAST = 111, 120
NOTE = WORK / 'СП 63 стр. 111–120.md'
header = '''---
обозначение: "СП 63.13330.2018"
редакция: "Официальное издание 2018 г. по исходному PDF"
первая_страница_pdf: 111
последняя_страница_pdf: 120
сверка: "Codex, 2026-12-03, стр. 111–120 (черновик qwen3.8-max, сверка по растру)"
аудит: "не выполнен"
---'''
parts = [header]
for page in range(FIRST, LAST + 1):
    parts.append(f'[Страница {page} исходного PDF]({PDF.as_uri()}#page={page})')
    parts.append((WORK / f'verified-page-{page}.md').read_text(encoding='utf-8').strip())
text = '\n\n'.join(parts) + '\n'

numbers = re.findall(r'^\*\*(\d+\.\d+\.\d+)\*\*\s', text, flags=re.M)
expected = [f'10.3.{n}' for n in range(10, 34)] + [f'10.4.{n}' for n in range(1, 15)]
expected += [f'11.1.{n}' for n in range(1, 6)]
assert numbers == expected, numbers
assert re.findall(r'\\tag\{([^}]+)\}', text) == [f'10.{n}' for n in range(1, 6)]
assert re.findall(r'^\*\*Рисунок (10\.\d)\*\*', text, flags=re.M) == ['10.1', '10.2', '10.3']
assert re.findall(r'^## (.+)$', text, flags=re.M) == [
    '11 Требования к изготовлению, возведению и эксплуатации бетонных и железобетонных конструкций'
]
assert re.findall(r'^### (.+)$', text, flags=re.M) == [
    '10.4 Конструирование основных несущих железобетонных конструкций', '11.1 Бетон'
]
assert not re.search(r'РИСУНОК|ФОРМУЛА|\ufffd|[\x00-\x09\x0b-\x1f]', text)

links = re.findall(r'^\[Страница (\d+) исходного PDF\]\(([^\n]+)\)$', text, flags=re.M)
assert [int(number) for number, _ in links] == list(range(FIRST, LAST + 1))
for number, url in links:
    link = urlsplit(url)
    assert link.scheme == 'file' and not link.netloc
    assert link.fragment == f'page={number}'
    assert PDF.samefile(Path(unquote(link.path.removeprefix('/'))))

images = re.findall(r'!\[[^\n]*?\]\((images/[^\n]+?\.png)\)', text)
expected_images = [f'images/Рисунок {label}.png' for label in (
    '10.1 а', '10.1 б', '10.1 в', '10.1 г', '10.2 а', '10.2 б', '10.3'
)]
assert list(map(unquote, images)) == expected_images, images
for relative in expected_images:
    with Image.open(WORK / relative) as png:
        assert png.format == 'PNG' and all(abs(axis - 300) < 0.1 for axis in png.info['dpi'])
        grey = png.convert('L')
        ink = ImageChops.invert(grey).point(lambda pixel: 255 if pixel > 50 else 0)
        left, top, right, bottom = ink.getbbox()
        assert min(left, top, png.width - right, png.height - bottom) >= 5, relative

NOTE.write_text(text, encoding='utf-8', newline='\n')
print(f'{NOTE} | {len(links)} страниц, {len(numbers)} пунктов, 5 формул, {len(images)} PNG')
