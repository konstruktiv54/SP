from scad_prf import read_table
from tekla_profdb import load
c,f,r,e=read_table(r'C:/Program Files/SCAD Soft/64/RUSSIAN.PRF','ce_equal')
T=load(r'L\d[\dX.]*_8509_93')
def key(b,t): return f'{b:g}x{t:g}'
S={key(v[0],v[1]):v for n,v in r}
Tk={n[1:-8].replace('X','x'):p for n,p in T.items()}
print('только SCAD:',sorted(set(S)-set(Tk),key=lambda s:[float(x) for x in s.split('x')]))
print('только Tekla:',sorted(set(Tk)-set(S)))
for k in sorted(set(S)&set(Tk),key=lambda s:[float(x) for x in s.split('x')]):
    v=S[k];p=Tk[k]
    pairs=[('b',v[0],p[2]),('t',v[1],p[227]),('R',v[2],p[6]),('r',v[3],p[123]),('A',v[4],p[7]/100),('m',v[15],p[9])]
    bad=[f'{n} SCAD {a:g} Tekla {b:g}' for n,a,b in pairs if abs(a-b)>0.006*max(1,abs(b))]
    if bad: print(k,'; '.join(bad))
