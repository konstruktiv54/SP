"""Черновой Markdown из -layout слоя: абзац начинается строкой с отступом >=4, иначе — продолжение.
python layer2md.py <layout.txt> <first_pdf_page> <from_page> <to_page>  -> stdout
"""
import sys, re
txt = open(sys.argv[1], encoding='utf-8').read()
first = int(sys.argv[2]); a = int(sys.argv[3]); b = int(sys.argv[4])
pages = txt.split('\f')
out = []
for n in range(a, b + 1):
    lines = pages[n - first].split('\n')
    out.append(f'{{P{n}}}')
    paras = []
    for ln in lines:
        s = ln.strip()
        if not s or s == 'СП 70.13330.2012' or re.fullmatch(r'[IVX]+|\d+', s):
            continue
        ind = len(ln) - len(ln.lstrip(' '))
        if ind >= 4 or not paras:
            paras.append(s)
        else:
            p = paras[-1]
            if p.endswith('-') and not p.endswith(' -') and re.search(r'[а-я]-$', p) and False:
                paras[-1] = p + s
            else:
                paras[-1] = p + ' ' + s
    for p in paras:
        p = re.sub(r' {2,}', ' ', p)
        m = re.match(r'^(\d+(?:\.\d+)+) (.*)', p)
        if m:
            p = f'**{m.group(1)}** {m.group(2)}'
        out.append(p)
print('\n\n'.join(out))
