"""ГОСТ 32931-2015 (трубы круглые, квадратные, прямоугольные) -> три Markdown-файла в хранилище.
Список профилей и размеры (в т. ч. R) — каталог Tekla 2026 (GOST, *_32931_2015).
Числа A, I, W, m — SCAD RUSSIAN.PRF (C_32931, S_32931, R_32931); строка SCAD ищется по полям размеров, не по имени
и площади (в SCAD есть повторы имён и неверное поле h у групп 160x…, 180x… прямоугольных); если поля не совпали —
по остальным размерам и площади. Расходящиеся с расчётом по геометрии значения заменяются расчётными; i — расчётные.
python -X utf8 gen_32931.py <папка Сортамент>"""
import sys, os, re, struct, datetime
from collections import Counter
from scad_prf import read_table
from tekla_profdb import load
from geom_tube import props_round, props_rect
PRF = r'C:/Program Files/SCAD Soft/64/RUSSIAN.PRF'
out = sys.argv[1]
today = datetime.date.today().isoformat()

def ndec(x):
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
    dict(key='C_32931', file='круглые', prof='труба круглая', img='Труба круглая.png',
         dims=['D', 's'], tek=(r'O[\d.]+X[\d.]+_32931_2015', {'D': 588, 's': 486}), sdim={'D': '+D', 's': 's'},
         keys=['A', 'I', 'W', 'i', 'm'], scad={'A': 'A', 'I': 'Iy=Iz', 'W': 'Wy=Wz', 'm': 'P'},
         calc=lambda r: props_round(r['D'], r['s']),
         legend='$W=2I/D$; $i=\\sqrt{I/A}$ — расчётный (в SCAD нет); $m$ — при 7,85 г/см³.'),
    dict(key='S_32931', file='квадратные', prof='труба квадратная', img='Труба квадратная.png',
         dims=['b', 's', 'R'], tek=(r'PK[\d.]+X[\d.]+_32931_2015', {'b': 2, 's': 486, 'R': 651}), sdim={'b': '+b', 's': 's', 'R': 'R'},
         keys=['A', 'I', 'W', 'i', 'm'], scad={'A': 'A', 'I': 'Iy=Iz', 'W': 'Wy=Wz', 'm': 'P'},
         calc=lambda r: (lambda p: dict(A=p['A'], I=p['Ix'], W=p['Wx'], i=p['ix'], m=p['m']))(props_rect(r['b'], r['b'], r['s'], r['R'])),
         legend='$R$ — наружный радиус закругления, внутренний $r=R-s$; $W=2I/b$; $i=\\sqrt{I/A}$ — расчётный (в SCAD нет); $m$ — при 7,85 г/см³.'),
    dict(key='R_32931', file='прямоугольные', prof='труба прямоугольная', img='Труба прямоугольная.png',
         dims=['h', 'b', 's', 'R'], tek=(r'PP[\d.]+X[\d.]+X[\d.]+_32931_2015', {'h': 2, 'b': 3, 's': 486, 'R': 651}),
         sdim={'h': '+h', 'b': 'b', 's': 's', 'R': 'R'},
         keys=['A', 'Ix', 'Wx', 'ix', 'Iy', 'Wy', 'iy', 'm'],
         scad={'A': 'A', 'Ix': 'Iy', 'Wx': 'Wy', 'Iy': 'Iz', 'Wy': 'Wz', 'm': 'P'},
         calc=lambda r: props_rect(r['h'], r['b'], r['s'], r['R']),
         legend='Ось $x$ параллельна стороне $b$ ($I_x$ — наибольший); $R$ — наружный радиус закругления, внутренний $r=R-s$; '
                '$W_x=2I_x/h$, $W_y=2I_y/b$; $i$ — расчётные (в SCAD нет); $m$ — при 7,85 г/см³. Оси SCAD $y$, $z$ = $x$, $y$.'),
]

