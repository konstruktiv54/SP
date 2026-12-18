"""Сравнение формул Markdown со «слепой» расшифровкой второй модели (JSON Lines).

python -X utf8 -I tools/cmp_math.py <папка с *.jsonl> <md-файл> [<md-файл> …]
Строка JSONL: {"p": страница, "k": "d"|"i", "x": "LaTeX", "n": "номер", "u": "сомнение"}.
Печатает расхождения по страницам; каждое проверяется по растру — ни одна сторона не истина.
"""
import sys, re, json, glob, difflib

def norm(x):
    x = re.sub(r'\\tag\*?\{[^}]*\}', '', x)
    x = re.sub(r'\\(?:left|right|displaystyle|quad|qquad|limits|big|Big|bigl|bigr)(?![A-Za-z])', '', x)
    x = re.sub(r'\\[,;:! ]', '', x)
    x = x.replace('\\dfrac', '\\frac').replace('\\tfrac', '\\frac').replace('\\leq', '\\le').replace('\\geq', '\\ge')
    x = re.sub(r'\\le(?![a-z])(?:qslant)?', '≤', x); x = re.sub(r'\\ge(?![a-z])(?:qslant)?', '≥', x)
    x = re.sub(r'\\(?:mathrm|text|mathit|operatorname|mathbf)\{([^{}]*)\}', r'\1', x)
    x = re.sub(r'\\(max|min|cos|sin|arctan|infty|alpha|beta|gamma|delta|psi|Psi|tau|lambda|mu|nu|pi|cdot|sum|circ|sqrt|frac)(?![a-zA-Z])',
               lambda m: {'cdot': '·', 'infty': '∞', 'circ': '°'}.get(m[1], '\\' + m[1] + ' '), x)
    x = x.replace('\\ max', 'max').replace('\\max ', 'max').replace('\\min ', 'min').replace('\\{', '[').replace('\\}', ']')
    x = x.replace('{,}', ',').replace("^{\\prime}", "'").replace('^\\prime', "'")
    x = re.sub(r'\s+', '', x).replace('–', '-').replace('−', '-').replace('\\Sigma', '\\sum').replace('^\\circ', '^{°}')
    x = x.translate(str.maketrans('АВЕКМНОРСТХаеорсху', 'ABEKMHOPCTXaeopcxy'))   # одинаковые на вид буквы
    x = re.sub(r"([A-Za-z])_(\{[^{}]*\}|\w)'", r"\1'_\2", x)           # A_s' → A'_s
    x = re.sub(r'([_^])([^{\\])', r'\1{\2}', x)                       # a_1 → a_{1}
    x = re.sub(r'\^(\{[^{}]*\})_(\{[^{}]*\})', r'_\2^\1', x)           # порядок индекс/степень
    for _ in range(3):
        x = re.sub(r'(?<![_^}a-z])\{([^{}]*)\}(?=[_^])', r'\1', x)
    return re.sub(r'[;,.]+$', '', x)

ours = {}
for f in sys.argv[2:]:
    t = re.sub(r'(?m)^> .*$', '', open(f, encoding='utf-8').read())
    parts = re.split(r'(?m)^\[Страница (\d+) исходного PDF\]\([^)]*\)', t)
    for p, body in zip(parts[1::2], parts[2::2]):
        body = re.sub(r'(?m)^\*\*Таблица .*продолжение.*$', '', body)
        ours[int(p)] = [m[1] if m[1] is not None else m[2] for m in re.finditer(r'\$\$(.+?)\$\$|\$([^$]+?)\$', body, re.S)]
theirs, unsure = {}, []
for f in sorted(glob.glob(sys.argv[1] + '/*.jsonl')):
    for l in open(f, encoding='utf-8-sig'):
        l = l.strip()
        if not l.startswith('{'):
            continue
        try:
            o = json.loads(l)
        except Exception as e:
            print('не JSON:', l[:100]); continue
        o = {k.replace('​', '').replace('﻿', '').strip(): v for k, v in o.items()}  # невидимые символы в ключах (Codex, 10.12.2026)
        if 'p' not in o or 'x' not in o:
            print('нет p/x:', l[:100]); continue
        theirs.setdefault(o['p'], []).append(o['x'])
        if o.get('u'):
            unsure.append((o['p'], o['x'], o['u']))
eq = 0
for p in sorted(set(ours) | set(theirs)):
    a, b = ours.get(p, []), theirs.get(p, [])
    if not b:
        continue
    A, B = [norm(x) for x in a], [norm(x) for x in b]
    for o, i, j, k, l in difflib.SequenceMatcher(None, A, B, autojunk=False).get_opcodes():
        if o == 'equal':
            eq += j - i
        elif ''.join(A[i:j]) != ''.join(B[k:l]):
            print(f'стр. {p} {o}\n   MD:    {" | ".join(A[i:j])}\n   Codex: {" | ".join(B[k:l])}')
print('совпало выражений:', eq, 'из', sum(len(ours.get(p, [])) for p in theirs))
print('сомнения второй модели:', *unsure, sep='\n  ')
