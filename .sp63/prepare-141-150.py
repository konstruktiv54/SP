from pathlib import Path
import re
import sys

from PIL import Image, ImageChops

work = Path('.sp63')
pdf = Path(r'D:\_Библиотека\СНиП\СП 63.pdf')
scratch, resumed = map(Path, sys.argv[1:])
figures = {
    141: ('Ж.1', 'Расчетная схема для короткой консоли при действии поперечной силы'),
    142: ('Ж.2', 'Расчетная схема для короткой консоли при шарнирном опирании сборной балки, идущей вдоль вылета консоли'),
    148: ('К.1', 'Расположение стержней, стыкуемых внахлест и с помощью механических соединений'),
}


def prepare(page, text):
    text = re.sub(r'\$\$[\s\S]*?\$\$|\$[^$\n]*\$| - ',
                  lambda m: ' – ' if m[0] == ' - ' else m[0], text.strip())
    text = re.sub(r'(?m)^СП 63\.13330\.2018\s*\n', '', text).strip()
    text = re.sub(r'(?m)^\*\*Приложение ([ЖИКЛ])\*\*$', r'## Приложение \1', text)
    text = re.sub(r'(?m)^\$\$\n([^\n]+)\n\$\$$', r'$$\1$$', text)
    if page in figures:
        number, title = figures[page]
        text, count = re.subn(r'(?m)^\[РИСУНОК[^\n]*\]$',
                              f'![Рисунок {number}](images/Рисунок%20{number}.png)\n\n**Рисунок {number}** – {title}', text)
        assert count == 1, (page, count)
    if page == 141:
        text = text.replace(r'$5R_{bt}bh_0$', r'$5R_{th}bh_0$')
        text = re.sub(r'уравнения\n\n\$\$([^\n]+)\$\$', r'уравнения $\1$;', text)
        text = text.replace('![Рисунок Ж.1]', r'> Примечание к сверке: в конце абзаца оригинал печатает $R_{th}$. '
                            r'Выше в пояснении к условию (Ж.1) используется $R_{bt}$.' + '\n\n![Рисунок Ж.1]')
    if page == 143:
        text += ('\n\n> Примечание к сверке: оригинал обозначает расчетное сопротивление угловых швов '
                 r'как $R_f$. В соседней формуле и при указании 180 МПа напечатано $R_{wf}$.')
    if page == 144:
        text = text.replace('бетона c косвенным', 'бетона с косвенным')
        text = text.replace('расчетное сопротивление арматуры сеток косвенного армирования\n',
                            'расчетное сопротивление арматуры сеток косвенного армирования;\n\n')
    if page in (146, 147):
        text = text.replace('10-40 мм', '10–40 мм').replace('О б о з н а ч е н и я:', 'Обозначения:')
        text = re.sub(r'([A-Za-z])_([втр])(?=\$)', r'\1_{\2}', text)
        text = re.sub(r'_\{([втрм](?:,[втрм])?)\}', lambda m: '_{' + ','.join(r'\text{' + c + '}' for c in m[1].split(',')) + '}', text)
        text = text.replace(r'0,6$\sigma_{\text{т}}$', r'$0{,}6\sigma_{\text{т}}$')
        text = text.replace(r'0,6$\sigma_{0,2}$', r'$0{,}6\sigma_{0,2}$')
    if page == 147:
        text = '**Таблица К.1 (продолжение)** · [Начало на странице 146](' + pdf.as_uri() + '#page=146)\n\n' + text
        text = text.replace('не менее: длина $L$', 'не менее<br>Длина $L$')
        text = text.replace('не менее: наружный диаметр $D$', 'не менее<br>Наружный диаметр $D$')
        text = text.replace('*Требования к материалу и размерам соединительных муфт*', '***Требования к материалу и размерам соединительных муфт***')
    if page == 148:
        text = text.replace('1/4-1/5', '1/4–1/5')
        text = text.replace(r'\mu_s\le 3', r'\mu S\le 3')
        text = re.sub(r'(?m)^\*(Требования к .+)\*$', r'***\1***', text)
        text = text.replace('**К.5 Контроль качества**', '### К.5 Контроль качества')
        text += ('\n\n> Примечание к сверке: в п. К.4.8 оригинал печатает '
                 r'$\mu S$ с прописной $S$ на строке.')
    if page == 150:
        text = text.replace('2,5 $d_н$', r'$2{,}5d_{\text{Н}}$').replace('d_н', r'd_{\text{Н}}')
        text += '\n\n> Примечание к сверке: в пп. Л.1 и Л.3.3 оригинал печатает «опрессованых».'
    return text


parts = []
for page in range(141, 151):
    source = (scratch if page < 148 else resumed) / f'page-{page}.md'
    if source.is_file():
        body = prepare(page, source.read_text(encoding='utf-8-sig'))
        (work / f'verified-page-{page}.md').write_text(body + '\n', encoding='utf-8')
        parts.extend([f'[Страница {page} исходного PDF]({pdf.as_uri()}#page={page})', body])

if len(parts) == 20:
    header = '''---
обозначение: "СП 63.13330.2018"
редакция: "Официальное издание 2018 г. по исходному PDF"
первая_страница_pdf: 141
последняя_страница_pdf: 150
сверка: "Codex, 2026-12-03, стр. 141–150 (черновик deepseek-v4.1-flash, сверка по растру)"
аудит: "не выполнен"
---'''
    note = '\n\n'.join([header] + parts) + '\n'
    assert re.findall(r'(?m)^## Приложение (.)$', note) == list('ЖИКЛ')
    assert re.findall(r'(?m)^### (К\.\d) ', note) == [f'К.{i}' for i in range(1,6)]
    actual = re.findall(r'(?m)^\*\*([ЖИКЛ]\.\d+(?:\.\d+)?)\.?\*\* ', note)
    expected = ['Ж.1','Ж.2','И.1','И.2','И.3','И.4','К.1.1','К.1.2','К.2.1','К.3.1']
    expected += [f'К.4.{i}' for i in range(1,11)] + [f'К.5.{i}' for i in range(1,8)]
    expected += ['Л.1','Л.2','Л.3'] + [f'Л.3.{i}' for i in range(1,5)]
    assert actual == expected, actual
    assert re.findall(r'\\tag\{([^}]+)\}', note) == [f'{letter}.{i}' for letter, end in [('Ж',4),('И',13),('Л',2)] for i in range(1,end+1)]
    assert re.findall(r'(?m)^\*\*Таблица (К\.\d)\*\*$', note) == ['К.1','К.2','К.3']
    assert re.findall(r'(?m)^\*\*Рисунок (.+?)\*\*', note) == [n for n,_ in figures.values()]
    table_rows = [line for line in note.splitlines() if line.startswith('|')]
    assert [row.count('|') for row in table_rows] == [4]*3 + [5]*6 + [13]*4
    assert not re.search(r'РИСУНОК|ФОРМУЛА|\ufffd|[\x00-\x09\x0b-\x1f]', note)
    for label, _ in figures.values():
        with Image.open(work / 'images' / f'Рисунок {label}.png') as png:
            assert png.format == 'PNG' and all(abs(axis-300) < 0.1 for axis in png.info['dpi'])
            x0,y0,x1,y1 = ImageChops.invert(png.convert('L')).point(lambda v: 255 if v>50 else 0).getbbox()
            assert min(x0,y0,png.width-x1,png.height-y1) >= 5, label
    (work / 'СП 63 стр. 141–150.md').write_text(note, encoding='utf-8', newline='\n')
