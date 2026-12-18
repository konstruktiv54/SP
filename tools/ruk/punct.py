"""Восстановление знаков препинания, пропавших в скане (решение пользователя 2026-12-12).

python -X utf8 -I punct.py <файл.md> [--dry]
Правит только обычные абзацы (и абзацы цитаты «> »): не трогает YAML, заголовки, таблицы, формулы $$…$$,
ссылки на страницы, подписи рисунков. Печатает каждую правку — проверить глазами.
"""
import re, sys

LOW = 'а-яё'
UP = 'А-ЯЁ'

def fix_par(s):
    orig = s
    # «т п», «т е», «и т п», «и др )» → с точками
    s = re.sub(r'\bт\s+п\b\.?', 'т. п.', s)
    s = re.sub(r'\bт\s+е\b\.?', 'т. е.', s)
    s = re.sub(r'\bи др\b(?!\.)', 'и др.', s)
    s = re.sub(r'т\. п\.\.', 'т. п.', s); s = re.sub(r'т\. е\.\.', 'т. е.', s); s = re.sub(r'и др\.\.', 'и др.', s)
    # сокращения перед номером: табл 1, прил 3, п 4.3, пп 5.4, разд 3, рис 3, примеч 2, см п
    s = re.sub(r'\b(табл|прил|примеч|разд|рис|поз)\s+(?=[\d(«])', r'\1. ', s)
    s = re.sub(r'\b(пп?)\s+(?=\d)', r'\1. ', s)
    s = re.sub(r'\bсм\s+(?=[пт])', 'см. ', s)
    # номер пункта без точки: «п. 23» → «п. 2.3» (в этом документе пункты вида N.N)
    s = re.sub(r'\b(пп?\.) (\d) ?(\d{1,2})\b(?![.,]\d)', r'\1 \2.\3', s)
    # конец предложения внутри абзаца: «…грунтов При …» → «…грунтов. При …»
    s = re.sub(rf'(?<=[{LOW}\d)»%])(\s+)(?=(?:[{UP}][{LOW}]|В\s|К\s|С\s|О\s|У\s|И\s|А\s))', r'.\1', s)
    return s

def end_dot(s):
    t = s.rstrip()
    if re.search(rf'[{LOW}\d)»%²]$', t) and not re.search(r'\$$', t):
        return t + '.'
    return s

def main(path, dry, start=None):
    lines = open(path, encoding='utf-8').read().split('\n')
    out = []; inyaml = False; inmath = False; on = start is None
    for k, l in enumerate(lines):
        if k == 0 and l == '---': inyaml = True; out.append(l); continue
        if inyaml:
            if l == '---': inyaml = False
            out.append(l); continue
        if not on:
            on = l.startswith(start); out.append(l); continue
        body = l[2:] if l.startswith('> ') else l
        pre = l[:2] if l.startswith('> ') else ''
        if body.strip() == '$$': inmath = not inmath; out.append(l); continue
        if inmath or not body.strip() or body.startswith(('#', '|', '[Страница', '![', '**Рис', '**Таблица', '> Примечание к сверке', 'Примечание к сверке')):
            out.append(l); continue
        new = fix_par(body)
        # точка в конце абзаца, если дальше не продолжение (новая страница / формула / двоеточие)
        nxt = next((x for x in lines[k + 1:] if x.strip() and x.strip() != '>'), '')
        nb = nxt[2:] if nxt.startswith('> ') else nxt
        listnext = bool(re.match(r'^([а-яё]|[а-д]\)|\d\))', nb))
        if not listnext and not nxt.startswith(('[Страница', '$$', '> $$', '[РИСУНОК', '![', '**Рис', '> ![', '> **Рис')) and not re.match(r'^(где|$)', body):
            new = end_dot(new)
        if new != body:
            print(f'{k + 1}: …{body[-60:]}\n   → …{new[-60:]}' if len(new) == len(body) + 1 else f'{k + 1}: {diff(body, new)}')
        out.append(pre + new)
    if not dry:
        open(path, 'w', encoding='utf-8', newline='\n').write('\n'.join(out))

def diff(a, b):
    import difflib
    sm = difflib.SequenceMatcher(None, a, b); r = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op != 'equal': r.append(f'«{a[max(0,i1-15):i2+5]}» → «{b[max(0,j1-15):j2+5]}»')
    return '; '.join(r)

if __name__ == '__main__':
    st = next((a.split('=', 1)[1] for a in sys.argv if a.startswith('--from=')), None)   # начать с этой строки (напр. «## 1.»): титул и предисловие не трогать
    main(sys.argv[1], '--dry' in sys.argv, st)
