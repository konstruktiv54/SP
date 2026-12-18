import sys
B=chr(92)
p=sys.argv[1];t=open(p,encoding='utf-8').read()
for a,b in {chr(9):'t',chr(7):'a',chr(8):'b',chr(12):'f',chr(11):'v'}.items(): t=t.replace(a,B+b)
open(p,'w',encoding='utf-8',newline='\n').write(t)
