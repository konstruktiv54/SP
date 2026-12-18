from pathlib import Path
import re
import sys


WORK = Path('.sp63')
SCRATCH = Path(sys.argv[1])


def replace_once(text, old, new):
    assert text.count(old) == 1, (old, text.count(old))
    return text.replace(old, new)


def insert_figure(text, before, after, label, title, parts=(), legend=()):
    start = text.index(before) + len(before)
    end = text.index(after, start)
    labels = [f'{label} {part}' for part in parts] if parts else [label]
    links = []
    for sublabel in labels:
        name = f'Рисунок {sublabel}'
        links.append(f'![{name}](images/{name.replace(" ", "%20")}.png)')
    content = '\n\n'.join(links + list(legend) + [f'**Рисунок {label}** – {title}'])
    return text[:start] + '\n\n' + content + '\n\n' + text[end:]


def prepare(page, text):
    text = text.strip()
    # Dash glyphs checked against the source. Keep list markers and word hyphens.
    text = text.replace(' - ', ' – ')
    text = re.sub(r'^\$\$\n([^\n]+)\n\$\$$', r'$$\1$$', text, flags=re.M)
    if page == 111:
        for old, new in (
            (r'0,5 $h_0$', r'$0{,}5h_0$'),
            (r'0,75 $h_0$', r'$0{,}75h_0$'),
            (r'15 $d$', r'$15d$'),
            (r'10 $d$', r'$10d$'),
            (r'1/3$h_0$', r'$1/3h_0$'),
            (r'1,5$h_0$', r'$1{,}5h_0$'),
        ):
            text = replace_once(text, old, new)
    if page == 112:
        text = replace_once(text, r'1/2$h_0$', r'$1/2h_0$')
        text = replace_once(text, '5-10 см', '5–10 см')
    if page == 113:
        text = replace_once(text, '$B_p1500$', 'Вр1500')
        text = replace_once(text, '$B_p$', r'В$_{\text{р}}$')
    if page == 114:
        text = re.sub(r'(15|10|5)\$d_s\$', r'$\1d_s$', text)
        text = replace_once(text, r'0,3$l_{0,an}$', r'$0{,}3l_{0,an}$')
        text = replace_once(text, '8.1.31-8.1.35', '8.1.31–8.1.35')
    if page == 115:
        text = re.sub(r'([42]) \$d_s\$', r'$\1d_s$', text)
        text = replace_once(text, r'1,3 $l_l$', r'$1{,}3l_l$')
        text = re.sub(
            r'(?<!\n)\n(?=б\)|\*\*10\.3\.30|На соединения|Длина перепуска|В качестве одного|Допускается увеличивать)',
            '\n\n', text,
        )
        text = replace_once(text, 'соединения:\n- со сваркой', 'соединения:\n\n- со сваркой')
        text = replace_once(text, 'следующие условия:\n-', 'следующие условия:\n\n-')
    if page == 116:
        assert text.count(r'd_{оп}') == 5
        text = text.replace(r'd_{оп}', r'd_{\text{оп}}')
        for heading in ('гладких стержней', 'стержней периодического профиля'):
            expr = rf'(- для {heading})\n\n(\$d_.*)\n\n(\$d_.*)'
            text, count = re.subn(expr, r'\1  \n  \2  \n  \3', text)
            assert count == 1, heading
    if page == 117:
        for part in ('а', 'б', 'в–г'):
            text = replace_once(text, f'(рисунок 10.1, {part})', f'(рисунок 10.1, *{part}*)')
        text = insert_figure(
            text, 'горизонтальных стержней.', '**10.4.6**', '10.1',
            'Анкеровка с помощью П-образных деталей', 'абвг',
            ('*а* – торцевой участок плиты, *б* – торцевой участок стены, '
             '*в* – Т-образный стык, *г* – угловой стык',),
        )
    if page == 118:
        text = insert_figure(
            text, 'арматуры балки.', '**10.4.12**', '10.2',
            'Узлы сопряжения балок с колоннами', 'аб',
            ('*а* – при расположении растянутой зоны у верхней грани балки,',
             '*б* – при расположении растянутой зоны у нижней грани балки'),
        )
    if page == 119:
        text = insert_figure(
            text, 'сечений.', '**10.4.13**', '10.3',
            'Размещение опорной арматуры в зоне пересечения двух балок',
        )
    return text


for source in sorted(SCRATCH.glob('page-???.md')):
    page = int(source.stem.split('-')[1])
    content = prepare(page, source.read_text(encoding='utf-8-sig'))
    (WORK / f'verified-page-{page}.md').write_text(content + '\n', encoding='utf-8')
