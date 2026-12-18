import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

from PIL import Image

folder = Path(sys.argv[1])
staged = sys.argv[2:] == ['--staged']
vault = Path(r'D:\CloudDisk\Документы\ObsidianVault\Нормативы\СП 430.1325800.2018 (издание 2019)')
source = Path(r'D:\_Библиотека\СНиП\СП 430 Монолитные конструктивные системы.pdf')
assert source.stat().st_size == 933828
first = folder / 'СП 430 стр. 001–010.md'
note = folder / 'СП 430 стр. 011–020.md'
toc = folder / 'СП 430 — оглавление.md'
read = lambda file: file.read_text(encoding='utf-8')
blocks = re.split(r'^\[Страница (\d+) исходного PDF\]\([^#]+#page=(\d+)\)\n\n', read(note), flags=re.M)
assert blocks[1::3] == blocks[2::3] == list(map(str, range(11, 21)))
expected_items = [*(f'5.1.{n}' for n in range(8, 11)), *(f'5.2.{n}' for n in range(1, 17)),
                  *(f'6.1.{n}' for n in range(1, 4)), *(f'6.2.{n}' for n in range(1, 10))]
assert re.findall(r'^\*\*(\d+\.\d+\.\d+)\*\*', read(note), re.M) == expected_items
expected_figures = {11: '5.4 а–г', 12: '5.4 д–е', 13: '5.5', 14: '5.6 а–в', 15: '5.6 г–д', 16: '5.6 е', 18: '5.7'}
expected_captions = {12: '5.4', 13: '5.5', 16: '5.6', 18: '5.7'}
for page, body in zip(map(int, blocks[1::3]), blocks[3::3]):
    expected_image = expected_figures.get(page)
    image = re.findall(r'^!\[Рисунок (.+?)\]', body, re.M)
    assert image == ([expected_image] if expected_image else []), page
    expected_caption = expected_captions.get(page)
    caption = re.findall(r'^\*\*Рисунок (5\.\d+)\*\* — ', body, re.M)
    assert caption == ([expected_caption] if expected_caption else []), page
    assert all(c >= ' ' or c == '\n' for c in body) and not re.search(r'[\ufffd\u00ad]', body)

counts = {'pdf': 0, 'png': 0, 'md': 0}
for file in (first, note, toc):
    for link in re.findall(r'\]\(([^\n]+?)\)', read(file)):
        parts = urlsplit(link)
        location, anchor = unquote(parts.path), unquote(parts.fragment)
        if parts.scheme == 'file':
            assert Path(location.lstrip('/')).resolve(strict=True) == source.resolve(strict=True)
            assert not anchor or re.fullmatch(r'page=(?:[1-9]|1\d|20)', anchor)
            counts['pdf'] += 1
        elif location.endswith('.png'):
            target = (vault if staged and file == first else folder) / location
            with Image.open(target) as img:
                assert img.format == 'PNG' and all(round(x) == 300 for x in img.info['dpi'])
                img.verify()
            counts['png'] += 1
        else:
            target = folder / location if location else file
            assert target.is_file(), link
            if anchor:
                assert anchor in re.findall(r'^#{2,3} (.+)$', read(target), re.M), link
            counts['md'] += 1
assert counts['png'] == 10
for page, number in expected_captions.items():
    assert re.search(rf'^- .*Рисунок {re.escape(number)}\b.*#page={page}\)', read(toc), re.M), (page, number)
assert not list(folder.rglob('*.pdf'))
print(counts)
