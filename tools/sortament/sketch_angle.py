"""Эскиз равнополочного уголка с обозначениями -> PNG."""
import sys, math
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from geom_angle import poly
b,t,R,r = 10,1.6,1.4,0.5   # условные пропорции эскиза
P = poly(b,t,R,r,40)
fig, ax = plt.subplots(figsize=(6,6), dpi=150)
ax.fill(*zip(*P), color='#d9d9d9', ec='k', lw=1.2)
z0 = 2.9
ax.plot(z0, z0, 'k+', ms=10)
L = 1.2
kw = dict(color='k', lw=0.8, ls=(0,(8,3,2,3)))
ax.plot([-L, b+L], [z0, z0], **kw); ax.text(b+L, z0+0.15, 'x', fontsize=13, style='italic')
ax.text(-L-0.4, z0+0.15, 'x', fontsize=13, style='italic')
ax.plot([z0, z0], [-L, b+L], **kw); ax.text(z0+0.15, b+L, 'y', fontsize=13, style='italic')
ax.text(z0+0.15, -L-0.4, 'y', fontsize=13, style='italic')
d = 6.5/math.sqrt(2)
ax.plot([z0-d, z0+d], [z0-d, z0+d], **kw); ax.text(z0+d+0.1, z0+d+0.1, 'x$_0$', fontsize=13, style='italic')
ax.text(z0-d-0.7, z0-d-0.5, 'x$_0$', fontsize=13, style='italic')
ax.plot([z0-d, z0+d], [z0+d, z0-d], **kw); ax.text(z0-d-0.6, z0+d+0.1, 'y$_0$', fontsize=13, style='italic')
ax.text(z0+d+0.1, z0-d-0.5, 'y$_0$', fontsize=13, style='italic')
def dim(x1,y1,x2,y2,txt,off,horiz):
    ax.annotate('', (x1,y1), (x2,y2), arrowprops=dict(arrowstyle='<->', lw=0.8))
    ax.text((x1+x2)/2+(0 if horiz else off), (y1+y2)/2+(off if horiz else 0), txt, fontsize=13, style='italic', ha='center', va='center')
dim(0,-2.3,b,-2.3,'b',-0.35,True); ax.plot([0,0],[0,-2.5],'k',lw=0.5); ax.plot([b,b],[0,-2.5],'k',lw=0.5)
dim(-2.3,0,-2.3,b,'b',-0.35,False); ax.plot([0,-2.5],[0,0],'k',lw=0.5); ax.plot([0,-2.5],[b,b],'k',lw=0.5)
dim(b+0.6,0,b+0.6,t,'t',0.35,False); ax.plot([b,b+0.8],[t,t],'k',lw=0.5)
dim(0,-0.9,z0,-0.9,'z$_0$',-0.35,True); ax.plot([z0,z0],[-0.9,-1.0],'k',lw=0.5)
ax.annotate('R', (t+R-R*0.7071, t+R-R*0.7071), (t+R+0.3, t+R+2.2), fontsize=13, style='italic',
            arrowprops=dict(arrowstyle='->', lw=0.8))
ax.annotate('r', (b-r+r*0.7071, t-r+r*0.7071), (b-0.2, t+1.6), fontsize=13, style='italic',
            arrowprops=dict(arrowstyle='->', lw=0.8))
ax.set_aspect('equal'); ax.axis('off'); ax.set_xlim(-3.3, b+2); ax.set_ylim(-3.3, b+2)
fig.savefig(sys.argv[1], bbox_inches='tight', facecolor='white')
