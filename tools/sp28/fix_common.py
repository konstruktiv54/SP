"""Общие правки черновиков СП 28 (Qwen) — вызывается из fix_NN.py."""
import re

CYR2LAT = str.maketrans({'А': 'A', 'В': 'B', 'С': 'C'})
GROUP = re.compile(r'(групп\w* газов|газов групп\w*|газами групп\w*)(\s+)'
                   r'((?:\$|\*)?[АВСDABC]\d?(?:\$|\*)?(?:(?:, | и | или )(?:\$|\*)?[АВСDABC]\d?(?:\$|\*)?)*)')


def latin_groups(t):
    def rep(m):
        s = m.group(3).replace('$', '').replace('*', '')
        return m.group(1) + m.group(2) + s.translate(CYR2LAT)
    return GROUP.sub(rep, t)


def italic_groups(t, anchors):
    """anchors: список (якорь пункта, строка групп как в тексте) — курсив букв."""
    for anchor, s in anchors:
        i = t.index(anchor)
        j = t.index(s, i)
        it = re.sub(r'([ABCD]\d?)', r'*\1*', s)
        t = t[:j] + it + t[j + len(s):]
    return t


def common(t):
    t = t.replace('м$^2$', 'м²').replace('м$^{2}$', 'м²').replace('м$^3$', 'м³')
    t = re.sub(r'(?<![\w$])рН(?!\w)', '$pH$', t)
    t = latin_groups(t)
    return t


def must(t, a, b, count=1):
    n = t.count(a)
    if n != count:
        raise SystemExit(f'ожидалось {count}, найдено {n}: {a[:60]}')
    return t.replace(a, b)
