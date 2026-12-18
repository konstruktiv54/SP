"""Подстановка ссылок на страницы PDF в шаблон: {P12} -> [Страница 12 исходного PDF](...#page=12), {PDF} -> URL файла.

Запуск: python -X utf8 -I sub_pagelinks.py <шаблон> <результат.md> [<путь к PDF>]
Без третьего аргумента — PDF СП 28 («Кодекс»), как раньше.
"""
import sys, re, urllib.parse

PDF = 'file:///D:/_%D0%91%D0%B8%D0%B1%D0%BB%D0%B8%D0%BE%D1%82%D0%B5%D0%BA%D0%B0/%D0%A1%D0%9D%D0%B8%D0%9F/%D0%A1%D0%9F%2028.13330.2017-Zashchita-stroitelnykh-konstruktsiy-ot-korrozii-_s-Izmeneniyami-_-1_4_.pdf'
if len(sys.argv) > 3:
    PDF = 'file:///' + urllib.parse.quote(sys.argv[3].replace('\\', '/'), safe='/:')
t = open(sys.argv[1], encoding='utf-8').read()
t = re.sub(r'\{P(\d+)\}', lambda m: f'[Страница {m.group(1)} исходного PDF]({PDF}#page={m.group(1)})', t).replace('{PDF}', PDF)
open(sys.argv[2], 'w', encoding='utf-8', newline='\n').write(t)
