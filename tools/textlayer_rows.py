"""Строки числовой таблицы из текстового слоя страницы (page-NNN.txt от qwen_draft.ps1) в Markdown.

Строка таблицы = подпись (слова) + N чисел с десятичной запятой (возможен минус).
Запуск: python -X utf8 -I tools/textlayer_rows.py <page-NNN.txt> <N чисел> [> rows.md]
Пример (табл. Г.1 СП 20, 6 столбцов чисел): ... page-079.txt 6
Результат — строки `| подпись | x | x | ... |` без шапки; сравнить с черновиком Qwen и сверить с растром.
"""
import re
import sys

path, n = sys.argv[1], int(sys.argv[2])
num = r'(-?\d+(?:,\d+)?)'
pat = re.compile(r'^\s*(\S.*?)\s{2,}' + r'\s+'.join([num] * n) + r'\s*$')
rows = 0
for line in open(path, encoding='utf-8'):
    m = pat.match(line)
    if m:
        print('| ' + ' | '.join(m.groups()) + ' |')
        rows += 1
print(f'строк: {rows}', file=sys.stderr)