for ty in TYPES:
    cols, _, rows, _ = read_table(PRF, ty['key'])
    S = [(n, dict(zip(cols, v))) for n, v in rows]
    T = load(ty['tek'][0])
    prof = []
    for tn, p in T.items():
        r = {k: float(p[c]) for k, c in ty['tek'][1].items()}
        r['_A'], r['_m'] = (p[7]/100 if 7 in p else None), p.get(9)
        prof.append(r)
    prof.sort(key=lambda r: tuple(r[k] for k in ty['dims']))
    key = lambda r, m: tuple(round(r[m[k]] if m else r[k], 2) for k in ty['dims'])
    pool = {}
    for i, (n, r) in enumerate(S): pool.setdefault(key(r, ty['sdim']), []).append(i)
    used, scadbad = set(), []
    match = {}
    for j, r in enumerate(prof):                      # 1) по всем полям размеров и площади
        A = ty['calc'](r)['A']
        c = [i for i in pool.get(key(r, None), []) if i not in used and abs(S[i][1]['A'] - A) < 0.01*A]
        if c: match[j] = c[0]; used.add(c[0])
    for j, r in enumerate(prof):                      # 2) по остальным размерам и площади
        if j in match: continue
        A = ty['calc'](r)['A']
        c = [i for i, (n, s) in enumerate(S) if i not in used
             and all(abs(s[ty['sdim'][k]] - r[k]) < 1e-3 for k in ty['dims'][1:]) and abs(s['A'] - A) < 0.01*A]
        if not c:                                     # 3) по всем полям, площадь в SCAD с ошибкой
            c = [i for i in pool.get(key(r, None), []) if i not in used]
        assert len(c) == 1, (r, c)
        match[j] = c[0]; used.add(c[0])
    assert len(used) == len(S) == len(prof), (len(used), len(S), len(prof))
    H = 'Профиль | ' + ' | '.join(ty['dims'] + ty['keys'])
    body, fixed, tekla = [], [], []
    for j, r in enumerate(prof):
        n, s = S[match[j]]
        nm = 'x'.join(dim(r[k]) for k in ty['dims'][:-1 if ty['dims'][-1] == 'R' else None])
        ref = tuple(float(x) for x in re.findall(r'[\d.]+', n))
        if ref != tuple(r[k] for k in ty['dims'] if k != 'R') or any(abs(s[ty['sdim'][k]] - r[k]) > 1e-3 for k in ty['dims']):
            scadbad.append((nm, n, {k: s[ty['sdim'][k]] for k in ty['dims'] if abs(s[ty['sdim'][k]] - r[k]) > 1e-3}))
        c = ty['calc'](r)
        cells, fx = {}, []
        for k in ty['keys']:
            if k not in ty['scad']:
                cells[k] = num(c[k], 2); continue
            t = s[ty['scad'][k]]; d = ndec(t)
            cells[k] = num(t, d)
            if bad(t, c[k]):
                cells[k] = num(c[k], max(2, d))
                fx.append(f'{k} {num(t, d)} → {cells[k]} ({100*(t - c[k])/c[k]:+.1f} %)'.replace('.', ','))
        if fx: fixed.append(f'- {nm}: ' + '; '.join(fx))
        for k, tv in (('A', r['_A']), ('m', r['_m'])):
            a = float(cells[k].replace(',', '.'))
            if tv is None: tekla.append(f'{nm} {k} не задано')
            elif abs(a - tv) > max(0.006, 0.006*abs(tv)): tekla.append(f'{nm} {k} {dim(round(tv, 3))}')
        body.append('| ' + ' | '.join([nm] + [dim(r[k]) for k in ty['dims']] + [cells[k] for k in ty['keys']]) + ' |')
    # Ошибки обозначений SCAD — сводкой
    sb, grp = [], {}
    d0 = ty['dims'][0]
    for nm, n, f in scadbad:                          # неверная группа (только первый размер) — сводкой
        if ty['key'] == 'R_32931' and list(f) == [d0]:
            g = (nm.rsplit('x', 1)[0], n.rsplit('x', 1)[0]); grp.setdefault(g, []).append(nm.rsplit('x', 1)[1])
        else:
            sb.append(f'- {nm}: в SCAD «{n}»' + (', поле ' + ', '.join(f'{k} = {dim(round(v, 2))}' for k, v in f.items()) if f else ''))
    sb = [f'- {g}x{{{"; ".join(ss)}}}: в SCAD записаны как {sn}x… (поле {d0} = {sn.split("x")[0]})'
          for (g, sn), ss in grp.items()] + sb
    nscad = len(scadbad)
    md = f'''---
обозначение: "ГОСТ 32931-2015"
вкладка: "32931 {ty['file']}"
название: "Трубы стальные профильные для металлоконструкций. Технические условия ({ty['file']})"
тип: сортамент
профиль: "{ty['prof']}"
источник: "Перечень профилей и размеры — каталог Tekla 2026 (GOST, *_32931_2015); A, I, W, m — SCAD RUSSIAN.PRF ({ty['key']}), строка сопоставлена по размерам; значения, расходящиеся с расчётом по геометрии, заменяются расчётными; i — расчётные; текст ГОСТ не использовался (PDF нет в библиотеке)"
проверка: "Claude, {today}: пересчёт по номинальной геометрии ({', '.join(ty['dims'])}); A, m — каталог Tekla 2026 (GOST)"
единицы: "{', '.join(ty['dims'])} — мм; A — см²; I — см⁴; W — см³; i — см; m — кг/м"
столбцы: "{H}"
профилей: {len(body)}
---

# ГОСТ 32931-2015. Трубы стальные профильные для металлоконструкций ({ty['file']})

![{ty['prof'].capitalize()}](images/{ty['img'].replace(' ', '%20')})

{ty['legend']}

## Таблица 1

| {H} |
|{'---|' * (len(ty['dims']) + len(ty['keys']) + 1)}
''' + '\n'.join(body) + f'''

## Исправлено по расчёту

''' + ('\n'.join(fixed) or 'Нет: все значения SCAD совпадают с расчётом (допуск — 0,6 последнего знака или 0,6 %).') + f'''

## Обозначения в SCAD

''' + ('Строки SCAD с неверным именем или размером; числа взяты из них, профиль определён по Tekla и площади:\n\n' + '\n'.join(sb)
       if sb else 'Расхождений с Tekla нет.') + f'''

Tekla иначе, чем в таблице: {', '.join(tekla) or 'нет'}.
'''
    pth = os.path.join(out, f'ГОСТ 32931-2015 {ty["file"]}.md')
    open(pth, 'w', encoding='utf-8', newline='\n').write(md)
    print(pth, len(body), 'исправлено', len(fixed), 'ошибок имён SCAD', nscad, 'tekla', len(tekla))
