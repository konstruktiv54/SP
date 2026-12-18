from pathlib import Path
import re,sys
d=Path('.sp20-121-130')
url=Path(sys.argv[1]).as_uri()
def page(n): return f'[Страница {n} исходного PDF]({url}#page={n})'
parts=['---\nобозначение: "СП 20.13330.2016"\nредакция: "С изменениями 1–6 по исходному PDF"\nпервая_страница_pdf: 121\nпоследняя_страница_pdf: 130\nсверка: "Codex, 2026-12-02, стр. 121–130 (по растру)"\nаудит: "не выполнен"\n---']
expected=['0,65 0,65 0,75 0,45 0,95 1,50 1,40 1,85 2,55 2,30 2,25 2,10 1,60 2,15 2,15 0,50 1,45 1,50 1,55 1,60 1,80 2,30 1,80 1,95 2,55 2,35 1,70 2,15 1,80 1,40 2,05 1,25 1,10 0,5 0,5 1,85 1,20','1,30 1,10 1,20 0,45 1,95 1,95 2,00 1,80']
for n in (121,122):
 parts.extend([page(n),f'**Таблица К.1 (продолжение)** · [Начало на странице 117]({url}#page=117)'])
 rows=['| N | Город, населенный пункт | $S_g$, кН/м² |','| --- | --- | --- |']
 numbers=[]
 for line in (d/f'page-{n}.txt').read_text(encoding='utf-8').splitlines()[2:]:
  line=line.strip()
  if not line: continue
  m=re.fullmatch(r'(\d+)\s+(.+?)\s+(\d+,\d+)',line)
  if m:
   rows.append('| '+' | '.join(m.groups())+' |')
   numbers.append(m[3])
  else:
   assert not line[0].isdigit(),line
   rows.append(f'| **{line}** | | |')
 assert numbers==expected[n-121].split()
 parts.append('\n'.join(rows))
def read(name): return (d/name).read_text(encoding='utf-8-sig').strip()
l=read('L.txt')
l=l.replace('@L1@','| Элементы конструкций | Предъявляемые требования | Вертикальные предельные прогибы $f_u$ | Нагрузки для определения вертикальных прогибов |\n| --- | --- | --- | --- |')
l=l.replace('@L2@','| Здания, стены и перегородки | Крепление стен и перегородок к каркасу здания | Предельные перемещения $f_u$ |\n| --- | --- | --- |')
m=read('M.txt').replace(r'\xi_{ss}^2=',r'\xi_s^2\le').replace(r'$\xi_{ss}$',r'$\xi_s$')
m=m.replace('**М.3.2**', '> Примечание к сверке: в определении $G_{kk_1}$ в оригинале напечатано «учитывающие».\n\n**М.3.2**')
m=m.replace('Коэффициент пульсаций', '> Примечание к сверке: в формуле (М.12) первый индекс у стандарта напечатан как 0, второй — как буква $o$.\n\nКоэффициент пульсаций',1)
needle=r'где $\xi_{kk_1}$ - общий'
m=m.replace(needle,'> Примечание к сверке: во втором множителе знаменателя (М.19) аргумент напечатан как $f_1$.\n\n'+needle)
parts.extend([page(123),l,page(127),m])
s='\n\n'.join(parts)+'\n'
s=s.replace('@PDF@',url)
s=re.sub(r'@(\d+)@',lambda x:page(int(x[1])),s)
assert re.findall(r'\\tag\{М\.(\d+)\}',s)==list(map(str,range(1,22)))
for block in s.split('\n\n'):
 rows=[line for line in block.splitlines() if line.startswith('|')]
 assert len({line.count('|') for line in rows})<=1
assert s.count('$$')==42
(d/'СП 20 стр. 121–130.md').write_text(s,encoding='utf-8')
