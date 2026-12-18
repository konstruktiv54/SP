from pathlib import Path


handoff = Path('HANDOFF.md')
active, marker, archive = handoff.read_bytes().decode('utf-8').partition('\n# Хэндофф:')
assert marker


def replace(old, new):
    global active
    assert active.count(old) == 1, (old, active.count(old))
    active = active.replace(old, new)


replace(
    '- Следующий шаг — стр. 111–120 PDF.',
    '- Стр. 111–120 сверены с растрами и сохранены в Obsidian. Черновик qwen3.8-max, квитанция '
    'tools\\receipts\\СП_63.13330.2018_111-120_qwen3.8-max.json. Формулы (10.1)–(10.5), '
    'рисунки 10.1–10.3 в семи PNG при 300 dpi. На стр. 113 восстановлены кириллические обозначения '
    'Вр1500 и В с индексом р по растру. На стр. 116 оформлен кириллический индекс оп. '
    'Проверены 10 ссылок на страницы, ctrl: 0. Оглавление обновлено. Аудит отложен.\n'
    '- Следующий шаг — стр. 121–130 PDF.',
)
replace('со стр. 111–120 PDF. Готовы одиннадцать заметок, стр. 1–110 из 152.',
        'со стр. 121–130 PDF. Готовы двенадцать заметок, стр. 1–120 из 152.')
replace('-FirstPage 111 -LastPage 120', '-FirstPage 121 -LastPage 130')
replace('draft-111-120.md', 'draft-121-130.md')
replace('Проверить стык стр. 110 и 111 после п. 10.3.9.',
        'Проверить стык стр. 120 и 121 в п. 11.1.5.')
replace('Сохранить результат как СП 63 стр. 111–120.md.',
        'Сохранить результат как СП 63 стр. 121–130.md.')
replace('спросить, продолжать ли со стр. 121–130.', 'спросить, продолжать ли со стр. 131–140.')
handoff.write_bytes((active + marker + archive).encode('utf-8'))
