"""ГОСТ 8510-86 (уголки неравнополочные) -> Markdown в хранилище.
Числа — SCAD RUSSIAN.PRF (ci_uneq; оси SCAD y, z, v переименованы по ГОСТ в x, y, u); расходящиеся с расчётом по геометрии —
заменяются расчётными (решение пользователя 17.12.2026); сокращённый сортамент — SCAD RUSSHORT.PRF.
python -X utf8 gen_8510.py <папка Сортамент>"""
import sys, os, subprocess, datetime
from scad_prf import read_table
from tekla_profdb import load
from geom_angle import props_uneq
SCAD = r'C:/Program Files/SCAD Soft/64/'
out = sys.argv[1]; os.makedirs(os.path.join(out, 'images'), exist_ok=True)
_, _, rows, _ = read_table(SCAD + 'RUSSIAN.PRF', 'ci_uneq')
short = {n for n, _ in read_table(SCAD + 'RUSSHORT.PRF', 'ci_uneq')[2]}
T = {n[1:-8]: p for n, p in load(r'L\d[\dX.]*_8510_86').items()}

def num(x, nd=3):
    return f'{round(x, nd):.{nd}f}'.rstrip('0').rstrip('.').replace('.', ',')
def dec(x):
    s = f'{round(x, 3):.3f}'.rstrip('0').rstrip('.'); return 10**-(len(s.split('.')[1]) if '.' in s else 0)

KEYS = ['A', 'Ix', 'Wx', 'ix', 'Iy', 'Wy', 'iy', 'Iu', 'Wu', 'iu', 'x0', 'y0', 'Ixy', 'tga', 'm']
H = 'Профиль | сокр | B | b | t | R | r | ' + ' | '.join(KEYS)
body, fixed, tekla, notek = [], [], [], []
for n, v in rows:
    v = [round(x, 4) for x in v[:20]]
    B, b, t, R, r = v[:5]; nm = f'L{num(B)}x{num(b)}x{num(t)}'
    calc = props_uneq(B, b, t, R, r); calc['m'] = calc['A']*0.785
    vals = dict(zip(KEYS, v[5:20])); cells = {k: num(x) for k, x in vals.items()}
    fx = []
    for k in KEYS:
        if abs(vals[k]-calc[k]) > max(0.6*dec(vals[k]), 0.006*abs(calc[k])):
            cells[k] = num(calc[k], 3 if k == 'tga' else 2)
            fx.append(f'{k} {num(vals[k])} → {cells[k]} ({100*(vals[k]-calc[k])/calc[k]:+.1f} %)'.replace('.', ','))
    if fx: fixed.append(f'- {nm}: ' + '; '.join(fx))
    body.append('| ' + ' | '.join([nm, '+' if n in short else ''] + [num(x) for x in v[:5]] + [cells[k] for k in KEYS]) + ' |')
    p = T.get(f'{B:g}X{b:g}X{t:g}')
    if p is None: notek.append(nm); continue
    fin = lambda k: float(cells[k].replace(',', '.'))     # итоговое значение (после замены расчётным)
    for k, a, c in [('B', B, p[2]), ('b', b, p[3]), ('t', t, p[227]), ('R', R, p[6]), ('r', r, p[123]), ('A', fin('A'), p[7]/100), ('m', fin('m'), p[9])]:
        if abs(a-c) > 0.006*max(1, abs(c)): tekla.append(f'{nm} {k} {num(c)}')

today = datetime.date.today().isoformat()
md = f'''---
обозначение: "ГОСТ 8510-86"
название: "Уголки стальные горячекатаные неравнополочные. Сортамент"
тип: сортамент
профиль: "уголок неравнополочный"
источник: "SCAD RUSSIAN.PRF (ci_uneq, оси SCAD y, z, v = x, y, u); значения, расходящиеся с расчётом по геометрии, заменены расчётными; сокр — SCAD RUSSHORT.PRF «Сокращенный сортамент»; текст ГОСТ не использовался"
проверка: "Claude, {today}: пересчёт по номинальной геометрии (B, b, t, R, r); B, b, t, R, r, A, m — каталог Tekla 2026 (GOST)"
единицы: "B, b, t, R, r — мм; A — см²; I, Ixy — см⁴; W — см³; i, x0, y0 — см; m — кг/м"
столбцы: "{H}"
профилей: {len(rows)}
сокращённый: {len(short)}
---

# ГОСТ 8510-86. Уголки стальные горячекатаные неравнополочные. Сортамент

![Уголок неравнополочный](images/Уголок%20неравнополочный.png)

$B$, $b$ — большая и меньшая полки; ось $x$ параллельна меньшей полке; $u$ — ось минимального момента, $\\operatorname{{tg}}\\alpha$ — тангенс угла между осями $u$ и $y$;
$x_0$, $y_0$ — от центра тяжести до наружных граней полок $B$ и $b$; $I_{{xy}}$ — центробежный (модуль); $W_x=I_x/(B-y_0)$, $W_y=I_y/(b-x_0)$,
$W_u$ — по точке начала закругления конца меньшей полки (как в ГОСТ); $m$ — при 7,85 г/см³. «сокр» — сокращённый сортамент.

## Таблица 1

| {H} |
|{'---|' * (len(KEYS) + 7)}
''' + '\n'.join(body) + f'''

## Исправлено по расчёту

Значение SCAD → расчётное (допуск — 0,6 последнего знака или 0,6 %):

''' + '\n'.join(fixed) + f'''

Tekla иначе, чем в таблице 1: {', '.join(tekla) or 'нет'} (расчёт подтверждает таблицу 1). Нет в Tekla: {', '.join(notek) or 'все есть'}.
'''
p = os.path.join(out, 'ГОСТ 8510-86.md')
open(p, 'w', encoding='utf-8', newline='\n').write(md)
subprocess.run([sys.executable, '-X', 'utf8', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sketch_uneq.py'),
                os.path.join(out, 'images', 'Уголок неравнополочный.png')], check=True)
print(p, len(rows), 'сокр', len(short), 'исправлено профилей', len(fixed))
