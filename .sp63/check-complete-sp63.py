from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit

vault = Path(sys.argv[1])
images = Path(sys.argv[2]) if len(sys.argv) > 2 else vault
local = Path('.sp63')
pdf = Path(r'D:\_Библиотека\СНиП\СП 63.pdf')
notes = sorted(vault.glob('СП 63 стр. *.md'))
assert len(notes) == 16, len(notes)
pages, pictures = [], set()
documents = {path.name: path.read_text(encoding='utf-8-sig') for path in notes}
toc = 'СП 63 — оглавление.md'
documents[toc] = (vault / toc).read_text(encoding='utf-8-sig')
links = 0
for name, text in documents.items():
    for label, url in re.findall(r'\[([^\[\]\n]+)\]\(([^)\n]+)\)', text):
        target = urlsplit(url)
        if target.scheme == 'file':
            path = Path(unquote(target.path.removeprefix('/')))
            assert path.is_file(), (name, url)
            if target.fragment.startswith('page='):
                number = int(target.fragment[5:])
                assert 1 <= number <= 152 and path.samefile(pdf), (name, url)
                marker = re.fullmatch(r'Страница (\d+) исходного PDF', label)
                if marker:
                    assert number == int(marker[1]), (name, label)
                    pages.append(number)
        elif not target.scheme:
            relative = unquote(target.path)
            if relative.startswith('images/'):
                image = images / relative
                if len(sys.argv) > 2 and relative == 'images/Рисунок Л.1.png':
                    image = local / relative
                assert image.is_file(), (name, relative)
                pictures.add(relative)
            elif relative.lower().endswith('.md') or not relative:
                destination = documents[relative or name]
                if target.fragment:
                    heading = unquote(target.fragment)
                    assert heading in re.findall(r'(?m)^#{1,6} (.+)$', destination), (name, relative, heading)
        links += 1
assert pages == list(range(1, 153)), pages
assert not list(images.glob('*.pdf'))
print(f'{len(notes)} заметок, {len(pages)} страниц, {len(pictures)} PNG, {links} ссылок Markdown')
