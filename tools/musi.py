"""Musi e fari specifici per modello."""
import math
import numpy as np
from motore import col, px, flat, edge_dist


def _mesh(c1="black", c2="plastic", step=2.0, h=1.3):
    def paint(p, n, e):
        u, y = p[0], p[1]
        x = (u + (step/2 if int(y/h) % 2 else 0)) % step
        return px(col(c2), 1.5) if x < .5 or (y % h) < .32 else px(col(c1), .9)
    return paint


def _poly(car, pts, paint, dz=.55, frame=None, fw=.8):
    """forma sul muso, speculare se i punti stanno tutti a destra."""
    m, n = car.m, car.nose
    m.poly([(u, y, n+dz) for u, y in pts], paint)
    if frame:
        cu = sum(p[0] for p in pts)/len(pts); cy = sum(p[1] for p in pts)/len(pts)
        inner = []
        for u, y in pts:
            d = max(.1, math.hypot(u-cu, y-cy)); k = max(.2, 1-fw*1.3/d)
            inner.append((cu+(u-cu)*k, cy+(y-cy)*k))
        z = n+dz+.4
        for i in range(len(pts)):
            j = (i+1) % len(pts)
            m.quad((*pts[i], z), (*pts[j], z), (*inner[j], z), (*inner[i], z), flat(frame, rim=False))
            m.quad((*pts[i], z), (*pts[j], z), (*pts[j], n-.1), (*pts[i], n-.1), flat(frame))


def _both(car, pts, paint, **k):
    _poly(car, pts, paint, **k)
    _poly(car, [(-u, y) for u, y in reversed(pts)], paint, **k)


def _side_intakes(car, wn, yl, inner, top, frame="gloss"):
    _both(car, [(inner, top), (wn-.4, top-1.2), (wn-.9, yl+.5), (inner+.8, yl+.5)], _mesh(), dz=.5, frame=frame, fw=.5)


def audi(car, P, wn, ny, yl):
    gw = car.s.get("gw", 8.6); top = ny-.2; bot = yl+.7; mid = top-(top-bot)*.34
    def honey(p, n, e):
        u, y = p[0], p[1]
        x = (u + (1.3 if int(y/1.5) % 2 else 0)) % 2.6
        return px(col("silver"), .62) if x < .55 or (y % 1.5) < .4 else px(col("black"), .85)
    _poly(car, [(-gw*.7, top), (gw*.7, top), (gw, mid), (gw*.74, bot), (-gw*.74, bot), (-gw, mid)], honey, frame="silver", fw=.95)
    _side_intakes(car, wn, yl, gw+.5, yl+5.4)


def m4(car, P, wn, ny, yl):
    top = ny-.1; bot = yl+3.2
    def bars(p, n, e):
        return px(col("silver"), .75) if (p[1] % 2.1) < .55 else px(col("black"), .85)
    _both(car, [(.5, top), (4.8, top), (6.4, top-2.4), (5.6, bot+1), (4.2, bot-1.2), (1.4, bot-1.2), (.5, bot)], bars, frame="silver", fw=.85)
    _side_intakes(car, wn, yl, 6.8, yl+5)


def m2(car, P, wn, ny, yl):
    top = ny-.8; bot = yl+3.4
    def bars(p, n, e):
        return px(col("silver"), .75) if (p[1] % 1.9) < .5 else px(col("black"), .85)
    _both(car, [(.5, top), (6.2, top), (7.2, top-1.2), (7.0, bot+1), (5.8, bot), (1.4, bot), (.5, bot+1)], bars, frame="silver", fw=.9)
    _side_intakes(car, wn, yl, 8.2, yl+6, "plastic")


def m5(car, P, wn, ny, yl):
    top = ny-.2; bot = yl+3.6
    def bars(p, n, e):
        return px(col("chrome"), .95) if (p[0] % 1.7) < .5 else px(col("black"), .85)
    _both(car, [(.45, top), (6.4, top), (8.0, top-1.8), (6.6, bot), (1.6, bot), (.45, bot+1.2)], bars, frame="chrome", fw=.8)
    _side_intakes(car, wn, yl, 8.2, yl+4.6)


