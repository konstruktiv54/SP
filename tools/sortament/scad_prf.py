"""Чтение таблицы профилей из SCAD *.PRF (двоичный, **PRFL**).
python -X utf8 scad_prf.py <PRF> <ключ таблицы, напр. ce_equal> [--csv out.csv]
Запись профиля: байт длины + имя (cp1251), затем N float32 (N = число столбцов)."""
import struct, sys, re

def read_table(path, key):
    d = open(path, 'rb').read()
    k = d.find(key.encode() + b'\x00') - 1
    assert k > 0, key
    p = k + 1 + len(key)
    # заголовок: ... подписи (3 языка, pascal) ... список id ... имена столбцов через \0
    # находим имена столбцов: последовательность ascii\0 ... завершается \0\0
    m = re.compile(rb'((?:[\x20-\x7e]{1,8}\x00){5,})\x00').search(d, p)
    cols = m.group(1).split(b'\x00')[:-1]
    cols = [c.decode() for c in cols]
    q = m.end()
    n = len(cols)
    flags = d[q:q+n+1]; q += n + 1   # флагов на один больше, чем столбцов
    # дальше нули до первого имени профиля
    while d[q] == 0: q += 1
    rows = []
    while True:
        L = d[q]
        name = d[q+1:q+1+L]
        if not L or not re.fullmatch(rb'[A-Za-z0-9\xc0-\xff][\x20-\x7e\xc0-\xff]*', name):
            break
        vals = struct.unpack('<%df' % n, d[q+1+L:q+1+L+4*n])
        if b'_' in name or not all(abs(x) < 1e7 for x in vals):   # началась следующая таблица
            break
        q += 1 + L + 4*n
        rows.append((name.decode('cp1251'), vals))
    return cols, flags, rows, q

if __name__ == '__main__':
    cols, flags, rows, end = read_table(sys.argv[1], sys.argv[2])
    print(len(cols), cols)
    print(list(flags))
    for nm, v in rows[:3] + rows[-2:]:
        print(nm, [round(x, 4) for x in v])
    print('профилей', len(rows), 'конец', end)
