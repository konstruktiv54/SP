import sys
for f in sys.argv[1:]:
    n=None; bad=0
    for i,l in enumerate(open(f,encoding='utf-8'),1):
        if l.startswith('|'):
            c=l.rstrip('\n').count('|')
            if n is None: n=c
            elif c!=n: print(f,i,'столбцов',c,'ожидалось',n); bad+=1
        else: n=None
    print(f,'ошибок',bad)
