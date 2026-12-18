"""Сверка стр. 131–140 «Руководства сваи»: замена страниц черновика блоками, набранными по растру (p131.txt…p140.txt).
Запуск: python -X utf8 fx51.py <рабочий файл>."""
import sys, re
p = sys.argv[1]
t = open(p, encoding='utf-8').read()
PAGES = {}


def apply(t):
    PAGES.clear()  # страницы блока 41–50 - только из p*.txt
    import glob, os
    for q in glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'p[0-9][0-9]*.txt')):
        PAGES[int(os.path.basename(q)[1:-4])] = open(q, encoding='utf-8').read()
    for n, body in PAGES.items():
        a = t.index(f'[Страница {n} исходного PDF](URL#page={n})')
        a = t.index('\n', a) + 1
        m = re.search(r'\[Страница \d+ исходного PDF\]\(URL#page=\d+\)', t[a:])
        b = a + m.start() if m else len(t)
        t = t[:a] + '\n' + body.strip('\n') + '\n\n' + t[b:]
    return t

if __name__ == '__main__':
    t = apply(t)
    open(p, 'w', encoding='utf-8').write(t)
    print('ok', sorted(PAGES))
