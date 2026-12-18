from pathlib import Path
import re
import sys

from PIL import Image, ImageChops

WORK = Path('.sp63')
PDF = Path(r'D:\_Библиотека\СНиП\СП 63.pdf')
SCRATCH = Path(sys.argv[1])
HEADINGS = {
    'В': 'Расчет конструктивных систем', 'Г': 'Диаграммы деформирования бетона',
    'Д': 'Расчет колонн круглого и кольцевого сечений', 'Е': 'Расчет бетонных шпонок',
}
FIGURES = {
    131: ('Б.1', 'Схема усилий, действующих на закладную деталь'),
    137: ('Г.1', 'Криволинейные диаграммы деформирования бетона'),
    138: ('Д.1', 'Схема, принимаемая при расчете кольцевого сечения сжатого элемента'),
    139: ('Д.2', 'Схема, принимаемая при расчете круглого сечения внецентренно сжатого элемента'),
    140: ('Е.1', 'Схема для расчета шпонок, передающих сдвигающие усилия от сборного элемента монолитному бетону'),
}


def figure(page):
    number, title = FIGURES[page]
    legend = '\n\n*1* – сборный элемент; *2* – монолитный бетон' if page == 140 else ''
    return f'![Рисунок {number}](images/Рисунок%20{number}.png){legend}\n\n**Рисунок {number}** – {title}'


def tagged(text, tag, formula):
    blocks = list(re.finditer(r'\$\$[\s\S]*?\$\$', text))
    matches = [m for m in blocks if rf'\tag{{{tag}}}' in m[0]]
    assert len(matches) == 1, (tag, len(matches))
    match = matches[0]
    return text[:match.start()] + f'$$' + formula + rf'\tag{{{tag}}}' + '$$' + text[match.end():]


def prepare(page, text):
    text = re.sub(r'\$\$[\s\S]*?\$\$|\$[^$\n]*\$| - ',
                  lambda m: ' – ' if m[0] == ' - ' else m[0], text.strip())
    text = re.sub(r'(?m)^(?:#+ |\*\*)?([БВГДЕBE]\.\d+)(?:\*\*)?[ \t]+(.+)$',
                  lambda m: f'**{m[1].translate(str.maketrans("BE", "ВЕ"))}** {m[2]}', text)
    for appendix, title in HEADINGS.items():
        letter = {'В': '[ВB]', 'Е': '[ЕE]'}.get(appendix, appendix)
        text = re.sub(rf'(?m)^(?:#+ |\*\*)?Приложение {letter}(?:\*\*)?(?:[. –—:-]* {title})?$',
                      lambda m: f'## Приложение {appendix}' + (f'\n\n**{title}**' if title in m[0] else ''), text)
        text = re.sub(rf'(?m)^(?:#+ |\*\*)?{title}\*{{0,2}}$', f'**{title}**', text)
    text = re.sub(r'(?m)^\$\$\n([^\n]+)\n\$\$$', r'$$\1$$', text)
    if page == 131:
        end = r"принимают $N'_{an} = N$."
        assert end in text
        text = text.replace(end, end + '\n\n> Примечание к сверке: в условии оригинал печатает '
                            r"$N_{an}$, в равенстве $N'_{an} = N$ справа стоит $N$ без индекса.")
    if page == 136:
        text = tagged(text, 'Г.1', r'\begin{aligned}\varepsilon_m &= \sigma_m /\left(E_m \nu_m\right),\\ '
                      r'd\varepsilon_m &= d\sigma_m /\left(E_m \nu_m^k\right)\end{aligned}')
    if page == 137:
        text = tagged(text, 'Г.9', r'\begin{aligned}\hat{\sigma}_{bt} &= R_{bt,ser}\tilde{\gamma}_{btq}; '
                      r'\quad\sigma_{bt,el}=0;\quad\eta=\sigma_{bt}/\hat{\sigma}_{bt}\\ '
                      r'\hat{\nu}_{bt} &= \left(0{,}6+0{,}15 R_{btn}/R_{0tn}\right)/\tilde{\gamma}_{btq}\end{aligned}')
        text = text.replace('h_э', r'h_{\text{э}}')
        text = text.replace('Абсцисса вершины', 'Абцисса вершины')
        text = text.replace(r'\tag{Г.8}$$', r'\tag{Г.8}$$' + '\n\n> Примечание к сверке: '
                            'перед формулой (Г.8) в оригинале напечатано «Абцисса».')
    if page == 138:
        text = tagged(text, 'Д.3', r'M\le\left(R_b A r_m+R_{sc}A_{s,tot}r_s\right)'
                      r'\frac{\sin\pi\xi_{sir1}}{\pi}+0{,}295R_sA_{s,tot}r_s')
        text = re.sub(r'где\n\n\$\$(\\xi_\{cir1\}[^\n]+)\$\$', r'где $\1$;', text)
        text = re.sub(r'(площадь сечения всей продольной арматуры)\n\$\$(r_m[^\n]+)\$\$', r'\1;\n\n$\2$;', text)
        index_note = (r'> Примечание к сверке: в формуле (Д.3) напечатано $\xi_{sir1}$. '
                      r'Следующее пояснение определяет $\xi_{cir1}$.')
    if page == 139:
        text = tagged(text, 'Д.6', r'M\le\frac{2}{3}R_bAr\frac{\sin^3\pi\xi_{sir}}{\pi}'
                      r'+R_sA_{s,tot}\left(\frac{\sin\pi\xi_{sir}}{\pi}+\phi\right)r_s')
        index_note = (r'> Примечание к сверке: в формуле (Д.6) напечатано $\xi_{sir}$. '
                      r'В пояснении и формулах (Д.8), (Д.9) используется $\xi_{cir}$.')
    if page in FIGURES:
        markers = list(re.finditer(r'(?m)^\[РИСУНОК[^\n]*\]$', text))
        if markers:
            assert len(markers) == 1, (page, markers)
            match = markers[0]
            if page == 140:
                end = '(рисунок Е.1).'
                assert text.count(end) == 1, page
                text = text[:text.index(end) + len(end)] + '\n\n' + figure(page)
            elif page in (138, 139):
                text = text[:match.start()].rstrip() + '\n\n' + figure(page)
            else:
                text = text[:match.start()] + figure(page) + text[match.end():]
    if page in (138, 139):
        text += '\n\n' + index_note
    return text


