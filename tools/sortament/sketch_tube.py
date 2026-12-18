"""Эскизы труб ГОСТ Р 54157-2010 -> три PNG: python -X utf8 sketch_tube.py <папка images>"""
import sys, os, math
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from geom_tube import rrect
T = dict(fontsize=13, style='italic')
AX = dict(color='k', lw=0.8, ls=(0, (8, 3, 2, 3)))

def dim(ax, x1, y1, x2, y2, txt, dx=0, dy=0):
    ax.annotate('', (x1, y1), (x2, y2), arrowprops=dict(arrowstyle='<->', lw=0.8))
    if txt: ax.text((x1 + x2)/2 + dx, (y1 + y2)/2 + dy, txt, ha='center', va='center', **T)

def axes(ax, w, h):
    ax.plot([-w/2 - 1, w/2 + 1], [0, 0], **AX); ax.text(w/2 + 1.05, 0.15, 'x', **T)
    ax.plot([0, 0], [-h/2 - 1, h/2 + 1], **AX); ax.text(0.15, h/2 + 1.0, 'y', **T)

def save(fig, ax, path):
    ax.set_aspect('equal'); ax.axis('off'); fig.tight_layout()
    fig.savefig(path, facecolor='white'); plt.close(fig)

def rect(path, h, b, s, R, square):
    fig, ax = plt.subplots(figsize=(5.2, 5.2 if square else 6.2), dpi=150)
    o, i = rrect(h, b, R, 40), rrect(h - 2*s, b - 2*s, R - s, 40)
    ax.fill(*zip(*o), color='#d9d9d9', ec='k', lw=1.2); ax.fill(*zip(*i), color='white', ec='k', lw=1.2)
    axes(ax, b, h)
    dim(ax, -b/2, -h/2 - 1.6, b/2, -h/2 - 1.6, 'b', 0, -0.35)
    for x in (-b/2, b/2): ax.plot([x, x], [-h/2 + R, -h/2 - 1.8], 'k', lw=0.5)
    if not square:
        dim(ax, -b/2 - 1.6, -h/2, -b/2 - 1.6, h/2, 'h', -0.4, 0)
        for y in (-h/2, h/2): ax.plot([-b/2 + R, -b/2 - 1.8], [y, y], 'k', lw=0.5)
    # толщина — на правой стенке, над осью x
    y = h/4
    dim(ax, b/2 - s, y, b/2, y, ''); ax.text(b/2 + 0.25, y + 0.05, 's', va='center', **T)
    # радиус — к верхнему правому углу
    c = (b/2 - R, h/2 - R); a = math.radians(45)
    ax.annotate('', (c[0] + R*math.cos(a), c[1] + R*math.sin(a)), c, arrowprops=dict(arrowstyle='->', lw=0.8))
    ax.text(c[0] + 0.15, c[1] + R*0.62, 'R', **T)
    save(fig, ax, path)

def circ(path, D, s):
    fig, ax = plt.subplots(figsize=(5.2, 5.2), dpi=150)
    t = [2*math.pi*k/200 for k in range(201)]
    ax.fill([D/2*math.cos(a) for a in t], [D/2*math.sin(a) for a in t], color='#d9d9d9', ec='k', lw=1.2)
    ax.fill([(D/2 - s)*math.cos(a) for a in t], [(D/2 - s)*math.sin(a) for a in t], color='white', ec='k', lw=1.2)
    axes(ax, D, D)
    dim(ax, -D/2, -D/2 - 1.6, D/2, -D/2 - 1.6, 'D', 0, -0.35)
    for x in (-D/2, D/2): ax.plot([x, x], [-0.2, -D/2 - 1.8], 'k', lw=0.5)
    a = math.radians(40); r1, r2 = D/2 - s, D/2
    dim(ax, r1*math.cos(a), r1*math.sin(a), r2*math.cos(a), r2*math.sin(a), '')
    ax.text(r2*math.cos(a) + 0.2, r2*math.sin(a) + 0.2, 's', **T)
    save(fig, ax, path)

if __name__ == '__main__':
    d = sys.argv[1]
    circ(os.path.join(d, 'Труба круглая.png'), 10, 0.9)
    rect(os.path.join(d, 'Труба квадратная.png'), 10, 10, 0.9, 1.8, True)
    rect(os.path.join(d, 'Труба прямоугольная.png'), 12, 8, 0.9, 1.8, False)
