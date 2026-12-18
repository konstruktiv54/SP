import json
from pathlib import Path
import sys

first, resumed = map(Path, sys.argv[1:])
prefix = 'СП_63.13330.2018'
model = 'deepseek-v4.1-flash'
receipts = Path('tools/receipts')
tail_receipt = f'{prefix}_148-150_{model}.json'
receipt = json.loads((receipts / tail_receipt).read_text(encoding='utf-8-sig'))
receipt['resumed'] = receipt['started']
receipt['started'] = '2026-12-03T11:16:20'
receipt['pages'] = '141-150'
receipt['interruption'] = 'TLS error on page 148. Retried pages 148–150.'
receipt['first_seven_seconds_precision'] = 'Whole seconds, recovered from console output.'
first_stats = [(14,2573,2113),(8,2951,1123),(6,2678,923),(13,3731,2308),
               (7,2736,1137),(8,3051,1297),(16,3402,2650)]
receipt['perPage'][:0] = [dict(page=page, seconds=elapsed, prompt_tokens=prompt,
                            completion_tokens=completion, finish='stop')
                         for page,(elapsed,prompt,completion) in enumerate(first_stats, 141)]
for key in ('prompt_tokens','completion_tokens'):
    receipt[key] = sum(page[key] for page in receipt['perPage'])
(receipts / f'{prefix}_141-150_{model}.json').write_text(
    json.dumps(receipt, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

pdf = Path(receipt['pdf'])
parts = ['''---
обозначение: "СП 63.13330.2018"
редакция: "Официальное издание 2018 г. по исходному PDF"
первая_страница_pdf: 141
последняя_страница_pdf: 150
сверка: "не выполнена — черновик deepseek-v4.1-flash"
аудит: "не выполнен"
---''']
for page in range(141,151):
    parts.append(f'[Страница {page} исходного PDF]({pdf.as_uri()}#page={page})')
    parts.append(((first if page < 148 else resumed) / f'page-{page}.md').read_text(encoding='utf-8-sig').strip())
Path('.sp63/draft-141-150.md').write_text('\n\n'.join(parts) + '\n', encoding='utf-8')
print(round(sum(page['seconds'] for page in receipt['perPage']), 1), receipt['prompt_tokens'], receipt['completion_tokens'])
