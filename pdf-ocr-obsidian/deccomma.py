"""Десятичные запятые {,} только внутри формул ($...$ в строке и блоки $$...$$). Запуск: python -X utf8 deccomma.py <файл>"""
import sys, re
def conv(s): return re.sub(r'(\d),(\d)', r'\1{,}\2', s)
def fix(t):
    out, disp = [], False
    for ln in t.split('\n'):
        if ln.strip().lstrip('> ').startswith('$$') and ln.strip().lstrip('> ').strip() == '$$':
            disp = not disp; out.append(ln); continue
        if disp: out.append(conv(ln)); continue
        out.append(re.sub(r'(?<!\$)\$([^$]+)\$(?!\$)', lambda m: '$' + conv(m.group(1)) + '$', ln))
    return '\n'.join(out)
if __name__ == '__main__':
    p = sys.argv[1]; t = open(p, encoding='utf-8', newline='').read()  # окончания строк файла сохраняются
    open(p, 'w', encoding='utf-8', newline='').write(fix(t))
