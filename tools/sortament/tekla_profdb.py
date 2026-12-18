"""Чтение профилей из Tekla profdb.bin (gzip). Только размеры, площадь, масса (моменты инерции Tekla в каталоге не хранит).
python -X utf8 tekla_profdb.py <regex имени> [profdb.bin]
Запись имени: id(4) 00×5 hash(4) тип(u32) имя\\0; запись свойства: id(4) 00 01 00 00 00 code(u32) 00×4 double."""
import gzip, re, struct, sys
from collections import defaultdict
DEF = r'C:/TeklaStructures/2026.0/Environments/GOST/General/Catalogs/profdb.bin'

def load(regex, path=DEF):
    d = gzip.open(path).read()
    names = {}
    for m in re.finditer(regex.encode() + rb'\x00', d):
        st = m.start()
        if d[st-13:st-8] == b'\x00' * 5 and d[st-1] != 0 or d[st-13:st-8] == b'\x00' * 5:
            names[d[st-17:st-13]] = m.group(0)[:-1].decode('cp1251')
    props = defaultdict(dict)
    for pid, nm in names.items():
        for m in re.finditer(re.escape(pid + b'\x00\x01\x00\x00\x00'), d):
            q = m.end()
            if d[q+4:q+8] == b'\x00' * 4:
                props[nm][struct.unpack('<I', d[q:q+4])[0]] = struct.unpack('<d', d[q+8:q+16])[0]
    return props

if __name__ == '__main__':
    p = load(sys.argv[1], *(sys.argv[2:3]))
    for n in sorted(p):
        print(n, {k: round(v, 4) for k, v in sorted(p[n].items())})
