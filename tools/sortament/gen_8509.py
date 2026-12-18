"""ГОСТ 8509-93 (уголки равнополочные) -> Markdown в хранилище.
Числа — SCAD RUSSIAN.PRF (ce_equal); расходящиеся с расчётом по геометрии — заменяются расчётными (решение пользователя 17.12.2026);
сокращённый сортамент — по SCAD RUSSHORT.PRF. python -X utf8 gen_8509.py <папка Сортамент>"""
import sys, os, math, subprocess, datetime
from scad_prf import read_table
from tekla_profdb import load
from geom_angle import props
SCAD = r'C:/Program Files/SCAD Soft/64/'
out = sys.argv[1]; os.makedirs(os.path.join(out, 'images'), exist_ok=True)
_, _, rows, _ = read_table(SCAD + 'RUSSIAN.PRF', 'ce_equal')
short = {n for n, _ in read_table(SCAD + 'RUSSHORT.PRF', 'ce_equal')[2]}
T = {n[1:-8].replace('X', 'x'): p for n, p in load(r'L\d[\dX.]*_8509_93').items()}

def num(x, nd=3):
    return f'{round(x, nd):.{nd}f}'.rstrip('0').rstrip('.').replace('.', ',')
def dec(x):
    s = f'{round(x, 3):.3f}'.rstrip('0').rstrip('.'); return 10**-(len(s.split('.')[1]) if '.' in s else 0)

KEYS = ['A', 'Ix', 'Wx', 'ix', 'Ix0', 'ix0', 'Iy0', 'Wy0', 'iy0', 'Ixy', 'z0', 'm']
H = 'Профиль | сокр | b | t | R | r | ' + ' | '.join(KEYS)
body, fixed, tekla, notek = [], [], [], []
for n, v in rows:
    v = [round(x, 3) for x in v[:16]]
    b, t, R, r = v[:4]; nm = f'L{num(b)}x{num(t)}'
    g = props(b, t, R, r)
    calc = dict(A=g['A'], Ix=g['Ix'], Wx=g['Ix']/(b/10-g['z0']), ix=math.sqrt(g['Ix']/g['A']), Ix0=g['Ix0'],
                ix0=math.sqrt(g['Ix0']/g['A']), Iy0=g['Iy0'], Wy0=g['Iy0']/(g['z0']*math.sqrt(2)),
                iy0=math.sqrt(g['Iy0']/g['A']), Ixy=g['Ixy'], z0=g['z0'], m=g['A']*0.785)
    vals = dict(zip(KEYS, v[4:16])); cells = {k: num(x) for k, x in vals.items()}
    fx = []
    for k in KEYS:
        if abs(vals[k]-calc[k]) > max(0.6*dec(vals[k]), 0.006*abs(calc[k])):
            cells[k] = num(calc[k], 2)
            fx.append(f'{k} {num(vals[k])} → {cells[k]} ({100*(vals[k]-calc[k])/calc[k]:+.1f} %)'.replace('.', ','))
    if fx: fixed.append(f'- {nm}: ' + '; '.join(fx))
    body.append('| ' + ' | '.join([nm, '+' if n in short else ''] + [num(x) for x in v[:4]] + [cells[k] for k in KEYS]) + ' |')
    key = f'{b:g}x{t:g}'
    if key not in T: notek.append(nm); continue
    p = T[key]
    for k, a, c in [('t', t, p[227]), ('R', R, p[6]), ('r', r, p[123]), ('A', v[4], p[7]/100), ('m', v[15], p[9])]:
        if abs(a-c) > 0.006*max(1, abs(c)): tekla.append(f'{nm} {k} {num(c)}')

today = datetime.date.today().isoformat()
md = f'''---
обозначение: "ГОСТ 8509-93"
название: "Уголки стальные горячекатаные равнополочные. Сортамент"
тип: сортамент
профиль: "уголок равнополочный"
источник: "SCAD RUSSIAN.PRF (ce_equal); значения, расходящиеся с расчётом по геометрии, заменены расчётными; сокр — SCAD RUSSHORT.PRF «Сокращенный сортамент»; текст ГОСТ не использовался"
проверка: "Claude, {today}: пересчёт по номинальной геометрии (b, t, R, r); b, t, R, r, A, m — каталог Tekla 2026 (GOST)"
единицы: "b, t, R, r — мм; A — см²; I, Ixy — см⁴; W — см³; i, z0 — см; m — кг/м"
столбцы: "{H}"
профилей: {len(rows)}
сокращённый: {len(short)}
---

# ГОСТ 8509-93. Уголки стальные горячекатаные равнополочные. Сортамент

![Уголок равнополочный](images/Уголок%20равнополочный.png)

$I_{{x0}}$, $i_{{x0}}$ — max; $I_{{y0}}$, $W_{{y0}}$, $i_{{y0}}$ — min; $I_{{xy}}$ — центробежный (модуль); $z_0$ — от центра тяжести до наружной грани;
$W_x=I_x/(b-z_0)$, $W_{{y0}}=I_{{y0}}/(z_0\\sqrt2)$; $m$ — при 7,85 г/см³. «сокр» — сокращённый сортамент.

## Таблица 1

| {H} |
|{'---|' * (len(KEYS) + 6)}
''' + '\n'.join(body) + f'''

## Исправлено по расчёту

Значение SCAD → расчётное (допуск — 0,6 последнего знака или 0,6 %):

''' + '\n'.join(fixed) + f'''

Tekla иначе: {', '.join(tekla)} (расчёт подтверждает SCAD). Нет в Tekla: {', '.join(notek)}.
'''
p = os.path.join(out, 'ГОСТ 8509-93.md')
open(p, 'w', encoding='utf-8', newline='\n').write(md)
subprocess.run([sys.executable, '-X', 'utf8', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sketch_angle.py'),
                os.path.join(out, 'images', 'Уголок равнополочный.png')], check=True)
print(p, len(rows), 'сокр', len(short), 'исправлено профилей', len(fixed))