def lambo(car, P, wn, ny, yl):
    top = car.s.get("intop", ny-1.2)
    _both(car, [(3.6, yl+2.6), (wn*.62, top), (wn-.3, top-.4), (wn-.9, yl+.4), (4.6, yl+.4)], _mesh(), dz=.5, frame="carbon", fw=.8)
    car.m.beam((wn*.5, yl+.8, car.nose+1.1), (wn-1, (yl+top)/2+.6, car.nose+1.1), .9, flat("carbon"))
    car.m.beam((-wn*.5, yl+.8, car.nose+1.1), (-wn+1, (yl+top)/2+.6, car.nose+1.1), .9, flat("carbon"))
    _poly(car, [(-3.0, yl+2.4), (3.0, yl+2.4), (3.8, yl+.4), (-3.8, yl+.4)], _mesh(), dz=.5)


def ferrari(car, P, wn, ny, yl):
    top = yl+4.9
    _poly(car, [(-8.8, top-.2), (-5, top+.4), (5, top+.4), (8.8, top-.2), (6.6, yl+.5), (-6.6, yl+.5)], _mesh(c2="silver", step=1.8, h=1.2), frame="gloss", fw=.6)
    _both(car, [(9.6, top-.4), (wn-.5, top+1.2), (wn-1, yl+.6), (8.4, yl+.6)], _mesh(), dz=.5, frame="carbon", fw=.5)
    # S-duct sul cofano
    n = car.nose
    car.m.poly([car.surf(-4.6, n-2.2), car.surf(4.6, n-2.2), car.surf(2.4, n-6), car.surf(-2.4, n-6)],
               lambda p, nn, e: px(col("black"), 1.0))
    car.m.beam(car.surf(-4.8, n-2, .6), car.surf(4.8, n-2, .6), .7, flat(car.s["color"]))


def mclaren(car, P, wn, ny, yl):
    _both(car, [(5.2, ny-.5), (wn-.5, ny-.2), (wn-.8, yl+.6), (7.6, yl+.6)], _mesh(), dz=.5, frame="gloss", fw=.7)
    _poly(car, [(-4.6, yl+2.2), (4.6, yl+2.2), (5.8, yl+.4), (-5.8, yl+.4)], _mesh(), dz=.5)
    car.m.poly([(-5, yl+.1, car.nose+2.4), (5, yl+.1, car.nose+2.4), (8, yl+.1, car.nose-1), (-8, yl+.1, car.nose-1)], flat("carbon"))


def bugatti(car, P, wn, ny, yl):
    top = ny+1.4; bot = yl+.5; r = 5.6; cy = top-r
    arc = [(r*math.cos(a), cy + r*math.sin(a)) for a in [math.pi*i/8 for i in range(9)]]
    pts = arc + [(-r*1.02, cy-2.0), (-4.2, bot), (4.2, bot), (r*1.02, cy-2.0)]
    def mesh(p, n, e):
        u, y = p[0], p[1]
        return px(col("silver"), .8) if ((u+y) % 1.7) < .4 or ((u-y) % 1.7) < .4 else px(col("black"), .8)
    _poly(car, pts, mesh, dz=.8, frame="chrome", fw=1.25)
    car.m.box(-.8, .8, top-3.2, top-1.8, car.nose+1.2, car.nose+1.5, flat("red"))
    _both(car, [(7.2, yl+5.0), (wn-.6, yl+5.6), (wn-1.2, yl+.6), (6.2, yl+.6)], _mesh(), dz=.5, frame="gloss", fw=.6)


def r34(car, P, wn, ny, yl):
    top = ny-.5
    _poly(car, [(-6.0, top), (6.0, top), (5.2, top-2.2), (-5.2, top-2.2)], _mesh(c2="silver", step=1.5, h=1.0), frame="gloss", fw=.4)
    def cooler(p, n, e):
        u, y = p[0], p[1]
        return px(col("silver"), .85) if (u % 1.2) < .45 and y < yl+4.6 else px(col("black"), .85)
    _poly(car, [(-7.4, yl+5.6), (7.4, yl+5.6), (8.2, yl+.6), (-8.2, yl+.6)], cooler, frame="plastic", fw=.5)
    _both(car, [(9.4, yl+4.8), (wn-.7, yl+4.8), (wn-1.1, yl+1.4), (9.8, yl+1.4)], _mesh(), dz=.5, frame="gloss", fw=.5)


