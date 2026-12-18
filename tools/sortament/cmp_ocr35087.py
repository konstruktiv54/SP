"""Сравнение двух независимых распознаваний таблицы 1 ГОСТ 35087-2024 по ячейкам: python -X utf8 cmp_ocr35087.py <папка A> <папка B>"""
import sys
from chk35087 import ocr, COLS
A = {r['name']: r for r in ocr(sys.argv[1])}
B = {r['name']: r for r in ocr(sys.argv[2])}
print('A', len(A), 'B', len(B), 'нет в B', sorted(set(A) - set(B)), 'нет в A', sorted(set(B) - set(A)))
n = 0
for k, a in A.items():
    b = B.get(k)
    if not b: continue
    if len(b['cells']) != len(a['cells']):
        print(a['page'], k, 'полей', len(a['cells']), len(b['cells'])); continue
    d = [f'{c} {x}/{y}' for c, x, y in zip(COLS, a['cells'], b['cells']) if x != y]
    if d: n += 1; print(a['page'], k, '; '.join(d))
print('строк с расхождениями', n)
