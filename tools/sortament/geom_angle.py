"""Характеристики уголка по номинальной геометрии: R — внутреннее закругление, r — закругление полок.
Контур — многоугольник с дугами, интегралы по формуле Грина. Размеры на входе — мм, результат — см.
Полка b — по оси X (горизонтальная), полка B — по оси Y (вертикальная); обушок в начале координат."""
import math


def poly(b, t, R, r, n=200, B=None):
    B = b if B is None else B
    P = [(0, 0), (b, 0), (b, t - r)]
    P += [(b - r + r*math.cos(a), t - r + r*math.sin(a)) for a in (math.pi/2*i/n for i in range(1, n))]
    P += [(b - r, t), (t + R, t)]
    P += [(t + R + R*math.cos(a), t + R + R*math.sin(a)) for a in (3*math.pi/2 - math.pi/2*i/n for i in range(1, n))]
    P += [(t, t + R), (t, B - r)]
    P += [(t - r + r*math.cos(a), B - r + r*math.sin(a)) for a in (math.pi/2*i/n for i in range(1, n))]
    P += [(t - r, B), (0, B)]
    return P


def section(P):
    A = Sx = Sy = Ixx = Iyy = Ixy = 0
    for (x0, y0), (x1, y1) in zip(P, P[1:] + P[:1]):
        c = x0*y1 - x1*y0
        A += c/2; Sx += (x0 + x1)*c/6; Sy += (y0 + y1)*c/6
        Ixx += (y0*y0 + y0*y1 + y1*y1)*c/12; Iyy += (x0*x0 + x0*x1 + x1*x1)*c/12
        Ixy += (x0*y1 + 2*x0*y0 + 2*x1*y1 + x1*y0)*c/24
    xc, yc = Sx/A, Sy/A
    return A, xc, yc, Ixx - A*yc*yc, Iyy - A*xc*xc, Ixy - A*xc*yc


def props(b, t, R, r):
    """Равнополочный (для ГОСТ 8509-93)."""
    A, xc, yc, Ix, Iy, Ixy = section(poly(b/10, t/10, R/10, r/10))
    return dict(A=A, z0=xc, Ix=Ix, Ixy=abs(Ixy), Ix0=Ix + abs(Ixy), Iy0=Ix - abs(Ixy))


def props_uneq(B, b, t, R, r):
    """Неравнополочный (ГОСТ 8510-86): B — большая полка (по Y), b — меньшая (по X).
    x0, y0 — расстояния от центра тяжести до наружных граней полок B и b; u — ось минимального момента, tga — тангенс её угла с осью x."""
    P = poly(b/10, t/10, R/10, r/10, B=B/10)
    A, x0, y0, Ix, Iy, Ixy = section(P)
    c = (Ix + Iy)/2; d = math.hypot((Ix - Iy)/2, Ixy)
    Iu = c - d
    al = 0.5*math.atan2(-2*Ixy, Ix - Iy)    # угол главной оси максимума с осью x
    ua = al + math.pi/2                      # ось u (минимум)
    nx, ny = -math.sin(ua), math.cos(ua)     # нормаль к оси u
    # Wu — как в ГОСТ 8510-86: по точке (b, t - r) — начало закругления конца меньшей полки (проверено по SCAD: 53 из 62 совпадают;
    # наибольшее расстояние по контуру с закруглением больше на ~0,7 %)
    du = abs((b/10 - x0)*nx + ((t - r)/10 - y0)*ny)
    return dict(A=A, x0=x0, y0=y0, Ix=Ix, Iy=Iy, Ixy=abs(Ixy), Iu=Iu, Wx=Ix/(B/10 - y0), Wy=Iy/(b/10 - x0),
                Wu=Iu/du, ix=math.sqrt(Ix/A), iy=math.sqrt(Iy/A), iu=math.sqrt(Iu/A), tga=abs(math.tan(al)))


if __name__ == '__main__':
    print(props(100, 10, 12, 4))
    print({k: round(v, 4) for k, v in props_uneq(25, 16, 3, 3.5, 1.2).items()})
    print({k: round(v, 4) for k, v in props_uneq(200, 125, 16, 14, 4.7).items()})
