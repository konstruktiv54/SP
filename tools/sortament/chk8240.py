import sys
from scad_prf import read_table
from geom_channel import props
from tekla_profdb import load
P=r'C:/Program Files/SCAD Soft/64/'
K=['A','m','Ix','Wx','ix','Sx','Iy','Wy','iy','x0']
def dec(x):
    s=f'{round(x,3):.3f}'.rstrip('0').rstrip('.'); return 10**-(len(s.split('.')[1]) if '.' in s else 0)
T={n[1:-8]:p for n,p in load(r'U[\d.]+A?[PY]_8240_97').items()}
for key,ser in [('pu_ukl97','Y'),('pu_typ97','P')]:
    c,f,r,e=read_table(P+'RUSSIAN.PRF',key)
    for n,v in r:
        v=[round(x,4) for x in v]
        h,b,s,t,R,rr=v[:6]
        tk=T.get(n[:-1].replace('a','A')+ser)
        i_t=tk.get(177,0) if tk else None
        out=[]
        for i in ([0.1, i_t] if ser=='Y' else [0]):
            g=props(h,b,s,t,R,rr,i)
            tab=dict(zip(K,v[6:16]))
            bad=[f'{k} {tab[k]:g}/{g[k]:.3f}' for k in K if abs(tab[k]-g[k])>max(0.6*dec(tab[k]),0.006*abs(g[k]))]
            out.append(f'i={i}: '+(', '.join(bad) or 'ok'))
        td='' if tk is None else '; '.join(f'{k} T{cv:g}' for k,a,cv in [('h',h,tk[2]),('b',b,tk[3]),('s',s,tk[4]),('t',t,tk[5]),('R',R,tk[6]),('r',rr,tk[123]),('A',v[6],tk[7]/100),('m',v[7],tk[9])] if abs(a-cv)>0.006*max(1,abs(cv)))
        print(n,' || '.join(out),'| Tekla:', 'НЕТ' if tk is None else td)
