import sys,re,collections
L=open(sys.argv[2],encoding='utf-8').read(); M=open(sys.argv[1],encoding='utf-8').read().split('---',2)[2]
M=re.sub(r'\[Страница \d+ исходного PDF\]\([^)]*\)','',M); M=re.sub(r'\*\*Таблица [^*]*\(продолжение\)\*\* · \[[^]]*\]\([^)]*\)','',M)
M=re.sub(r'> Примечание к сверке:.*','',M); M=re.sub(r'^# .*','',M,flags=re.M)
M=re.sub(r'\text\{([^}]*)\}',r'\1',M); M=M.replace('<br>',' ')
tr=str.maketrans('ХСАВ','XCAB')
w=lambda s: collections.Counter(x for x in re.findall(r'[0-9A-Za-zА-Яа-яЁё]+',s.translate(tr)) )
a,b=w(L),w(M); print('ТОЛЬКО В СЛОЕ',dict(a-b)); print('ТОЛЬКО В MD',dict(b-a))