def alfa(car, P, wn, ny, yl):
    top = ny+.2
    def honey(p, n, e):
        u, y = p[0], p[1]
        x = (u + (.9 if int(y/1.2) % 2 else 0)) % 1.8
        return px(col("silver"), .8) if x < .45 or (y % 1.2) < .35 else px(col("black"), .85)
    _poly(car, [(-4.6, top-.6), (-1.6, top), (1.6, top), (4.6, top-.6), (3.2, top-3.6), (0, yl+2.4), (-3.2, top-3.6)], honey, dz=.7, frame="chrome", fw=.8)
    _both(car, [(6.0, yl+4.2), (wn-.7, yl+5.0), (wn-1.2, yl+.8), (5.2, yl+.8)], _mesh(), dz=.5, frame="gloss", fw=.5)


def volvo(car, P, wn, ny, yl):
    top = ny-.4
    def bars(p, n, e):
        return px(col("chrome"), .9) if (p[0] % 1.3) < .45 else px(col("black"), .85)
    _poly(car, [(-6.4, top), (6.4, top), (5.6, yl+3.4), (-5.6, yl+3.4)], bars, dz=.6, frame="chrome", fw=.7)
    car.m.beam((-5.4, yl+3.8, car.nose+1.15), (5.4, top-.4, car.nose+1.15), .8, flat("chrome", rim=False))
    _both(car, [(8.6, yl+4.4), (wn-.7, yl+4.8), (wn-1.1, yl+.8), (9.0, yl+.8)], _mesh(), dz=.5, frame="gloss", fw=.5)


def vanmerc(car, P, wn, ny, yl):
    """mascherina alta e larga a lamelle, tipica dei furgoni."""
    top = ny-.2; bot = ny-8.4
    gw = car.s.get("gw", 8.4)
    def slats(p, n, e):
        return px(col("chrome"), .95) if (p[1] % 2.1) < .7 else px(col("black"), .85)
    _poly(car, [(-gw, top), (gw, top), (gw*.82, bot), (-gw*.82, bot)], slats, dz=.6, frame="chrome", fw=.9)
    car.m.poly([(1.5*math.cos(a), (top+bot)/2 + 1.5*math.sin(a), car.nose+1.4) for a in [i*math.pi/6 for i in range(12)]], flat("chrome"))
    _poly(car, [(-gw*.9, bot-1.2), (gw*.9, bot-1.2), (gw*.8, yl+.6), (-gw*.8, yl+.6)], _mesh(), dz=.5, frame="plastic", fw=.6)
    _both(car, [(gw+.8, yl+4.4), (wn-.7, yl+4.4), (wn-1.1, yl+1), (gw+1.2, yl+1)], _mesh(), dz=.5, frame="plastic", fw=.5)


def panda(car, P, wn, ny, yl):
    """fari a quadrato stondato agli angoli, feritoia sottile in alto e bocca bassa trapezoidale."""
    top = ny-.3; h = 5.2; larg = 5.6
    def faro(p, nn, e):
        u, y = abs(p[0]), p[1]
        if edge_dist(p, e) < .45: return px(col("black"), 1.0)
        du, dy = u-(wn-larg/2-.6), y-(top-h/2)
        r = math.hypot(du, dy)
        if r < 1.15: return px(col("lamp"), 1.0)
        if r < 1.75: return px(col("gloss"), 1.2)
        if y < top-h+1.2 and u > wn-2.8: return px(col("orange"), 1.0)
        return px(col("silver"), 1.05 if y > top-h/2 else .9)
    a, b = wn-larg-.6, wn-.5
    _both(car, [(a+1.2, top), (b-1.0, top), (b, top-1.2), (b, top-h+1.2), (b-1.2, top-h), (a+1.0, top-h), (a, top-h+1.4), (a, top-1.6)], faro, dz=.7)
    _poly(car, [(-wn+larg+2.0, top-1.0), (wn-larg-2.0, top-1.0), (wn-larg-2.6, top-2.8), (-wn+larg+2.6, top-2.8)], _mesh(), dz=.6, frame="chrome", fw=.4)
    # scudo paraurti nero con bocca
    _poly(car, [(-wn+1.6, top-h-1.2), (wn-1.6, top-h-1.2), (wn-2.6, yl+.4), (-wn+2.6, yl+.4)], flat("plastic"), dz=.4)
    _poly(car, [(-6.4, yl+4.2), (6.4, yl+4.2), (5.0, yl+1.0), (-5.0, yl+1.0)], _mesh(), dz=.8, frame="gloss", fw=.5)
    _both(car, [(8.4, yl+3.2), (wn-2.4, yl+3.2), (wn-2.8, yl+1.4), (8.8, yl+1.4)], flat("lamp"), dz=.9)


