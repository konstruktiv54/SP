from scad_prf import read_table
from geom_angle import props_uneq
from tekla_profdb import load
c,f,r,e=read_table(r'C:/Program Files/SCAD Soft/64/RUSSIAN.PRF','ci_uneq')
K=['A','Ix','Wx','ix','Iy','Wy','iy','Iu','Wu','iu','x0','y0','Ixy','tga','m']
def dec(x):
    s=f'{round(x,3):.3f}'.rstrip('0').rstrip('.'); return 10**-(len(s.split('.')[1]) if '.' in s else 0)
T={n[1:-8]:p for n,p in load(r'L\d[\dX.]*_8510_86').items()}
for n,v in r:
    v=[round(x,4) for x in v[:20]]
    B,b,t,R,rr=v[:5]; g=props_uneq(B,b,t,R,rr); g['m']=g['A']*0.785
    tab=dict(zip(K,v[5:20]))
    bad=[f'{k} {tab[k]:g}/{g[k]:.3f}' for k in K if abs(tab[k]-g[k])>max(0.6*dec(tab[k]),0.006*abs(g[k]))]
    key=f'{B:g}X{b:g}X{t:g}'; p=T.get(key)
    tk='НЕТ в Tekla' if p is None else '; '.join(f'{k} T{c:g}' for k,a,c in [('B',B,p.get(2,0)),('b',b,p.get(3,0)),('t',t,p.get(227,0)),('R',R,p.get(6,0)),('r',rr,p.get(123,0)),('A',v[5],p.get(7,0)/100),('m',v[19],p.get(9,0))] if abs(a-c)>0.006*max(1,abs(c)))
    if bad or tk: print(n,' | '.join(bad),'||',tk)
print('Tekla лишние:',sorted(set(T)-{f'{v[0]:g}X{v[1]:g}X{v[2]:g}' for n,v in r}))
