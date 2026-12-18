"""Характеристики швеллера ГОСТ 8240 по номинальной геометрии. Размеры на входе — мм, результат — см.
h — высота, b — ширина полки, s — толщина стенки, t — толщина полки (у швеллера с уклоном — на расстоянии (b - s)/2
от края полки), R — внутреннее закругление, r — закругление полки, i — уклон внутренних граней полок (0 — параллельные).
Стенка вертикальна, наружная грань стенки — x = 0, ось x — ось симметрии."""
import math
from geom_angle import section


def fillet(P, k, rad, n=60):
    """Заменить вершину k многоугольника дугой радиуса rad, касательной к обоим рёбрам."""
    (x0, y0), (x1, y1), (x2, y2) = P[k - 1], P[k], P[(k + 1) % len(P)]
    u1 = ((x1 - x0), (y1 - y0)); l1 = math.hypot(*u1); u1 = (u1[0]/l1, u1[1]/l1)
    u2 = ((x2 - x1), (y2 - y1)); l2 = math.hypot(*u2); u2 = (u2[0]/l2, u2[1]/l2)
    th = math.acos(max(-1, min(1, -(u1[0]*u2[0] + u1[1]*u2[1]))))   # угол между рёбрами в вершине
    d = rad/math.tan(th/2)
    T1 = (x1 - u1[0]*d, y1 - u1[1]*d); T2 = (x1 + u2[0]*d, y1 + u2[1]*d)
    bx, by = -u1[0] + u2[0], -u1[1] + u2[1]; lb = math.hypot(bx, by)
    C = (x1 + bx/lb*rad/math.sin(th/2), y1 + by/lb*rad/math.sin(th/2))
    a1 = math.atan2(T1[1] - C[1], T1[0] - C[0]); a2 = math.atan2(T2[1] - C[1], T2[0] - C[0])
    da = (a2 - a1 + math.pi) % (2*math.pi) - math.pi
    arc = [(C[0] + rad*math.cos(a1 + da*j/n), C[1] + rad*math.sin(a1 + da*j/n)) for j in range(n + 1)]
    return P[:k] + arc + P[k + 1:]


def poly(h, b, s, t, R, r, i=0.0):
    xm = (b + s)/2                       # где задана толщина полки t
    tt = t - i*(b - xm)                  # толщина у края полки
    ts = t + i*(xm - s)                  # толщина у стенки (без закругления)
    P = [(0, -h/2), (b, -h/2), (b, -h/2 + tt), (s, -h/2 + ts), (s, h/2 - ts), (b, h/2 - tt), (b, h/2), (0, h/2)]
    # вершины 2, 5 — закругление r, 3, 4 — R; с конца, чтобы не сбить номера
    for k, rad in ((5, r), (4, R), (3, R), (2, r)):
        P = fillet(P, k, rad)
    return P


def props(h, b, s, t, R, r, i=0.0):
    P = poly(h/10, b/10, s/10, t/10, R/10, r/10, i)
    A, x0, yc, Ix, Iy, _ = section(P)
    # статический момент половины сечения относительно оси x
    half = [(x, max(y, 0.0)) for x, y in P]
    Ah, _, yh, _, _, _ = section(half)
    return dict(A=A, m=A*0.785, Ix=Ix, Wx=Ix/(h/20), ix=math.sqrt(Ix/A), Sx=Ah*yh, Iy=Iy, Wy=Iy/(b/10 - x0),
                iy=math.sqrt(Iy/A), x0=x0)


if __name__ == '__main__':
    print({k: round(v, 3) for k, v in props(50, 32, 4.4, 7, 6, 2.5, 0.1).items()})
    print({k: round(v, 3) for k, v in props(50, 32, 4.4, 7, 6, 3.5).items()})
