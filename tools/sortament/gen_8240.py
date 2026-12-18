"""ГОСТ 8240-97 (швеллеры, серии У и П) -> Markdown в хранилище.
Числа — SCAD RUSSIAN.PRF (pu_ukl97, pu_typ97; оси SCAD y, z = x, y); расходящиеся с расчётом по геометрии заменяются расчётными;
сокращённый сортамент — SCAD RUSSHORT.PRF (там ГОСТ 8240-89: pu_uklon, pu_typep; номера и значения совпадают с -97).
python -X utf8 gen_8240.py <папка Сортамент>"""
import sys, os, subprocess, datetime
from scad_prf import read_table
from tekla_profdb import load
from geom_channel import props
SCAD = r'C:/Program Files/SCAD Soft/64/'
out = sys.argv[1]; os.makedirs(os.path.join(out, 'images'), exist_ok=True)
T = {n[1:-8]: p for n, p in load(r'U[\d.]+A?[PY]_8240_97').items()}

def num(x, nd=3):
    return f'{round(x, nd):.{nd}f}'.rstrip('0').rstrip('.').replace('.', ',')
def dec(x):
    s = f'{round(x, 3):.3f}'.rstrip('0').rstrip('.'); return 10**-(len(s.split('.')[1]) if '.' in s else 0)

KEYS = ['A', 'm', 'Ix', 'Wx', 'ix', 'Sx', 'Iy', 'Wy', 'iy', 'x0']
H = 'Профиль | сокр | h | b | s | t | R | r | ' + ' | '.join(KEYS)
body, fixed, tekla, notek, nshort = [], [], [], [], 0
for key, old, ser, tser, slope in (('pu_ukl97', 'pu_uklon', 'У', 'Y', 0.1), ('pu_typ97', 'pu_typep', 'П', 'P', 0.0)):
    short = {n.rstrip('П') for n, _ in read_table(SCAD + 'RUSSHORT.PRF', old)[2]}
    for n, v in read_table(SCAD + 'RUSSIAN.PRF', key)[2]:
        v = [round(x, 4) for x in v[:16]]
        h, b, s, t, R, r = v[:6]
        no = n[:-1]                                   # «16a»
        nm = no.replace('a', 'а').replace('.', ',') + ser   # «16аУ», «6,5У» — как в ГОСТ
        calc = props(h, b, s, t, R, r, slope)
        vals = dict(zip(KEYS, v[6:16])); cells = {k: num(x) for k, x in vals.items()}
        fx = []
        for k in KEYS:
            if abs(vals[k]-calc[k]) > max(0.6*dec(vals[k]), 0.006*abs(calc[k])):
                cells[k] = num(calc[k], 2)
                fx.append(f'{k} {num(vals[k])} → {cells[k]} ({100*(vals[k]-calc[k])/calc[k]:+.1f} %)'.replace('.', ','))
        if fx: fixed.append(f'- {nm}: ' + '; '.join(fx))
        sh = no in short; nshort += sh
        body.append('| ' + ' | '.join([nm, '+' if sh else ''] + [num(x) for x in v[:6]] + [cells[k] for k in KEYS]) + ' |')
        p = T.get(no.replace('a', 'A') + tser)
        if p is None: notek.append(nm); continue
        fin = lambda k: float(cells[k].replace(',', '.'))
        for k, a, c in [('h', h, p[2]), ('b', b, p[3]), ('s', s, p[4]), ('t', t, p[5]), ('R', R, p[6]), ('r', r, p[123]),
                        ('A', fin('A'), p[7]/100), ('m', fin('m'), p[9])]:
            if abs(a-c) > 0.006*max(1, abs(c)): tekla.append(f'{nm} {k} {num(c)}')

today = datetime.date.today().isoformat()
md = f'''---
обозначение: "ГОСТ 8240-97"
название: "Швеллеры стальные горячекатаные. Сортамент (серии У и П)"
тип: сортамент
профиль: "швеллер"
источник: "SCAD RUSSIAN.PRF (pu_ukl97, pu_typ97, оси SCAD y, z = x, y); значения, расходящиеся с расчётом по геометрии, заменяются расчётными; сокр — SCAD RUSSHORT.PRF «Сокращенный сортамент» (по ГОСТ 8240-89, номера совпадают); серии Э, Л, С не включены (решение пользователя 17.12.2026); текст ГОСТ не использовался"
проверка: "Claude, {today}: пересчёт по номинальной геометрии (h, b, s, t, R, r, уклон полок У — 10 %); h, b, s, t, R, r, A, m — каталог Tekla 2026 (GOST)"
единицы: "h, b, s, t, R, r — мм; A — см²; I — см⁴; W, S — см³; i, x0 — см; m — кг/м"
столбцы: "{H}"
профилей: {len(body)}
сокращённый: {nshort}
---

# ГОСТ 8240-97. Швеллеры стальные горячекатаные. Сортамент (серии У и П)

![Швеллеры](images/Швеллеры%20ГОСТ%208240-97.png)

У — с уклоном внутренних граней полок 10 %, $t$ — на расстоянии $(b-s)/2$ от края полки; П — с параллельными гранями полок.
$S_x$ — статический момент полусечения; $x_0$ — от оси $y$ до наружной грани стенки; $W_x=2I_x/h$, $W_y=I_y/(b-x_0)$; $m$ — при 7,85 г/см³. «сокр» — сокращённый сортамент.

## Таблица 1

| {H} |
|{'---|' * (len(KEYS) + 8)}
''' + '\n'.join(body) + f'''

## Исправлено по расчёту

''' + ('\n'.join(fixed) or 'Нет: все значения SCAD совпадают с расчётом (допуск — 0,6 последнего знака или 0,6 %).') + f'''

Tekla иначе, чем в таблице 1: {', '.join(tekla) or 'нет'}. Нет в Tekla: {', '.join(notek) or 'все есть'}.
Уклон полок в каталоге Tekla (параметр 177: от 0,04 у 5У до 0,1 у 40У) табличные значения не воспроизводит; SCAD и расчёт — 10 % у всех.
'''
p = os.path.join(out, 'ГОСТ 8240-97.md')
open(p, 'w', encoding='utf-8', newline='\n').write(md)
subprocess.run([sys.executable, '-X', 'utf8', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sketch_channel.py'),
                os.path.join(out, 'images', 'Швеллеры ГОСТ 8240-97.png')], check=True)
print(p, len(body), 'сокр', nshort, 'исправлено профилей', len(fixed))
