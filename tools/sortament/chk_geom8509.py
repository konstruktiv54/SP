import math
from scad_prf import read_table
from geom_angle import props
c,f,r,e=read_table(r'C:/Program Files/SCAD Soft/64/RUSSIAN.PRF','ce_equal')
def dec(x):  # шаг округления табличного значения
    s=f'{x:.4f}'.rstrip('0').rstrip('.'); return 10**-(len(s.split('.')[1]) if '.' in s else 0)
out=[]
for n,v in r:
    b,t,R,rr,A,Ix,Wx,ix,Ix0,ix0,Iy0,Wy0,iy0,Ixy,z0,m=[round(x,4) for x in v[:16]]
    g=props(b,t,R,rr)
    calc=dict(A=g['A'],Ix=g['Ix'],Wx=g['Ix']/(b/10-g['z0']),ix=math.sqrt(g['Ix']/g['A']),Ix0=g['Ix0'],ix0=math.sqrt(g['Ix0']/g['A']),
              Iy0=g['Iy0'],Wy0=g['Iy0']/(g['z0']*math.sqrt(2)),iy0=math.sqrt(g['Iy0']/g['A']),Ixy=g['Ixy'],z0=g['z0'],m=g['A']*0.785)
    tab=dict(A=A,Ix=Ix,Wx=Wx,ix=ix,Ix0=Ix0,ix0=ix0,Iy0=Iy0,Wy0=Wy0,iy0=iy0,Ixy=Ixy,z0=z0,m=m)
    bad=[]
    for k in tab:
        d=abs(tab[k]-calc[k]); tol=max(0.6*dec(tab[k]), 0.006*abs(calc[k]))
        if d>tol: bad.append(f'{k} {tab[k]:g} (расч. {calc[k]:.3f})')
    if bad: out.append(f'{b:g}x{t:g}: '+'; '.join(bad))
print(len(out)); print('\n'.join(out))
