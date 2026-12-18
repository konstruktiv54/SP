import sys, math
from scad_prf import read_table
c,f,r,e=read_table(r'C:/Program Files/SCAD Soft/64/RUSSIAN.PRF','ce_equal')
def rel(a,b): return abs(a-b)/max(abs(b),1e-9)
for n,v in r:
    b,t,R,rr,A,Ix,Wx,ix,Ix0,ix0,Iy0,Wy0,iy0,Ixy,z0,m=v[:16]
    msg=[]
    Ag=(t*(2*b-t)+0.2146*(R*R-2*rr*rr))/100
    if rel(A,Ag)>0.01: msg.append(f'A {A} geom {Ag:.3f}')
    if rel(ix,math.sqrt(Ix/A))>0.01: msg.append(f'ix {ix} {math.sqrt(Ix/A):.3f}')
    if rel(ix0,math.sqrt(Ix0/A))>0.01: msg.append(f'ix0 {ix0} {math.sqrt(Ix0/A):.3f}')
    if rel(iy0,math.sqrt(Iy0/A))>0.01: msg.append(f'iy0 {iy0} {math.sqrt(Iy0/A):.3f}')
    if rel(Wx,Ix/(b/10-z0))>0.01: msg.append(f'Wx {Wx} {Ix/(b/10-z0):.3f}')
    if rel(Wy0,Iy0/(z0*math.sqrt(2)))>0.02: msg.append(f'Wy0 {Wy0} {Iy0/(z0*math.sqrt(2)):.3f}')
    if rel(Ix0+Iy0,2*Ix)>0.01: msg.append(f'Ix0+Iy0 {Ix0+Iy0:.2f} 2Ix {2*Ix:.2f}')
    if rel(Ixy,(Ix0-Iy0)/2)>0.01: msg.append(f'Ixy {Ixy} {(Ix0-Iy0)/2:.2f}')
    if rel(m,A*0.785)>0.01: msg.append(f'm {m} {A*0.785:.3f}')
    if msg or n in('L70x4','L80x5','L100x6.5'): print(n, [round(x,4) for x in v[:4]], '; '.join(msg))
