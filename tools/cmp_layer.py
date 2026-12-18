import re, sys, difflib
# python cmp_layer.py <md> <all.txt> <первая стр.> <последняя стр.> — пословное сравнение с текстовым слоем
md = open(sys.argv[1], encoding='utf-8').read().split('---', 2)[2]
a, b = int(sys.argv[3]), int(sys.argv[4])
pg = open(sys.argv[2], encoding='utf-8').read().split('\f')[a - 1:b]
COL = re.compile(r'\s*(СП 513\.1325800\.2022 Анкерные.*Страница|Применяется с 25|Внимание! Документ|ИС «Техэ)')
tx = '\n'.join(l for p in pg for l in p.split('\n') if not COL.match(l))
md = re.sub(r'(?m)^> .*$|^!\[.*$|^\[Страница.*$|^# .*$', '', md)
md = re.sub(r'\$\$.*?\$\$', '', md, flags=re.S)
md = re.sub(r'\$[^$]*\$', '', md)
w = lambda s: re.findall(r'[\w°]+|[;:()"/<>=.,-]', re.sub(r'<br>|[*|\\]', '', s))
A, B = w(tx), w(md)
for o, i, j, k, l in difflib.SequenceMatcher(None, A, B, autojunk=False).get_opcodes():
    if o != 'equal':
        print(o, 'PDF:', ' '.join(A[max(0, i - 3):j + 1]), '| MD:', ' '.join(B[max(0, k - 3):l + 1]))
