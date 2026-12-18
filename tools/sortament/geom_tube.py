"""Характеристики труб по номинальной геометрии: круглая (D, s), прямоугольная и квадратная (h, b, s, наружный радиус R,
внутренний r = R - s). Оси: x — параллельна стороне b (Ix — по высоте h), y — параллельна стороне h. Размеры в мм, результат — см.
"""
import math
from geom_angle import section

def rrect(h, b, R, n=400):
    """Скруглённый прямоугольник с центром в начале координат, обход против часовой стрелки."""
    P = []
    for cx, cy, a0 in ((b/2 - R, h/2 - R, 0), (-b/2 + R, h/2 - R, 90), (-b/2 + R, -h/2 + R, 180), (b/2 - R, -h/2 + R, 270)):
        if R <= 0:
            P.append((cx, cy)); continue
        for k in range(n + 1):
            a = math.radians(a0 + 90*k/n)
            P.append((cx + R*math.cos(a), cy + R*math.sin(a)))
    return P

def props_rect(h, b, s, R):
    Ao, _, _, Ixo, Iyo, _ = section(rrect(h, b, R))
    Ai, _, _, Ixi, Iyi, _ = section(rrect(h - 2*s, b - 2*s, max(R - s, 0)))
    A, Ix, Iy = (Ao - Ai)/100, (Ixo - Ixi)/1e4, (Iyo - Iyi)/1e4
    return dict(A=A, m=A*0.785, Ix=Ix, Wx=Ix/(h/20), ix=math.sqrt(Ix/A), Iy=Iy, Wy=Iy/(b/20), iy=math.sqrt(Iy/A))

def props_round(D, s):
    d = D - 2*s
    A = math.pi*(D*D - d*d)/4/100
    I = math.pi*(D**4 - d**4)/64/1e4
    return dict(A=A, m=A*0.785, I=I, W=I/(D/20), i=math.sqrt(I/A))

if __name__ == '__main__':
    print(props_round(57, 3))          # SCAD: A 5,09; I 18,61; W 6,53; m 4,0
    print(props_rect(10, 10, 0.8, 1.2))  # SCAD: A 0,28; I 0,04; W 0,08; m 0,22
    print(props_rect(400, 200, 9, 22.5))  # SCAD: A 101,98; Iy(мин) 7204,17; Iy(макс) 21023,33; m 80,05
