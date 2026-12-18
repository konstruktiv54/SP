"""Запись сверенного блока «Руководства сваи» в хранилище.
Запуск: python -X utf8 to_vault.py <рабочий файл с URL#page=> <первая стр.> <последняя стр.> [дата YYYY-MM-DD]
URL исходного PDF берётся из файла предыдущего блока в хранилище."""
import sys, re, os, glob, datetime
w, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
date = sys.argv[4] if len(sys.argv) > 4 else datetime.date.today().isoformat()
V = r'D:\CloudDisk\Документы\ObsidianVault\Нормативы\Руководство по проектированию свайных фундаментов (1980)'
prev = sorted(glob.glob(os.path.join(V, 'Руководство сваи стр. *.md')))[0]
url = re.search(r'\((file:///[^)#]*)#page=', open(prev, encoding='utf-8').read()).group(1)
t = open(w, encoding='utf-8').read()
body = t[t.index('\n---\n', 4) + 5:]
body = re.sub(r'^# Руководство по проектированию свайных фундаментов.*$', '# Руководство по проектированию свайных фундаментов', body, count=1, flags=re.M)
body = body.replace('(URL#', f'({url}#')
y = f'''---
обозначение: "Руководство по проектированию свайных фундаментов"
краткое: "Руководство сваи"
редакция: "НИИОСП им. Н. М. Герсеванова, Стройиздат, 1980 (к главе СНиП II-17-77), по исходному PDF"
первая_страница_pdf: {a}
последняя_страница_pdf: {b}
сверка: "Claude, {date}, стр. {a}–{b} (черновик qwen4-35b-a3b)"
аудит: "не выполнен"
---
'''
out = os.path.join(V, f'Руководство сваи стр. {a:03d}–{b:03d}.md')
open(out, 'w', encoding='utf-8').write(y + body)
print(out, 'URL#' in body, body.count('[Страница'))
