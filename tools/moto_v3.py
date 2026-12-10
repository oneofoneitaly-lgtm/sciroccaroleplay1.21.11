"""Moto da cross / supermotard: telaio, motore, plastiche, forcella separata (sterza)."""
import math
from motore import Model, col, px, q, jitter, flat, edge_dist


def plast(mat, stripe=None, band=None):
    """plastica lucida: bordo scuro, riflesso in alto, grafica obliqua."""
    base = col(mat)
    def paint(p, n, e):
        d = edge_dist(p, e)
        k = 1.0 + jitter(p) + (.10 if (p[1] + p[2]*.25) % 9 > 7.4 else 0)
        c = base
        if stripe and band is not None and band[0] < p[1] - p[2]*.22 < band[1]: c = col(stripe)
        if d < .4: k -= .24
        elif d < .9: k -= .08
        return px(c, q(k))
    return paint


def bike(s):
    R, fa, ra = s["R"], s["fa"], s["ra"]
    c1, c2, c3 = s["color"], s["color2"], s["color3"]
    m = Model(R+2)
    chrome, black, eng, frame = flat("chrome"), flat("black"), flat("engine"), flat(s.get("frame", "dark"))
    sm = s.get("super", False)
    m.g = "Body"
    # serbatoio e convogliatori
    m.prism(-2.8, 2.8, [(10.5, 19), (8.5, 23.4), (4, 24.4), (0, 22.4), (1, 18), (7, 17)], plast(c1))
    m.box(-1.2, 1.2, 24.2, 25.2, 4.6, 6.8, black)
    for sg in (-1, 1):
        m.prism(sg*2.9, sg*4.4, [(15.5, 21.5), (12.5, 24), (7, 23.4), (1, 20), (3.5, 15), (8.5, 12), (11, 15.5)], plast(c1, c2, (14, 17)))
        m.prism(sg*4.4, sg*4.9, [(14, 20.6), (9, 22), (3, 19.4), (6, 15.5), (9.5, 14.6)], plast(c2, c3, (15, 16.6)))
        for i in range(5):                                       # radiatori
            m.box(sg*1.7, sg*3.2, 12+i*1.5, 12.7+i*1.5, 9.4, 10.6, black)
        # fianchetti portanumero
        m.prism(sg*2.4, sg*4.0, [(-2, 20.4), (-17.5, 22.6), (-14, 16.5), (-7, 13.5), (-4, 15)], plast(c2, c1, (22, 26)))
        m.prism(sg*4.0, sg*4.2, [(-7, 19.6), (-13.5, 20.6), (-11.6, 17.4), (-7.6, 16.4)], flat(c3))
    # sella e parafango posteriore a piu' segmenti
    m.prism(-2.5, 2.5, [(3.4, 22.6), (1, 24.2), (-8, 23.6), (-15, 24.4), (-15, 22.6), (-3, 20.6)], flat("black"))
    for z0, z1, y0, y1, w0, w1 in ((-12, -18, 22.4, 24.6, 3.4, 3.2), (-18, -23, 24.6, 25.8, 3.2, 2.6), (-23, -27, 25.8, 26.2, 2.6, 1.8)):
        m.quad((-w0, y0, z0), (w0, y0, z0), (w1, y1, z1), (-w1, y1, z1), plast(c1))
        m.both([(w0, y0, z0), (w1, y1, z1), (w1, y1-1.8, z1), (w0, y0-1.8, z0)], plast(c1))
    m.g = "Lights"
    m.box(-1.4, 1.4, 24.2, 25.6, -26.4, -25.2, flat("red"))
    m.g = "Details"
    # motore: carter, cilindro alettato, testa, coperchi
    m.prism(-3.1, 3.1, [(8, 11), (7, 6.4), (1, 4.6), (-5, 6), (-6, 10), (-2, 12)], eng)
    m.prism(-2.2, 2.2, [(6.5, 11), (9, 17), (3, 18.4), (0, 12)], flat("engine", 1.6))
    for i in range(5):
        y = 12.2+i*1.15; f = 6.6+i*.42
        m.box(-2.9, 2.9, y, y+.4, f-6, f+.7, black)
    cover = s.get("cover", "carbon")
    for sg in (-1, 1):
        m.tube((sg*3.1, 8, .6), 3.0, 0.01, flat(cover))
        m.poly([(sg*3.35, 8+2.9*math.sin(a), .6+2.9*math.cos(a)) for a in [i*math.pi/6 for i in range(12)]], flat(cover))
        m.poly([(sg*3.45, 8+1.1*math.sin(a), .6+1.1*math.cos(a)) for a in [i*math.pi/4 for i in range(8)]], chrome)
        # telaio
        m.beam((sg*1.9, 21.5, 11.5), (sg*2.4, 7, 8.6), 1.2, frame)
        m.beam((sg*1.9, 22.6, 10), (sg*2.6, 18, -3), 1.4, frame)
        m.beam((sg*2.6, 18, -3), (sg*2.6, 8, -6), 1.3, frame)
        m.beam((sg*2.4, 7, 8.6), (sg*2.6, 5, -3), 1.0, frame)
        m.beam((sg*2.0, 20, -2), (sg*1.8, 23, -17), .9, frame)
        # forcellone
        m.prism(sg*1.9, sg*3.0, [(-3, 11), (-4, 8.4), (ra-1.2, R-1), (ra-1.2, R+1.3)], flat(s.get("swing", "silver")))
        # pedane
        m.box(sg*3.0, sg*7.2, 6.6, 7.6, -3.4, -1.4, flat("silver"))
    # catena e corona
    for dy in (1.4, -1.4):
        m.beam((-3.4, 9+dy, -4), (-3.4, R+dy*1.9, ra), .5, flat("dark", rim=False))
    m.poly([(-3.6, R+3.4*math.sin(a), ra+3.4*math.cos(a)) for a in [i*math.pi/8 for i in range(16)]],
           lambda p, n, e: None if 1.2 < math.hypot(p[1]-R, p[2]-ra) < 2.4 and math.atan2(p[1]-R, p[2]-ra) % 1.05 < .6 else px(col(s.get("sprocket", "silver")), 1.0))
    # ammortizzatore posteriore
    m.beam((0, 19, -5), (0, 11, -7.5), 1.6, flat(c3))
    # scarico: collettore curvo e silenziatore
    path = [(2.6, 15.5, 6.5), (3.6, 13, 10), (3.8, 8, 10), (3.8, 6.4, 5), (3.9, 10, -3), (4.2, 15.5, -9)]
    for a, b in zip(path, path[1:]):
        m.beam(a, b, 1.5, flat(s.get("header", "gold")))
    m.prism(3.2, 5.8, [(-8, 15.8), (-9.5, 13), (-23, 19.4), (-22, 22.4), (-12, 19)], flat(s.get("muffler", "silver")))
    m.prism(3.4, 5.6, [(-22.4, 19.3), (-24, 20.2), (-23, 22.4), (-21.4, 21.8)], flat("black"))
    m.box(1.6, 2.4, 3.6, 4.4, -4, 7, black)
    return m


