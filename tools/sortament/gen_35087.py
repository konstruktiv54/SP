"""ГОСТ 35087-2024 (двутавры) -> Markdown в хранилище.
Числа — таблица 1 ГОСТ (data/gost35087_t1.csv: распознавание скана двумя моделями, сверено по растру) с поправкой ИУС № 4 2026;
значения, расходящиеся с расчётом по геометрии больше допуска, заменяются расчётными. Тип У — уклон 12 %, закругление края
полки 0,4r (в ГОСТ не заданы, примечание 3), Sy — уклон 8,7 % (примечание 5); допуск 1 %, по расчёту не исправляется.
python -X utf8 gen_35087.py <папка Сортамент>"""
import sys, os, re, subprocess, datetime
from geom_ibeam import props
from chk35087 import tekla, COLS
HERE = os.path.dirname(os.path.abspath(__file__))
out = sys.argv[1]; os.makedirs(os.path.join(out, 'images'), exist_ok=True)
today = datetime.date.today().isoformat()
IUS = {('90Ш1', 'Sy'): ('441,85', 'ИУС № 4 2026')}          # поправка к таблице 1
KEYS = ['F', 'm', 'Ix', 'Wx', 'Sx', 'ix', 'Iy', 'Wy', 'Sy', 'iy']


def fl(s): return float(s.replace(',', '.'))
def dec(s): return 10**-len(s.split(',')[1]) if ',' in s else 1
def pct(a, c): d = 100*(a - c)/c; return (f'{d:+.2f}' if abs(d) < 0.1 else f'{d:+.1f}').replace('.', ',')
def num(x, s): n = len(s.split(',')[1]) if ',' in s else 0; return f'{x:.{n}f}'.replace('.', ',')


T = tekla()
lines = open(os.path.join(HERE, 'data', 'gost35087_t1.csv'), encoding='utf-8').read().splitlines()[2:]
H = 'Профиль | ' + ' | '.join(COLS)
body, fixed, ius, tek, types = [], [], [], [], []
for l in lines:
    typ, nm, *cells = l.split(';')
    if typ not in types: types.append(typ)
    v = dict(zip(COLS, cells)); f = {k: fl(x) for k, x in v.items()}
    fx = []
    for (n, k), (new, why) in IUS.items():
        if n == nm:
            ius.append(f'- {nm}: {k} {v[k]} → {new} ({why})'); v[k] = new; f[k] = fl(new)
    # справочные h_w = h - 2t, b_w = (b - s)/2
    for k, c in (('hw', f['h'] - 2*f['t']), ('bw', (f['b'] - f['s'])/2)):
        if abs(f[k] - c) > 0.6*dec(v[k]):
            new = num(c, v[k]); fx.append(f'{k} {v[k]} → {new} ({pct(f[k], c)} %)'); v[k] = new
    slope = nm.endswith('У')
    c = props(f['h'], f['b'], f['s'], f['t'], f['r'], 0.12 if slope else 0, 0.4*f['r'] if slope else 0)
    if slope:
        c['Sy'] = props(f['h'], f['b'], f['s'], f['t'], f['r'], 0.087, 0.4*f['r'])['Sy']
    for k in KEYS:
        if (nm, k) in IUS: continue
        tol = 0.01*abs(c[k]) if slope else max(0.6*dec(v[k]), 0.006*abs(c[k]))
        if abs(f[k] - c[k]) > tol:
            assert not slope, (nm, k)
            new = num(c[k], v[k]); fx.append(f'{k} {v[k]} → {new} ({pct(f[k], c[k])} %)'); v[k] = new
    if fx: fixed.append(f'- {nm}: ' + '; '.join(fx))
    body.append('| ' + ' | '.join([nm] + [v[k] for k in COLS]) + ' |')
    t = T[nm]
    for k in ('h', 'b', 's', 't', 'r', 'F', 'm'):
        if abs(t[k] - fl(v[k])) > max(0.006, 0.006*t[k] if k in 'Fm' else 0): tek.append(f'{nm} {k} {t[k]:g}'.replace('.', ','))

tlist = '; '.join(re.sub(r'^Тип (\S+) — ', r'**\1** — ', t) for t in types)
md = f'''---
обозначение: "ГОСТ 35087-2024"
название: "Двутавры стальные горячекатаные. Таблица 1 (сортамент)"
тип: сортамент
профиль: "двутавр"
источник: "ГОСТ 35087-2024, издание январь 2025 г. с поправками ИУС № 4 2025, № 12 2025, № 4 2026 (D:/_Библиотека/СНиП/ГОСТ 35087-2024.pdf, таблица 1 — PDF-стр. 11–26); значения, расходящиеся с расчётом по геометрии, заменены расчётными"
проверка: "Claude, {today}: скан распознан двумя моделями (qwen3-vl-plus, qwen3.5-omni-plus), расхождения сверены по растру; пересчёт по номинальной геометрии (h, b, s, t, r; тип У — уклон 12 %, закругление края полки 0,4r); h, b, s, t, r, F, m — выгрузка Tekla 2026 (I*_35087_2024)"
единицы: "h, b, s, t, hw, bw, r — мм; F — см²; m — кг/м; I — см⁴; W, S — см³; i — мм"
столбцы: "{H}"
профилей: {len(body)}
---

# ГОСТ 35087-2024. Двутавры стальные горячекатаные. Таблица 1

![Двутавр](images/Двутавр.png)

Типы: {tlist}. $h_w=h-2t$ — высота стенки в свету, $b_w=(b-s)/2$ — свес полки (справочные); $S$ — статический момент полусечения; $W_x=2I_x/h$, $W_y=2I_y/b$; $i_x$, $i_y$ — **в мм**, как в ГОСТ; $m$ — при 7850 кг/м³. Тип У — с уклоном внутренних граней полок, $t$ — средняя толщина полки; уклон и $r$ — только для калибров (примечание 3), $S_y$ у типа У — при уклоне 8,7 % (примечание 5).

## Таблица 1

| {H} |
|{'---|' * (len(COLS) + 1)}
''' + '\n'.join(body) + '''

## Исправлено по расчёту

''' + ('\n'.join(fixed) or 'Нет.') + '''

Допуск — 0,6 последнего знака или 0,6 %; тип У сверен с расчётом при уклоне 12 % и закруглении края полки 0,4r с допуском 1 % (все значения в допуске; закругление края в ГОСТ не задано — тип У по расчёту не исправляется). Масса в ГОСТ округлена до 0,1 кг.

## Поправки

''' + '\n'.join(ius) + f'''

Tekla иначе, чем в таблице 1: {', '.join(tek) or 'нет'}.
'''
p = os.path.join(out, 'ГОСТ 35087-2024.md')
open(p, 'w', encoding='utf-8', newline='\n').write(md)
subprocess.run([sys.executable, '-X', 'utf8', os.path.join(HERE, 'sketch_ibeam.py'), os.path.join(out, 'images', 'Двутавр.png')], check=True)
print(p, len(body), 'исправлено профилей', len(fixed), 'поправок', len(ius), 'tekla', len(tek))
print('\n'.join(fixed))