def vclasse(car, P, wn, ny, yl):
    """muso moderno: grande mascherina cromata, fari affilati con firma LED, prese laterali."""
    gw = car.s.get("gw", 8.4); top = ny-.1; bot = ny-8.6
    def lame(p, n, e):
        if edge_dist(p, e) < .35: return px(col("black"), 1.0)
        t = (top - p[1]) % 2.4
        if t < .45: return px(col("chrome"), 1.15)
        if t < .85: return px(col("silver"), .8)
        return px(col("black"), .8 if int(p[0]*1.6 + p[1]) % 2 else 1.5)
    _poly(car, [(-gw, top), (gw, top), (gw+.9, top-3.0), (gw*.74, bot), (-gw*.74, bot), (-gw-.9, top-3.0)], lame, dz=.7, frame="chrome", fw=1.0)
    cy = (top+bot)/2 + .3
    for r, paint, dz in ((2.4, flat("chrome"), 1.5), (1.8, flat("black"), 1.65), (.8, flat("silver"), 1.8)):
        car.m.poly([(r*math.cos(i*math.pi/8), cy + r*math.sin(i*math.pi/8), car.nose+dz) for i in range(16)], paint)
    def faro(p, n, e):
        u, y = abs(p[0]), p[1]
        if edge_dist(p, e) < .4: return px(col("black"), 1.0)
        led = top - .9 - max(0, u-(wn-3.0))*.35
        if y > led: return px(col("lamp"), 1.15)
        for c in (gw+2.9, wn-2.9):
            r = math.hypot(u-c, y-(top-2.3))
            if r < .85: return px(col("lamp"), 1.0)
            if r < 1.35: return px(col("silver"), 1.0)
        return px(col("gloss"), 1.2)
    _both(car, [(gw+.9, top-.1), (wn-.4, top+.3), (wn-.2, top-2.0), (wn-1.8, top-3.5), (gw+1.6, top-3.1)], faro, dz=.8)
    _both(car, [(gw+.8, top+.15), (wn-.6, top+.55), (wn-.6, top+1.05), (gw+.8, top+.65)], flat("chrome", rim=False), dz=.9)
    # presa centrale bassa, prese laterali a L e lama cromata
    _poly(car, [(-gw*.95, bot-1.3), (gw*.95, bot-1.3), (gw*.8, yl+1.2), (-gw*.8, yl+1.2)], _mesh(), dz=.5, frame="gloss", fw=.5)
    _both(car, [(wn-4.6, bot+.4), (wn-.6, bot+.9), (wn-1.0, yl+.9), (gw+.4, yl+.9), (gw+.9, yl+2.8), (wn-4.0, yl+3.0)], _mesh(), dz=.6, frame="gloss", fw=.6)
    _poly(car, [(-wn+1.2, yl+.9), (wn-1.2, yl+.9), (wn-1.8, yl+.2), (-wn+1.8, yl+.2)], flat("chrome", rim=False), dz=1.0)


NOSES = dict(vclasse=vclasse, panda=panda, vanmerc=vanmerc, alfa=alfa, volvo=volvo, audi=audi, m4=m4, m2=m2, m5=m5, lambo=lambo, ferrari=ferrari, mclaren=mclaren, bugatti=bugatti, r34=r34)


# ------------------------------------------------------------------ fari
def _hoodlamp(car, st, paint, rim="gloss"):
    """faro appoggiato sul cofano a fettine (segue la curva): stazioni (distanza dal muso, rientro esterno, rientro interno)."""
    rows = []
    for d, ao, ai in st:
        f = car.nose-d; w = car.w(f)
        rows.append([car.surf(w-(ao+(ai-ao)*t), f, .55) for t in (0, .34, .67, 1)])
    for r0, r1 in zip(rows, rows[1:]):
        for k in range(3):
            car.m.both([r0[k], r0[k+1], r1[k+1], r1[k]], paint)
        for k in (0, 3):
            p0, p1 = r0[k], r1[k]
            car.m.both([p0, p1, (p1[0], p1[1]-1.0, p1[2]), (p0[0], p0[1]-1.0, p0[2])], flat(rim, rim=False))


