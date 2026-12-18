"""Эскиз неравнополочного уголка (ГОСТ 8510-86) с обозначениями -> PNG."""
import sys, math
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from geom_angle import poly, section
B, b, t, R, r = 10, 6.4, 1.1, 1.0, 0.4    # условные пропорции эскиза
P = poly(b, t, R, r, 40, B=B)
A, x0, y0, Ix, Iy, Ixy = section(P)
fig, ax = plt.subplots(figsize=(5.2, 6.6), dpi=150)
ax.fill(*zip(*P), color='#d9d9d9', ec='k', lw=1.2)
ax.plot(x0, y0, 'k+', ms=10)
kw = dict(color='k', lw=0.8, ls=(0, (8, 3, 2, 3)))
T = dict(fontsize=13, style='italic')
ax.plot([-1.2, b + 1.2], [y0, y0], **kw); ax.text(b + 1.25, y0 + 0.15, 'x', **T); ax.text(-1.6, y0 + 0.15, 'x', **T)
ax.plot([x0, x0], [-1.3, B + 0.9], **kw); ax.text(x0 + 0.15, B + 0.9, 'y', **T); ax.text(x0 + 0.15, -1.6, 'y', **T)
al = 0.5*math.atan2(-2*Ixy, Ix - Iy) + math.pi/2      # ось u (минимум)
L = 5.0; dx, dy = L*math.cos(al), L*math.sin(al)
ax.plot([x0 - dx, x0 + dx], [y0 - dy, y0 + dy], **kw)
ax.text(x0 + dx + 0.1, y0 + dy, 'u', **T); ax.text(x0 - dx - 0.5, y0 - dy - 0.3, 'u', **T)
# угол α между осями y и u
from matplotlib.patches import Arc
a0 = math.degrees(al); ax.add_patch(Arc((x0, y0), 4.4, 4.4, theta1=min(a0, 90), theta2=max(a0, 90), lw=0.8))
ax.text(x0 + 0.25, y0 + 2.35, 'α', fontsize=13)
def dim(x1, y1, x2, y2, txt, dx_, dy_):
    ax.annotate('', (x1, y1), (x2, y2), arrowprops=dict(arrowstyle='<->', lw=0.8))
    ax.text((x1 + x2)/2 + dx_, (y1 + y2)/2 + dy_, txt, ha='center', va='center', **T)
dim(0, -2.2, b, -2.2, 'b', 0, -0.35); ax.plot([0, 0], [0, -2.4], 'k', lw=0.5); ax.plot([b, b], [0, -2.4], 'k', lw=0.5)
dim(-2.2, 0, -2.2, B, 'B', -0.35, 0); ax.plot([0, -2.4], [0, 0], 'k', lw=0.5); ax.plot([0, -2.4], [B, B], 'k', lw=0.5)
dim(b + 0.5, 0, b + 0.5, t, 't', 0.35, 0); ax.plot([b, b + 0.7], [t, t], 'k', lw=0.5)
dim(0, -0.9, x0, -0.9, 'x$_0$', 0, -0.35)
dim(-0.9, 0, -0.9, y0, 'y$_0$', -0.4, 0)
ax.annotate('R', (t + R - R*0.7071, t + R - R*0.7071), (t + R + 1.2, t + R + 0.6), arrowprops=dict(arrowstyle='->', lw=0.8), **T)
ax.annotate('r', (b - r + r*0.7071, t - r + r*0.7071), (b - 0.4, t + 1.3), arrowprops=dict(arrowstyle='->', lw=0.8), **T)
ax.set_aspect('equal'); ax.axis('off'); ax.set_xlim(-3.2, b + 1.9); ax.set_ylim(-3.2, B + 1.4)
fig.savefig(sys.argv[1], bbox_inches='tight', facecolor='white')
