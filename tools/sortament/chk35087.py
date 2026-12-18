"""Сверка черновика таблицы 1 ГОСТ 35087-2024 (o-NN.csv, распознавание) с выгрузкой Tekla и расчётом по геометрии.
python -X utf8 chk35087.py <папка с o-*.csv>"""
import sys, re, glob, os
from geom_ibeam import props
LIS = r'D:/C_All/SP/sources/ГОСТ 35087-2024/I ГОСТ 35087-2024.profiles.lis'
COLS = ['h', 'b', 's', 't', 'hw', 'bw', 'r', 'F', 'm', 'Ix', 'Wx', 'Sx', 'ix', 'Iy', 'Wy', 'Sy', 'iy']


def tekla():
    txt = open(LIS, encoding='cp1251').read()
    out = {}
    for blk in txt.split('PROFILE_NAME')[1:]:
        g = lambda k: (re.search(r'"%s"\s+(\S+)' % k, blk) or [None, None])[1]
        nm = g('TPL_NAME').strip('"')
        out[nm] = dict(h=float(g('HEIGHT')), b=float(g('WIDTH')), s=float(g('WEB_THICKNESS')), t=float(g('FLANGE_THICKNESS')),
                       r=float(g('ROUNDING_RADIUS_1')), r2=float(g('ROUNDING_RADIUS_2')), i=float(g('FLANGE_SLOPE_RATIO')),
                       F=float(g('CROSS_SECTION_AREA'))/100, m=float(g('WEIGHT_PER_UNIT_LENGTH')),
                       full=re.search(r'PROFILE_NAME = "([^"]+)"', 'PROFILE_NAME' + blk).group(1))
    return out


def ocr(folder):
    rows, typ = [], None
    for f in sorted(glob.glob(os.path.join(folder, 'o-*.csv'))):
        pg = int(re.search(r'o-(\d+)', f).group(1))
        for l in open(f, encoding='utf-8'):
            l = l.strip()
            if not l: continue
            if l.startswith('#'): typ = l.lstrip('# '); continue
            p = [x.strip() for x in l.split(';')]
            rows.append(dict(name=p[0], cells=p[1:], page=pg, typ=typ))
    return rows


def dec(s):
    return 10**-len(s.split(',')[1]) if ',' in s else 1


if __name__ == '__main__':
    T = tekla(); R = ocr(sys.argv[1])
    print('строк', len(R), 'Tekla', len(T))
    names = [r['name'] for r in R]
    print('повторы', sorted({n for n in names if names.count(n) > 1}), 'нет в Tekla', [n for n in names if n not in T],
          'нет в таблице', sorted(set(T) - set(names)))
    nbad = 0
    for r in R:
        if len(r['cells']) != 17:
            print('ПОЛЕЙ', len(r['cells']), r['name'], r['page']); continue
        v = dict(zip(COLS, r['cells'])); f = {k: float(x.replace(',', '.')) for k, x in v.items()}
        t = T.get(r['name'], {})
        msg = []
        for k in ('h', 'b', 's', 't', 'r'):
            if t and abs(t[k] - f[k]) > 1e-6: msg.append(f'{k} Tekla {t[k]:g}')
        if abs(f['hw'] - (f['h'] - 2*f['t'])) > 0.051: msg.append(f"hw≠h-2t ({f['h'] - 2*f['t']:.1f})")
        if abs(f['bw'] - (f['b'] - f['s'])/2) > 0.0051: msg.append(f"bw≠(b-s)/2 ({(f['b'] - f['s'])/2:.2f})")
        c = props(f['h'], f['b'], f['s'], f['t'], f['r'], t.get('i', 0), t.get('r2', 0))
        for k in ('F', 'm', 'Ix', 'Wx', 'Sx', 'ix', 'Iy', 'Wy', 'Sy', 'iy'):
            if abs(f[k] - c[k]) > max(0.6*dec(v[k]), 0.006*abs(c[k])) or abs(f[k] - c[k]) > 0.6*dec(v[k]) and '-v' in sys.argv:
                msg.append(f'{k} {v[k]} расч {c[k]:.3f}')
        if t and abs(t['F'] - f['F']) > 0.006: msg.append(f"F Tekla {t['F']:g}")
        if t and abs(t['m'] - f['m']) > 0.006: msg.append(f"m Tekla {t['m']:g}")
        if msg:
            nbad += 1; print(f"{r['page']} {r['name']}: " + '; '.join(msg))
    print('строк с замечаниями', nbad)
