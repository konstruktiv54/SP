import re
p='v021.md'
t=open(p,encoding='utf-8').read()
lines=t.split('\n'); out=[]; parent=None
for l in lines:
    m=re.match(r'^(> )?\| (\d\. .*?:)(?: [а-в]\) .*?:)? ', l)
    if m and ('Погружение' in l or 'Вибропогружение' in l):
        # родитель — текст пункта до первого подпункта
        mm=re.match(r'^(> )?\| (.*?)(?= [а-в]\) )', l)
        parent = mm.group(2) if mm else None
        sub=re.match(r'^(> )?\| (.*?: [а-в]\) [^|]*?:) ', l)
        parent2 = sub.group(2) if sub else None
    if parent and '| То же, ' in l:
        rest=l.split('| То же, ',1)[1]
        if rest.startswith(('б) ','в) ')) and not rest.startswith(('б) глинистые','в) глинистые')):
            l=l.replace('| То же, ', '| '+parent+' ',1)
        else:
            l=l.replace('| То же, ', '| '+(parent2 or parent)+' ',1)
    out.append(l)
open(p,'w',encoding='utf-8').write('\n'.join(out))
