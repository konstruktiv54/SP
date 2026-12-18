"""ГОСТ Р 54157-2010 (трубы круглые, квадратные, прямоугольные) -> три Markdown-файла в хранилище.
Числа — SCAD RUSSIAN.PRF (DIAM5415, OKV54157, ORECT541); расходящиеся с расчётом по геометрии заменяются расчётными;
i — расчётные (в SCAD нет). Проверка размеров, A, m — каталог Tekla 2026 (GOST), профили ГОСТ 32931-2015 (замена 54157; 54157 в Tekla нет).
python -X utf8 gen_54157.py <папка Сортамент>"""
import sys, os, re, struct, subprocess, datetime
from scad_prf import read_table
from tekla_profdb import load
from geom_tube import props_round, props_rect
PRF = r'C:/Program Files/SCAD Soft/64/RUSSIAN.PRF'
out = sys.argv[1]; os.makedirs(os.path.join(out, 'images'), exist_ok=True)
today = datetime.date.today().isoformat()

def ndec(x):
    """Сколько знаков было в числе SCAD до записи во float32."""
    f = struct.unpack('<f', struct.pack('<f', x))[0]
    for nd in range(4):
        if struct.unpack('<f', struct.pack('<f', round(x, nd)))[0] == f: return nd
    return 3
def num(x, nd):
    return f'{round(x, nd):.{nd}f}'.rstrip('0').rstrip('.').replace('.', ',') if nd else f'{round(x):d}'
def dim(x):
    return f'{x:g}'.replace('.', ',')
def bad(t, c):
    return abs(t - c) > max(0.6*10**-ndec(t), 0.006*abs(c))

TYPES = [
    dict(key='DIAM5415', file='круглые', tab='Р 54157 круглые', prof='труба круглая', img='Труба круглая.png',
         dims=['D', 's'], keys=['A', 'I', 'W', 'i', 'm'], scad={'A': 'A', 'I': 'Iy=Iz', 'W': 'Wy=Wz', 'm': 'P'},
         tek=(r'O[\d.]+X[\d.]+_32931_2015', {'D': 588, 's': 486}), tname=lambda d: f'O{d[0]:.1f}X{d[1]:.1f}_32931_2015',
         calc=lambda r: props_round(r['D'], r['s']),
         legend='$W=2I/D$; $i=\\sqrt{I/A}$ — расчётный (в SCAD нет); $m$ — при 7,85 г/см³.'),
    dict(key='OKV54157', file='квадратные', tab='Р 54157 квадратные', prof='труба квадратная', img='Труба квадратная.png',
         dims=['b', 's', 'R'], keys=['A', 'I', 'W', 'i', 'm'], scad={'A': 'A', 'I': 'Iy=Iz', 'W': 'Wy=Wz', 'm': 'P'},
         tek=(r'PK[\d.]+X[\d.]+_32931_2015', {'b': 2, 's': 486, 'R': 651}), tname=lambda d: f'PK{d[0]:g}X{d[1]:.1f}_32931_2015',
         calc=lambda r: (lambda p: dict(A=p['A'], I=p['Ix'], W=p['Wx'], i=p['ix'], m=p['m']))(props_rect(r['b'], r['b'], r['s'], r['R'])),
         legend='$R$ — наружный радиус закругления, внутренний $r=R-s$; $W=2I/b$; $i=\\sqrt{I/A}$ — расчётный (в SCAD нет); $m$ — при 7,85 г/см³.'),
    dict(key='ORECT541', file='прямоугольные', tab='Р 54157 прямоугольные', prof='труба прямоугольная', img='Труба прямоугольная.png',
         dims=['h', 'b', 's', 'R'], keys=['A', 'Ix', 'Wx', 'ix', 'Iy', 'Wy', 'iy', 'm'],
         scad={'A': 'A', 'Ix': 'Iy', 'Wx': 'Wy', 'Iy': 'Iz', 'Wy': 'Wz', 'm': 'P'},
         tek=(r'PP[\d.]+X[\d.]+X[\d.]+_32931_2015', {'h': 2, 'b': 3, 's': 486, 'R': 651}),
         tname=lambda d: f'PP{d[0]:g}X{d[1]:g}X{d[2]:.1f}_32931_2015',
         calc=lambda r: props_rect(r['h'], r['b'], r['s'], r['R']),
         legend='Ось $x$ параллельна стороне $b$ ($I_x$ — наибольший); $R$ — наружный радиус закругления, внутренний $r=R-s$; '
                '$W_x=2I_x/h$, $W_y=2I_y/b$; $i$ — расчётные (в SCAD нет); $m$ — при 7,85 г/см³. Оси SCAD $y$, $z$ = $x$, $y$.'),
]

