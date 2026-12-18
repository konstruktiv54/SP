from pathlib import Path
import re
import sys

WORK = Path('.sp63')
PDF = Path(r'D:\_Библиотека\СНиП\СП 63.pdf')
SCRATCH = Path(sys.argv[1])
NUMBER = r'(?:11\.\d\.\d|12\.[34]\.\d|13\.[123]|Б\.1)'
SUBTITLE = r'(?:11\.[2-5]|12\.[1-4])'


def prepare(page, text):
    text = re.sub(r'\$\$[\s\S]*?\$\$|\$[^$\n]*\$| - ',
                  lambda m: ' – ' if m[0] == ' - ' else m[0], text.strip())
    if page <= 126:
        text = re.sub(rf'(?m)^(?:#+ |\*\*)?({SUBTITLE})(?:\*\*)?[ \t]+([^\n]+)$',
                      lambda m: f'### {m[1]} {m[2].strip("*")}', text)
    for appendix, title in [('А', 'Основные буквенные обозначения'), ('Б', 'Расчет закладных деталей')]:
        text = re.sub(rf'(?m)^#+ Приложение {appendix}[. –—:-]* {title}$',
                      f'## Приложение {appendix}\n\n**{title}**', text)
        text = re.sub(rf'(?m)^(?:#+ |\*\*)?Приложение [{appendix}{"A" if appendix == "А" else appendix}]\*{{0,2}}$',
                      f'## Приложение {appendix}', text)
        text = re.sub(rf'(?m)^(?:#+ |\*\*)?{title}\*{{0,2}}$', f'**{title}**', text)
    text = re.sub(rf'(?m)^(?:#+ |\*\*)?({NUMBER})(?:\*\*)? +(.+)$', r'**\1** \2', text)
    text = re.sub(r'(?m)^\$\$\n([^\n]+)\n\$\$$', r'$$\1$$', text)
    if page == 124:
        phrase = 'необходимость эксплуатационной нагрузки или полную непригодность конструкций.'
        assert text.count(phrase) == 1
        text = text.replace(phrase, phrase + '\n\n> Примечание к сверке: в п. 12.3.1 оригинал '
                            'печатает «необходимость эксплуатационной нагрузки». В п. 12.3.7 '
                            'говорится о снижении эксплуатационной нагрузки.')
    if page == 128:
        text = text.replace('сечения;\nширина ребра', 'сечения;\n\nширина ребра')
    if page == 130:
        text = text.replace('$Q_{an,j}$ – сдвигающее усилие', '$Q_{an,j}$ − – сдвигающее усилие')
        text = text.replace('(Б.1)-(Б.6)', '(Б.1)–(Б.6)')
        text += ('\n\n> Примечание к сверке: в пояснении к $n_{an}$ оригинал печатает '
                 '$Q_{an}$ без индекса $j$. В формуле (Б.3) напечатано $Q_{an,j}$.')
    return text


sections = []
for page in range(121, 131):
    source = SCRATCH / f'page-{page}.md'
    if source.is_file():
        body = prepare(page, source.read_text(encoding='utf-8-sig'))
        (WORK / f'verified-page-{page}.md').write_text(body + '\n', encoding='utf-8')
        sections.extend([f'[Страница {page} исходного PDF]({PDF.as_uri()}#page={page})', body])
if len(sections) == 20:
    header = '''---
обозначение: "СП 63.13330.2018"
редакция: "Официальное издание 2018 г. по исходному PDF"
первая_страница_pdf: 121
последняя_страница_pdf: 130
сверка: "Codex, 2026-12-03, стр. 121–130 (черновик qwen3.8-max, сверка по растру)"
аудит: "не выполнен"
---'''
    note = '\n\n'.join([header] + sections) + '\n'
    expected = [f'{part}.{i}' for part, end in [('11.2',9),('11.3',1),('11.4',6),('11.5',7),('12.3',7),('12.4',4)] for i in range(1,end+1)]
    assert re.findall(rf'(?m)^\*\*({NUMBER})\*\* ', note) == expected + ['13.1','13.2','13.3','Б.1']
    assert re.findall(r'\\tag\{([^}]+)\}', note) == [f'Б.{i}' for i in range(1,7)]
    assert re.findall(r'(?m)^### (\d+\.\d+) ', note) == [f'11.{i}' for i in range(2, 6)] + [f'12.{i}' for i in range(1, 5)]
    assert re.findall(r'(?m)^## (.+)$', note) == [
        '12 Требования к восстановлению и усилению железобетонных конструкций',
        '13 Расчет железобетонных конструкций на выносливость', 'Приложение А', 'Приложение Б',
    ]
    assert not re.search(r'РИСУНОК|ФОРМУЛА|\ufffd|[\x00-\x09\x0b-\x1f]', note)
    (WORK / 'СП 63 стр. 121–130.md').write_text(note, encoding='utf-8', newline='\n')
