"""Сверка таблиц труб SCAD (ГОСТ Р 54157-2010 и ГОСТ 32931-2015) с расчётом по геометрии. Разовая проверка."""
import scad_prf as S, geom_tube as G
P = r'C:\Program Files\SCAD Soft\64\RUSSIAN.PRF'

def dec(v):
    s = ('%.4f' % v).rstrip('0').rstrip('.')
    return 10**-len(s.split('.')[1]) if '.' in s else 1

def check(key):
    cols, _, rows, _ = S.read_table(P, key)
    cols = [c.lstrip('+') for c in cols]
    bad = []
    for nm, v in rows:
        r = dict(zip(cols, v))
        if 'D' in r:
            c = G.props_round(r['D'], r['s'])
            pairs = {'A': c['A'], 'Iy=Iz': c['I'], 'Wy=Wz': c['W'], 'P': c['m']}
        else:
            h = r.get('h', r['b'])
            c = G.props_rect(h, r['b'], r['s'], r['R'])
            if 'h' in r:
                pairs = {'A': c['A'], 'Iy': c['Ix'], 'Wy': c['Wx'], 'Iz': c['Iy'], 'Wz': c['Wy'], 'P': c['m']}
            else:
                pairs = {'A': c['A'], 'Iy=Iz': c['Ix'], 'Wy=Wz': c['Wx'], 'P': c['m']}
        for k, cv in pairs.items():
            tv = r[k]
            if abs(tv - cv) > max(0.6*dec(tv), 0.006*abs(cv)):
                bad.append((nm, k, round(tv, 3), round(cv, 3)))
    return rows, bad

if __name__ == '__main__':
    import sys
    for key in sys.argv[1:]:
        rows, bad = check(key)
        print(key, len(rows), 'расхождений', len(bad), 'профилей', len({b[0] for b in bad}))
        for b in bad[:40]: print('  ', b)
