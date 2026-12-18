"""Пословная сверка готовых файлов СП 430 с OCR-слоем PDF.

Запуск: PYTHONIOENCODING=utf-8 python -X utf8 -I tools/audit/cmp_ocr_sp430.py [первая стр.] [последняя стр.]
Ожидаемые отличия: формулы и обозначения (OCR их портит), легенды рисунков, слово на границе страниц.
Всё остальное проверять по растру.
"""
import re, sys, difflib, glob, os, subprocess, tempfile
PDF = 'D:/_Библиотека/СНиП/СП 430 Монолитные конструктивные системы.pdf'
D = glob.glob('D:/CloudDisk/Документы/ObsidianVault/Нормативы/СП 430*')[0]
first = int(sys.argv[1]) if len(sys.argv) > 1 else 1
last = int(sys.argv[2]) if len(sys.argv) > 2 else 45
with tempfile.TemporaryDirectory() as tmp:
    out = os.path.join(tmp, 'layer.txt')
    subprocess.run(['pdftotext', '-layout', '-enc', 'UTF-8', PDF, out], check=True, stderr=subprocess.DEVNULL)
    pages = open(out, encoding='utf-8').read().split('\f')


def words(s):
    return re.findall(r'\w+|[;:()"«»/<>=.,%—-]', s)


for f in sorted(glob.glob(D + '/СП 430 стр.*.md')):
    parts = re.split(r'(?m)^\[Страница (\d+) .*$', open(f, encoding='utf-8').read())
    for n, body in zip(parts[1::2], parts[2::2]):
        n = int(n)
        if not first <= n <= last:
            continue
        l = '\n'.join(x for x in pages[n - 1].split('\n')
                      if x.strip() != 'СП 430.1325800.2018' and not re.fullmatch(r'\s*(\d{1,2}|[IVX]+)\s*', x))
        l = re.sub(r'[\u00ad-]\n\s*', '', l)
        l = re.sub(r'(\. ?){4,}', ' ', l)  # отточие содержания
        b = re.sub(r'(?m)^> .*$|^!\[.*$', '', body)
        b = re.sub(r'\$([^$]*)\$', lambda m: re.sub(r'\\text\{([^}]*)\}|\\[a-z]+|[{}_^]', lambda k: k.group(1) or '', m.group(1)), b)
        b = re.sub(r'<br>|[*#|\\]', ' ', b)
        A, B = words(l), words(b)
        print(f'=== {n}: слой {len(A)}, md {len(B)}')
        for o, i, j, k, m in difflib.SequenceMatcher(None, A, B, autojunk=False).get_opcodes():
            if o != 'equal':
                print('  PDF:', ' '.join(A[max(0, i - 2):i]), '[', ' '.join(A[i:j]), '] | MD: [', ' '.join(B[k:m]), ']', ' '.join(B[m:m + 2]))
