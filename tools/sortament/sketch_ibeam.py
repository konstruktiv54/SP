"""Эскиз двутавра ГОСТ 35087-2024 -> PNG: python -X utf8 sketch_ibeam.py <png>"""
import sys
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from geom_ibeam import poly
T = dict(fontsize=13, style='italic')
AX = dict(color='k', lw=0.8, ls=(0, (8, 3, 2, 3)))
h, b, s, t, r = 10, 7, 0.7, 1.0, 0.8
P = poly(h, b, s, t, r)
fig, ax = plt.subplots(figsize=(6.4, 6.4), dpi=150)
ax.fill(*zip(*P), color='#d9d9d9', ec='k', lw=1.2)

def dim(x1, y1, x2, y2, txt, dx=0, dy=0):
    ax.annotate('', (x1, y1), (x2, y2), arrowprops=dict(arrowstyle='<->', lw=0.8))
    if txt: ax.text((x1 + x2)/2 + dx, (y1 + y2)/2 + dy, txt, ha='center', va='center', **T)

ax.plot([-b/2 - 1, b/2 + 1], [0, 0], **AX); ax.text(b/2 + 1.05, 0.15, 'x', **T)
ax.plot([0, 0], [-h/2 - 1, h/2 + 1.6], **AX); ax.text(0.15, h/2 + 1.5, 'y', **T)
# h и h_w слева
dim(-b/2 - 1.6, -h/2, -b/2 - 1.6, h/2, 'h', -0.4)
for y in (-h/2, h/2): ax.plot([-b/2, -b/2 - 1.8], [y, y], 'k', lw=0.5)
dim(-b/2 - 0.6, -h/2 + t, -b/2 - 0.6, h/2 - t, '$h_w$', -0.45, 1.2)
for y in (-h/2 + t, h/2 - t): ax.plot([-b/2, -b/2 - 0.8], [y, y], 'k', lw=0.5)
# b снизу
dim(-b/2, -h/2 - 1.4, b/2, -h/2 - 1.4, 'b', 0, -0.35)
for x in (-b/2, b/2): ax.plot([x, x], [-h/2, -h/2 - 1.6], 'k', lw=0.5)
# b_w — свес верхней полки, сверху
dim(s/2, h/2 + 0.6, b/2, h/2 + 0.6, '$b_w$', 0, 0.35)
for x in (s/2, b/2): ax.plot([x, x], [h/2 - t, h/2 + 0.8], 'k', lw=0.5)
# t — правый край верхней полки
dim(b/2 + 0.5, h/2 - t, b/2 + 0.5, h/2, ''); ax.text(b/2 + 0.75, h/2 - t/2, 't', va='center', **T)
for y in (h/2 - t, h/2): ax.plot([b/2, b/2 + 0.7], [y, y], 'k', lw=0.5)
# s — стенка ниже оси x
y = -h/4
dim(-s/2, y, s/2, y, ''); ax.text(s/2 + 0.2, y + 0.05, 's', va='center', **T)
ax.annotate('', (-s/2 - r*0.29, -h/2 + t + r*0.29), (-s/2 - r - 0.9, -h/2 + t + r + 0.9), arrowprops=dict(arrowstyle='->', lw=0.8))
ax.text(-s/2 - r - 1.2, -h/2 + t + r + 0.95, 'r', **T)
ax.set_aspect('equal'); ax.axis('off'); fig.tight_layout()
fig.savefig(sys.argv[1], facecolor='white')