def fork(s):
    R = s["R"]; m = Model(R+2); m.g = "Fork"
    c1, c2 = s["color"], s["color2"]
    stan = flat(s.get("fork", "gold"))
    # asse sterzo inclinato: da (f=0, y=R) a (f=-8, y=28)
    ax = lambda t, du=0.0, df=0.0: (du, R + (28-R)*t, -8.2*t + df)
    for sg in (-1, 1):
        m.beam(ax(0, sg*3.0), ax(.5, sg*3.0), 1.25, flat("chrome", rim=False))
        m.beam(ax(.45, sg*3.0), ax(1.0, sg*3.0), 1.8, stan)
        m.beam(ax(.06, sg*3.0, 1.1), ax(.52, sg*3.0, 1.1), 2.0, plast(c1))       # parasteli
        m.box(sg*2.3, sg*3.8, R-1.2, R+1.2, -1.1, 1.1, flat("dark"))
        # manubrio, manopole, leve, specchi
        m.beam((sg*1.5, 30.6, -9.2), (sg*5.5, 31.2, -9.4), .9, flat("black"))
        m.beam((sg*5.5, 31.2, -9.4), (sg*8.2, 31.0, -9.8), .9, flat("black"))
        m.beam((sg*8.0, 31.0, -9.8), (sg*11.0, 31.0, -10), 1.5, flat("dark"))
        m.beam((sg*7.6, 31.0, -8.8), (sg*10.4, 30.7, -8.2), .45, flat("silver", rim=False))
        if s.get("super"):
            m.beam((sg*7, 31.2, -9.4), (sg*8.5, 34, -9.4), .45, flat("black", rim=False))
            m.box(sg*7.6, sg*10.2, 33.6, 35.4, -9.8, -9.2, flat("black"))
    m.box(-3.9, 3.9, R + (28-R)*.80 - .8, R + (28-R)*.80 + .8, -7.8, -5.4, flat("dark"))
    m.box(-3.9, 3.9, 27.4, 29.0, -9.4, -7.0, flat("silver"))
    m.box(-1.9, 1.9, 29, 31.2, -10, -8.4, flat("dark"))
    m.box(-3.4, 3.4, 30.4, 32.0, -9.9, -8.8, plast(c2))
    # parafango anteriore
    fy = 2*R + 1.2
    segs = ((12.5, 7, fy-.6, fy+1.6, 2.0, 3.0), (7, 0, fy+1.6, fy+2.2, 3.0, 3.4), (0, -8, fy+2.2, fy-.4, 3.4, 2.8))
    for z0, z1, y0, y1, w0, w1 in segs:
        m.quad((-w0, y0, z0), (w0, y0, z0), (w1, y1, z1), (-w1, y1, z1), plast(c1, c2, None))
        m.both([(w0, y0, z0), (w1, y1, z1), (w1+.5, y1-1.1, z1), (w0+.5, y0-1.1, z0)], plast(c1))
    # mascherina portafaro
    if s.get("mask") == "super":
        m.prism(-3.8, 3.8, [(-1.8, 22), (-3.6, 28.5), (-5.8, 31), (-7, 28), (-4.4, 21)], plast(c1, c2, (24, 30)))
        for y in (23.6, 26.2):
            m.poly([(1.6*math.cos(a), y+1.1*math.sin(a), -1.5 - (y-22)*.28) for a in [i*math.pi/5 for i in range(10)]],
                   lambda p, n, e: px(col("lamp" if edge_dist(p, e) > .5 else "black"), 1.0))
    else:
        m.prism(-3.6, 3.6, [(-1.8, 21.5), (-4.6, 29.4), (-6.4, 29), (-4, 20.8)], plast(c2, c1, (22, 24)))
        m.box(-2, 2, 23, 25.6, -2.6, -2.0, flat("lamp"))
    return m
