from pathlib import Path
import re

from PIL import Image, ImageChops

work = Path('.sp63')
text = (work / 'draft-151-152.md').read_text(encoding='utf-8-sig')
text = text.replace('не выполнена — черновик deepseek-v4.1-flash',
                    'Codex, 2026-12-03, стр. 151–152 (черновик deepseek-v4.1-flash, сверка по растру)')
text = re.sub(r'(?m)^# СП 63[^\n]+\n', '', text)
text = re.sub(r'(?m)^\$\$\n([^\n]+)\n\$\$$', r'$$\1$$', text)
text = re.sub(r'(?m)^\[РИСУНОК[^\n]+\]\n\n', '', text)
figure = '''![Рисунок Л.1](images/Рисунок%20Л.1.png)

*1* – с промежутками; *2* – без промежутков

**Рисунок Л.1** – Опрессованный стык построечного изготовления, произведенный на мобильном оборудовании многократным поперечным деформированием соединительной муфты'''
text = text.replace('**Л.3.5**', figure + '\n\n**Л.3.5**')
text = text.replace('**Л.7** (продолжение) ', '')
text = text.replace('$а$', r'$\text{а}$')
text = text.replace('d_н', r'd_{\text{Н}}')
text = text.replace('d_{вн,м}', r'd_{\text{ВН, М}}')
text = text.replace(r'$d_M^{\pm2}$', r'$d_{\text{М}}^{\pm2}$')
text = text.replace(r'$d_{\text{ВН, М}}$ - $d_{MAX,S}$', r'$d_{\text{ВН, М}}-d_{MAX,S}$')
text = re.sub(r'\$\$[\s\S]*?\$\$|\$[^$\n]*\$| - ',
              lambda m: ' – ' if m[0] == ' - ' else m[0], text)
text = text.replace('**Таблица Л.1**\n\n', '**Таблица Л.1**\n\nГеометрические размеры соединительных муфт:\n\n')
text = text.replace('Геометрические размеры соединительных муфт: ', '')
text = text.replace('| длина $l_0$', '| Длина $l_0$').replace('| толщина стенки $t$', '| Толщина стенки $t$')
text = text.replace('| наружный диаметр', '| Наружный диаметр')
text = text.replace('независимо от диаметра арматуры.\n\n**Л.4**',
                    'независимо от диаметра арматуры.\n\n> Примечание к сверке: в п. Л.3.7 оригинал печатает «опрессованых».\n\n**Л.4**')

assert re.findall(r'(?m)^\[Страница (\d+) исходного PDF\]', text) == ['151', '152']
assert re.findall(r'\\tag\{([^}]+)\}', text) == ['Л.3', 'Л.4']
assert re.findall(r'(?m)^\*\*(Л\.\d+(?:\.\d+)?)\*\* ', text) == [
    'Л.3.5', 'Л.3.6', 'Л.3.7', 'Л.4', 'Л.5', 'Л.6', 'Л.7', 'Л.8', 'Л.9',
]
rows = [line.strip('|').split('|') for line in text.splitlines() if line.startswith('|')]
expected = list(zip([16,18,20,22,25,28,32,36,40]*2,
                    '4,5 5 5,5 6 8 9 10 11 12 6 6,5 7,5 8,5 10 11 12 13 14'.split(),
                    '28,5 32 35 39 43,5 49 55,5 62 69,5 32 36 40 45 48 56 63 68 75'.split()))
assert len(rows) == 20 and all(len(row) == 5 for row in rows)
for index, (row, values) in enumerate(zip(rows[2:], expected)):
    grade, diameter, length, wall, outer = (cell.strip() for cell in row)
    assert (int(diameter), wall, outer) == values
    assert grade == ('А400, А500' if index < 9 else 'А600')
    assert length == '$' + ('8' if index < 9 else '9') + r'd_{\text{Н}}$ при многократной опрессовке с промежутками'
with Image.open(work / 'images/Рисунок Л.1.png') as png:
    assert png.format == 'PNG' and all(abs(axis - 300) < 0.1 for axis in png.info['dpi'])
    left, top, right, bottom = ImageChops.invert(png.convert('L')).point(lambda v: 255 if v>50 else 0).getbbox()
    assert min(left, top, png.width-right, png.height-bottom) >= 5
assert not re.search(r'РИСУНОК|ФОРМУЛА|\ufffd|[\x00-\x09\x0b-\x1f]', text)
(work / 'СП 63 стр. 151–152.md').write_text(text, encoding='utf-8', newline='\n')
