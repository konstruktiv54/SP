"""Черновое распознавание таблицы 1 ГОСТ 35087-2024 (растр страницы, повёрнутый в альбомную) -> CSV через QwenCloud.
python -X utf8 ocr_35087.py <png> <out.csv> [модель]. Ключ — переменная окружения DASHSCOPE_API_KEY (в файлы не пишется)."""
import sys, os, base64, json, io, urllib.request
from PIL import Image
URL = 'https://dashscope-intl.aliyuncs.com/compatible-mode/v1/chat/completions'
png, out = sys.argv[1], sys.argv[2]
model = sys.argv[3] if len(sys.argv) > 3 else 'qwen3-vl-plus'
im = Image.open(png).convert('L')
if im.width > 2800:
    im = im.resize((2800, im.height*2800//im.width))
buf = io.BytesIO(); im.save(buf, 'PNG')
b64 = base64.b64encode(buf.getvalue()).decode()
prompt = ('Это страница таблицы двутавров ГОСТ 35087-2024. Перепиши ВСЕ строки профилей точно как напечатано, в CSV через «;», '
          'без шапки, по одной строке на профиль, 18 полей: номер профиля (кириллица, напр. 20Б1, 40К2, 30ДБ1, 22У), h, b, s, t, h_w, b_w, r, '
          'F_н, масса, I_x, W_x, S_x, i_x, I_y, W_y, S_y, i_y. Десятичный разделитель — запятая, как в оригинале, все знаки сохранить '
          '(«12,0» не сокращать до «12»). Строку-заголовок группы («Тип Б — ...») выведи отдельной строкой, начинающейся с «#». '
          'Шапку таблицы и примечания не выводи. Ничего не пропускай и не придумывай; только CSV.')
body = dict(model=model, temperature=0, max_tokens=8000, messages=[{'role': 'user', 'content': [
    {'type': 'image_url', 'image_url': {'url': 'data:image/png;base64,' + b64}}, {'type': 'text', 'text': prompt}]}])
req = urllib.request.Request(URL, json.dumps(body).encode(), {'Content-Type': 'application/json',
                             'Authorization': 'Bearer ' + os.environ['DASHSCOPE_API_KEY']})
r = json.load(urllib.request.urlopen(req, timeout=600))
txt = r['choices'][0]['message']['content'].strip().strip('`')
if txt.startswith('csv'): txt = txt[3:]
open(out, 'w', encoding='utf-8').write(txt.strip() + '\n')
print(out, len(txt.splitlines()), 'строк', r.get('usage'))
