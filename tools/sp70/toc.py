import sys, re
txt = open(sys.argv[1], encoding='utf-8').read()
pages = txt.split('\f')
for n in (3, 4, 5):
    print(f'{{P{n}}}\n')
    buf = ''
    for ln in pages[n - 1].split('\n'):
        s = ln.strip()
        if not s or s in ('СП 70.13330.2012', 'Cодержание', 'Содержание') or re.fullmatch(r'[IVX]+', s):
            continue
        buf = (buf + ' ' + s).strip()
        m = re.match(r'^(.*?)\s*\.{3,}\s*(\d+)$', buf)
        if m:
            print(re.sub(r' {2,}', ' ', m.group(1)) + ' … ' + m.group(2) + '  ')
            buf = ''
    if buf:
        print('##LEFTOVER', buf)
    print()
