"""Характеристики двутавра по номинальной геометрии. Вход — мм; результат: A см², m кг/м, I см⁴, W, S см³, i мм (как в ГОСТ 35087).
h, b, s, t, r — высота, ширина полки, толщина стенки, толщина полки, радиус сопряжения стенки с полкой;
i — уклон внутренних граней полок (0 — параллельные), t при уклоне — на расстоянии (b - s)/4 от края полки; r2 — закругление края полки."""
import math
from geom_angle import section
from geom_channel import fillet


def poly(h, b, s, t, r, i=0.0, r2=0.0):
    xm = b/2 - (b - s)/4
    tt = t - i*(b/2 - xm)            # у края полки
    ts = t + i*(xm - s/2)            # у стенки
    P = [(-b/2, -h/2), (b/2, -h/2), (b/2, -h/2 + tt), (s/2, -h/2 + ts), (s/2, h/2 - ts), (b/2, h/2 - tt),
         (b/2, h/2), (-b/2, h/2), (-b/2, h/2 - tt), (-s/2, h/2 - ts), (-s/2, -h/2 + ts), (-b/2, -h/2 + tt)]
    for k in (11, 10, 9, 8, 5, 4, 3, 2):     # с конца, чтобы не сбить номера
        rad = r if k in (3, 4, 9, 10) else r2
        if rad > 0:
            P = fillet(P, k, rad)
    return P


def props(h, b, s, t, r, i=0.0, r2=0.0):
    P = poly(h/10, b/10, s/10, t/10, r/10, i, r2/10)
    A, _, _, Ix, Iy, _ = section(P)
    Ah, _, yh, _, _, _ = section([(x, max(y, 0.0)) for x, y in P])   # полусечение y > 0 (рёбра, пересекающие ось, вертикальны)
    Av, xv, _, _, _, _ = section([(max(x, 0.0), y) for x, y in P])   # полусечение x > 0
    return dict(F=A, m=A*0.785, Ix=Ix, Wx=Ix/(h/20), Sx=Ah*yh, ix=10*math.sqrt(Ix/A),
                Iy=Iy, Wy=Iy/(b/20), Sy=Av*xv, iy=10*math.sqrt(Iy/A))


if __name__ == '__main__':
    # 10Б1: F 10,32; m 8,10; Ix 171,01; Wx 34,20; Sx 19,70; ix 40,70; Iy 15,92; Wy 5,79; Sy 4,57; iy 12,42
    print({k: round(v, 3) for k, v in props(100, 55, 4.1, 5.7, 7).items()})
