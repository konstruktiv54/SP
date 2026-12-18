from pathlib import Path
import re
p=Path('.sp63')
s=(p/'draft-041-050.md').read_text(encoding='utf-8')
s=s.replace('не выполнена — черновик qwen4-max','Codex, 2026-12-02, стр. 41–50 (черновик qwen4-max, сверка по растру)')
s=re.sub(r'^# СП 63[^\n]*\n','',s,flags=re.M)
s=re.sub(r'^\$\$\n([^\n]+)\n\$\$$',r'$$\1$$',s,flags=re.M)
s=re.sub(r'^\[РИСУНОК: (Рисунок ([78]\.\d+) - [^\n]+)\]$',lambda m:f'![Рисунок {m[2]}](images/Рисунок%20{m[2]}.png)\n\n{m[1]}',s,flags=re.M)
s=s.replace('η',r'$\eta$')
s=re.sub(r'φ\s*=\s*(0,[0-9]+)',lambda m:r'$\varphi='+m[1].replace(',','{,}')+'$',s)
s=s.replace('φ',r'$\varphi$')
s=re.sub(r'^\| Класс бетона \| (\$\\varphi\$ при .*?), равном \| \| \| \|\n\|[-|]+\|\n(\| Класс бетона \| 6 \| 10 \| 15 \| 20 \|)$',r'\1, равном\n\n\2\n| --- | --- | --- | --- | --- |',s,flags=re.M)
s=s.replace('| В20 - В55 |','| В20 – В55 |')
s=re.sub(r'^(.*\\tag\{8\.9\}\$\$)$',r'\1'+'\n\n'+'> Примечание к сверке: в условии пункта 8.1.13 оригинал печатает $R_s\\cdot A$ без индекса у $A$. В формуле (8.9) напечатано $A_s$.'.replace('\\','\\\\'),s,flags=re.M)
assert re.findall(r'^\[Страница (\d+) исходного PDF\]',s,re.M)==list(map(str,range(41,51)))
tags=re.findall(r'^.*\\tag\{([^}]+)\}\$\$$',s,re.M)
assert tags==['6.16']+[f'7.{n}' for n in range(1,11)]+[f'8.{n}' for n in range(1,18)]
assert len(re.findall(r'^!\[',s,re.M))==5 and '[РИСУНОК' not in s
assert 'φ' not in s and '> Примечание к сверке:' in s
for block in s.split('\n\n'):
 rows=[line for line in block.splitlines() if line.startswith('|')]
 assert len({line.count('|') for line in rows})<=1
(p/'СП 63 стр. 041–050.md').write_text(s,encoding='utf-8')