def _lens(car, p, d, ao, ai):
    """bordo scuro attorno al faro: True se il punto e' sul contorno."""
    a = car.w(p[2]) - abs(p[0])
    return a < ao+.4 or a > ai-.4 or d < .55


def _interp(st, d):
    ds = [r[0] for r in st]
    return float(np.interp(d, ds, [r[1] for r in st])), float(np.interp(d, ds, [r[2] for r in st]))


def lamp_lambo(car):
    """lama appuntita con firma LED a Y."""
    n = car.nose; ny = car.hood[0][1]; wn = car.w(n)
    st = [(.3, .9, 7.8), (2.5, 1.0, 6.6), (5.0, 1.4, 5.4), (8.5, 2.2, 3.4)]
    def paint(p, nn, e):
        d = n - p[2]; ao, ai = _interp(st, d); a = car.w(p[2]) - abs(p[0])
        if _lens(car, p, d, ao, ai): return px(col("black"), 1.0)
        mid = ao + (ai-ao)*.5
        if abs(a - (ao+1.1)) < .55 or (d < 4.5 and abs(a - (mid + d*.25)) < .55) or (d < 1.7 and a > mid): return px(col("drl"), 1.0)
        return px(col("gloss"), 1.35)
    _hoodlamp(car, st, paint)
    car.m.both([(wn-8, ny-.7, n+.5), (wn-.8, ny+.2, n+.5), (wn-1.4, ny-1.8, n+.5), (wn-6.6, ny-1.7, n+.5)],
               lambda p, nn, e: px(col("drl"), 1.0) if abs(p[1]-(ny-.8)) < .45 else px(col("gloss"), 1.2))


def lamp_ferrari(car):
    """goccia allungata sul parafango, LED a L."""
    n = car.nose; ny = car.hood[0][1]; wn = car.w(n)
    st = [(.4, 1.2, 5.6), (3.0, 1.0, 5.4), (7.0, 1.2, 4.6), (11.5, 2.0, 3.2)]
    def paint(p, nn, e):
        d = n - p[2]; ao, ai = _interp(st, d); a = car.w(p[2]) - abs(p[0])
        if _lens(car, p, d, ao, ai): return px(col("black"), 1.0)
        if abs(a - (ao+1.1)) < .65 or abs(d-2.4) < .65: return px(col("drl"), 1.0)
        return px(col("lamp"), 1.0) if math.hypot(a-(ao+2.6), (d-6)*.6) < 1.0 else px(col("gloss"), 1.35)
    _hoodlamp(car, st, paint, car.s["color"])
    car.m.both([(wn-5.6, ny-.2, n+.5), (wn-1.2, ny+.1, n+.5), (wn-1.6, ny-1.6, n+.5), (wn-4.8, ny-1.7, n+.5)],
               lambda p, nn, e: px(col("drl"), 1.0) if abs(p[1]-(ny-.6)) < .45 else px(col("gloss"), 1.2))


def lamp_mclaren(car):
    """orbita scura profonda con virgola LED."""
    n = car.nose; ny = car.hood[0][1]; wn = car.w(n)
    st = [(.3, .8, 7.6), (3.0, .9, 7.4), (6.5, 1.5, 6.4), (10.5, 2.6, 4.4)]
    def paint(p, nn, e):
        d = n - p[2]; ao, ai = _interp(st, d); a = car.w(p[2]) - abs(p[0])
        if a < ao+.5 or a > ai-.5: return px(col(car.s["color"]), 1.22)
        if abs(a-(ao+1.4)) < .55: return px(col("drl"), 1.0)
        return px(col("black"), 2.2 if math.hypot(a-(ao+3.6), (d-3.5)*.7) < 1.1 else .8)
    _hoodlamp(car, st, paint, "carbon")
    car.m.both([(wn-7.4, ny+.1, n+.6), (wn-1.0, ny+.4, n+.6), (wn-2.2, ny-2.6, n+.6), (wn-6.0, ny-2.4, n+.6)],
               lambda p, nn, e: px(col("drl"), 1.0) if abs(p[1]-(ny-.5)) < .45 else px(col("black"), 1.0))


LAMPS = dict(lambo=lamp_lambo, ferrari=lamp_ferrari, mclaren=lamp_mclaren)