for ty in TYPES:
    cols, _, rows, _ = read_table(PRF, ty['key'])
    cols = [c.lstrip('+') for c in cols]
    T = load(ty['tek'][0])
    H = 'Профиль | ' + ' | '.join(ty['dims'] + ty['keys'])
    body, fixed, tekla, notek = [], [], [], []
    for n, v in rows:
        r = dict(zip(cols, v))
        nd = [float(x) for x in re.findall(r'[\d.]+', n)]
        fx = []
        for k, x in zip(ty['dims'], nd):          # размер из обозначения главнее поля SCAD
            if abs(r[k] - x) > 1e-3:
                fx.append(f'{k} {dim(round(r[k], 2))} → {dim(x)} (по обозначению)'); r[k] = x
        nm = 'x'.join(dim(x) for x in nd)
        c = ty['calc'](r)
        cells = {}
        for k in ty['keys']:
            if k not in ty['scad']:
                cells[k] = num(c[k], 2); continue
            t = r[ty['scad'][k]]; d = ndec(t)
            cells[k] = num(t, d)
            if bad(t, c[k]):
                cells[k] = num(c[k], max(2, d))
                fx.append(f'{k} {num(t, d)} → {cells[k]} ({100*(t - c[k])/c[k]:+.1f} %)'.replace('.', ','))
        if fx: fixed.append(f'- {nm}: ' + '; '.join(fx))
        body.append('| ' + ' | '.join([nm] + [dim(round(r[k], 2)) for k in ty['dims']] + [cells[k] for k in ty['keys']]) + ' |')
        p = T.get(ty['tname'](nd))
        if p is None: notek.append(nm); continue
        fin = lambda k: float(cells[k].replace(',', '.'))
        chk = [(k, r[k], p.get(code)) for k, code in ty['tek'][1].items()]
        chk += [('A', fin('A'), p[7]/100 if 7 in p else None), ('m', fin('m'), p.get(9))]
        for k, a, tv in chk:
            if tv is None: tekla.append(f'{nm} {k} не задано'); continue
            if abs(a - tv) > max(0.006, 0.006*abs(tv)): tekla.append(f'{nm} {k} {dim(round(tv, 3))}')
    nfix = len(fixed)
    md = f'''---
обозначение: "ГОСТ Р 54157-2010"
вкладка: "{ty['tab']}"
название: "Трубы стальные профильные для металлоконструкций. Сортамент ({ty['file']})"
тип: сортамент
профиль: "{ty['prof']}"
источник: "SCAD RUSSIAN.PRF ({ty['key']}); значения, расходящиеся с расчётом по геометрии, заменяются расчётными; i — расчётные; текст ГОСТ не использовался; ГОСТ Р 54157-2010 заменён ГОСТ 32931-2015 — сделан 54157 (решение пользователя 17.12.2026)"
проверка: "Claude, {today}: пересчёт по номинальной геометрии ({', '.join(ty['dims'])}); {', '.join(ty['tek'][1])}, A, m — каталог Tekla 2026 (GOST), профили ГОСТ 32931-2015"
единицы: "{', '.join(ty['dims'])} — мм; A — см²; I — см⁴; W — см³; i — см; m — кг/м"
столбцы: "{H}"
профилей: {len(body)}
---

# ГОСТ Р 54157-2010. Трубы стальные профильные для металлоконструкций. Сортамент ({ty['file']})

![{ty['prof'].capitalize()}](images/{ty['img'].replace(' ', '%20')})

{ty['legend']}

## Таблица 1

| {H} |
|{'---|' * (len(ty['dims']) + len(ty['keys']) + 1)}
''' + '\n'.join(body) + f'''

## Исправлено по расчёту

''' + ('\n'.join(fixed) or 'Нет: все значения SCAD совпадают с расчётом (допуск — 0,6 последнего знака или 0,6 %).') + f'''

Tekla (ГОСТ 32931-2015) иначе, чем в таблице 1: {', '.join(tekla) or 'нет'}. Нет в Tekla: {', '.join(notek) or 'все есть'}.
'''
    pth = os.path.join(out, f'ГОСТ Р 54157-2010 {ty["file"]}.md')
    open(pth, 'w', encoding='utf-8', newline='\n').write(md)
    print(pth, len(body), 'исправлено профилей', nfix, 'tekla', len(tekla), 'нет в tekla', len(notek))
subprocess.run([sys.executable, '-X', 'utf8', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sketch_tube.py'),
                os.path.join(out, 'images')], check=True)
