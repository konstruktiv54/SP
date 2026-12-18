"""Эскиз швеллеров ГОСТ 8240-97 (слева — с уклоном полок У, справа — с параллельными гранями П) -> PNG."""
import sys
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from geom_channel import poly
from geom_angle import section
fig, axs = plt.subplots(1, 2, figsize=(8.4, 6), dpi=150)
T = dict(fontsize=13, style='italic')
for ax, i, ttl in ((axs[0], 0.1, 'У'), (axs[1], 0.0, 'П')):
    h, b, s, t, R, r = 10, 4.6, 0.75, 1.1, 0.8, 0.45 if i else 0.6
    P = poly(h, b, s, t, R, r, i)
    A, x0, yc, *_ = section(P)
    ax.fill(*zip(*P), color='#d9d9d9', ec='k', lw=1.2)
    ax.plot(x0, 0, 'k+', ms=10)
    kw = dict(color='k', lw=0.8, ls=(0, (8, 3, 2, 3)))
    ax.plot([-1.0, b + 1.0], [0, 0], **kw); ax.text(b + 1.05, 0.15, 'x', **T); ax.text(-1.4, 0.15, 'x', **T)
    ax.plot([x0, x0], [-h/2 - 1.0, h/2 + 0.8], **kw); ax.text(x0 + 0.12, h/2 + 0.8, 'y', **T); ax.text(x0 + 0.12, -h/2 - 1.3, 'y', **T)
    def dim(x1, y1, x2, y2, txt, dx, dy):
        ax.annotate('', (x1, y1), (x2, y2), arrowprops=dict(arrowstyle='<->', lw=0.8))
        ax.text((x1 + x2)/2 + dx, (y1 + y2)/2 + dy, txt, ha='center', va='center', **T)
    dim(-1.9, -h/2, -1.9, h/2, 'h', -0.35, 0); ax.plot([0, -2.1], [-h/2, -h/2], 'k', lw=0.5); ax.plot([0, -2.1], [h/2, h/2], 'k', lw=0.5)
    dim(0, h/2 + 1.6, b, h/2 + 1.6, 'b', 0, 0.3); ax.plot([0, 0], [h/2, h/2 + 1.8], 'k', lw=0.5); ax.plot([b, b], [h/2, h/2 + 1.8], 'k', lw=0.5)
    dim(0, -h/2 - 2.0, s, -h/2 - 2.0, '', 0, 0); ax.text(s/2 + 0.05, -h/2 - 2.4, 's', ha='center', **T)
    ax.plot([0, 0], [-h/2, -h/2 - 2.2], 'k', lw=0.5); ax.plot([s, s], [-h/2 + 1.6, -h/2 - 2.2], 'k', lw=0.5)
    dim(0, -h/2 - 0.9, x0, -h/2 - 0.9, 'x$_0$', 0, -0.35)
    xm = (b + s)/2
    tm = t
    dim(xm, -h/2, xm, -h/2 + tm, '', 0, 0); ax.text(xm + 0.25, -h/2 + tm + 0.35, 't', **T)
    if i:
        ax.plot([xm, xm], [-h/2 + tm, -h/2 + tm + 0.2], 'k', lw=0.5)
        ax.annotate('', (b, -h/2 - 0.35), (xm, -h/2 - 0.35), arrowprops=dict(arrowstyle='<->', lw=0.6))
        ax.text((b + xm)/2, -h/2 - 0.75, '(b−s)/2', ha='center', fontsize=9, style='italic')
        ax.text(s + 1.0, h/2 - 0.62, 'уклон 10 %', fontsize=9)
    ax.annotate('R', (s + R*0.3, h/2 - t - R*0.3 - (0.13 if i else 0)), (s + 1.1, h/2 - t - 1.7), arrowprops=dict(arrowstyle='->', lw=0.8), **T)
    ax.annotate('r', (b - 0.1, h/2 - t*0.75), (b + 0.5, h/2 - t - 1.1), arrowprops=dict(arrowstyle='->', lw=0.8), **T)
    ax.set_title(ttl, fontsize=15)
    ax.set_aspect('equal'); ax.axis('off'); ax.set_xlim(-2.7, b + 1.6); ax.set_ylim(-h/2 - 3.0, h/2 + 2.3)
fig.savefig(sys.argv[1], bbox_inches='tight', facecolor='white')
