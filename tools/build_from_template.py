import re
SP = r'C:/Users/KONSTR~1/AppData/Local/Temp/claude/e8c0214f65d9757b/fd4031b7-952a-43f9-957b-2806449b7293/scratchpad/'
MD = r'D:/C_All/SP/СП 16.13330.2017 (изм. 1–6)/Страницы 251–260.md'
src = open(MD, encoding='utf-8').read()
url = re.search(r'\((file:///[^#)]*)#page=', src).group(1)
head = src[:src.index('# СП 16')]
body = open(SP + 'body251.md', encoding='utf-8').read()
HE1 = ('| Тип сечения | Схема сечения | $\\dfrac{A_f}{A_w}$ | Наибольшие значения коэффициентов<br>$c_x$ | '
       'Наибольшие значения коэффициентов<br>$c_y$ | Наибольшие значения коэффициентов<br>$n$ при $M_y=0$\\* |\n'
       '| --- | --- | --- | --- | --- | --- |')
body = body.replace('{HE1}', HE1)
body = re.sub(r'\{PG:(\d+)\}', lambda m: f'[Страница {m[1]} исходного PDF]({url}#page={m[1]})', body)
body = re.sub(r'\{L:(\d+)\}', lambda m: f'{url}#page={m[1]}', body)
body = re.sub(r'\{S:([^}]+)\}', lambda m: f'![{m[1]}](images/{m[1].replace(" ", "%20")}.png)', body)
open(MD, 'w', encoding='utf-8', newline='\n').write(head + body)
print('ok', len(body))
