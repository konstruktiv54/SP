from pathlib import Path
import re
p=Path('.sp63')
s=(p/'draft-031-040.md').read_text(encoding='utf-8')
def rep(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
def table_rows(start,end):
 section=s.split('**Таблица '+start+'**',1)[1].split(end,1)[0]
 return [[x.strip() for x in line.strip('|').split('|')] for line in section.splitlines() if line.startswith('|')]
def expected(n):
 return (p/f'table-{n}.txt').read_text(encoding='utf-8-sig').splitlines()
rows=table_rows('6.11','[Страница 32')[2:]
want=[]
for line in expected('6.11'):
 vals=[]
 for x in line.split():
  vals.extend(list(x) if x.startswith('-') else [x])
 want.append(vals+['-']*(22-len(vals)))
assert [r[1:] for r in rows]==want
assert [r[1:] for r in table_rows('6.12','[Страница 34')[3:]]==[x.split() for x in expected('6.12')]
rows=table_rows('6.13','**Таблица 6.14**')
data=[r for r in rows if re.fullmatch(r'\d+',r[-1])]
want=[x.split('|') for x in expected('6.13')]
for r,w in zip(data,want,strict=True):
 assert r[1].replace('–','-')==w[0].replace('–','-') and r[2]==w[1]
 rep('| '+' | '.join(r)+' |','| '+' | '.join([r[0],*w])+' |') if r[1:]!=w else None
assert [r[1:] for r in table_rows('6.14','[Страница 39')[2:]]==[x.split('|') for x in expected('6.14')]
assert [r[-1] for r in table_rows('6.15','**6.2.10**')[2:]]==['170','280','300','300']
rep('не выполнена — черновик qwen4-max','Codex, 2026-12-02, стр. 31–40 (черновик qwen4-max, сверка по растру)')
s=re.sub(r'^# СП 63[^\n]*\n','',s,flags=re.M)
url=re.search(r'^\[Страница 31 исходного PDF\]\(([^)]+)#page=31\)',s,re.M)[1]
rep('*Окончание таблицы 6.11*',f'**Таблица 6.11 (продолжение)** · [Начало на странице 31]({url}#page=31)\n\n*Окончание таблицы 6.11*')
rep('**Таблица 6.13 (продолжение)**',f'**Таблица 6.13 (продолжение)** · [Начало на странице 37]({url}#page=37)')
s=re.sub(r'^\| (Относительная влажность воздуха окружающей среды, %) \| (Значения коэффициента ползучести бетона .*?) \|[ |]*\n(\|[-|]+\|)\n\| \| (.+)$',r'\2_SENTINEL\n\1',s,flags=re.M) if False else s
s=re.sub(r'^\| (Относительная влажность воздуха окружающей среды, %) \| (Значения коэффициента ползучести бетона .*?) \|[ |]*\n(\|[-|]+\|)\n\| \| (.+)$',r'\2\n\n| \1 | \4\n\3',s,flags=re.M)
rep('| 40 - 75 |','| 40 – 75 |')
rep('а - трехлинейная диаграмма состояния сжатого бетона;\n\nб - двухлинейная диаграмма состояния сжатого бетона\n\n[РИСУНОК: Рисунок 6.1 - Диаграммы состояния сжатого бетона]',
'![Рисунок 6.1](images/Рисунок%206.1.png)\n\n*а* - трехлинейная диаграмма состояния сжатого бетона;\n\n*б* - двухлинейная диаграмма состояния сжатого бетона\n\nРисунок 6.1 - Диаграммы состояния сжатого бетона')
rep('[РИСУНОК: а - двухлинейная диаграмма; б - трехлинейная диаграмма]\n\n**Рисунок 6.2 - Диаграммы состояния растянутой арматуры**',
'![Рисунок 6.2](images/Рисунок%206.2.png)\n\n*а* - двухлинейная диаграмма; *б* - трехлинейная диаграмма\n\nРисунок 6.2 - Диаграммы состояния растянутой арматуры')
rep('[ФОРМУЛА ОТСУТСТВУЕТ В PDF]\n\n','')
rep(r'\\tag{6.9}',r'\tag{6.9}')
s=s.replace('рисунок 6.1, б','рисунок 6.1, *б*').replace('рисунок 6.2, а','рисунок 6.2, *а*').replace('рисунок 6.2, б','рисунок 6.2, *б*')
s=re.sub(r'^\$\$\n([^\n]+)\n\$\$$',r'$$\1$$',s,flags=re.M)
assert re.findall(r'^\[Страница (\d+) исходного PDF\]',s,re.M)==list(map(str,range(31,41)))
assert re.findall(r'^.*\\tag\{([^}]+)\}\$\$$',s,re.M)==[f'6.{n}' for n in range(4,16)]
for block in s.split('\n\n'):
 rows=[line for line in block.splitlines() if line.startswith('|')]
 assert len({line.count('|') for line in rows})<=1
(p/'СП 63 стр. 031–040.md').write_text(s,encoding='utf-8')