sections = []
for page in range(131, 141):
    source = SCRATCH / f'page-{page}.md'
    if source.is_file():
        body = prepare(page, source.read_text(encoding='utf-8-sig'))
        (WORK / f'verified-page-{page}.md').write_text(body + '\n', encoding='utf-8')
        sections.extend([f'[Страница {page} исходного PDF]({PDF.as_uri()}#page={page})', body])
if len(sections) == 20:
    header = '''---
обозначение: "СП 63.13330.2018"
редакция: "Официальное издание 2018 г. по исходному PDF"
первая_страница_pdf: 131
последняя_страница_pdf: 140
сверка: "Codex, 2026-12-03, стр. 131–140 (черновик qwen3.8-max, сверка по растру)"
аудит: "не выполнен"
---'''
    note = '\n\n'.join([header] + sections) + '\n'
    expected = [f'{letter}.{i}' for letter, start, end in [('Б',2,4),('В',1,27),('Г',1,2),('Д',1,2),('Е',1,1)] for i in range(start,end+1)]
    assert re.findall(r'(?m)^\*\*([БВГДЕ]\.\d+)\*\* ', note) == expected
    tags = [f'{letter}.{i}' for letter, start, end in [('Б',7,8),('Г',1,10),('Д',1,9),('Е',1,3)] for i in range(start,end+1)]
    assert re.findall(r'\\tag\{([^}]+)\}', note) == tags
    assert re.findall(r'(?m)^## Приложение (.)$', note) == list(HEADINGS)
    assert re.findall(r'(?m)^\*\*Рисунок ([БГДЕ]\.\d+)\*\*', note) == [n for n,_ in FIGURES.values()]
    assert not re.search(r'РИСУНОК|ФОРМУЛА|\ufffd|[\x00-\x09\x0b-\x1f]', note)
    for name, _ in FIGURES.values():
        with Image.open(WORK / 'images' / f'Рисунок {name}.png') as png:
            assert png.format == 'PNG' and all(abs(axis-300) < 0.1 for axis in png.info['dpi'])
            x0,y0,x1,y1 = ImageChops.invert(png.convert('L')).point(lambda v: 255 if v>50 else 0).getbbox()
            assert min(x0,y0,png.width-x1,png.height-y1) >= 5, name
    (WORK / 'СП 63 стр. 131–140.md').write_text(note, encoding='utf-8', newline='\n')
