"""Moto: ogni modello ha plastiche, motore, scarico e mascherina propri. Forcella separata (sterza)."""
import math
from motore import Model, col, px, q, jitter, flat, edge_dist


def plast(mat, stripe=None, band=None, slope=.22):
    """plastica lucida: bordo scuro, riflesso in alto, grafica obliqua."""
    base = col(mat)
    def paint(p, n, e):
        d = edge_dist(p, e)
        k = 1.0 + jitter(p) + (.10 if (p[1] + p[2]*.25) % 9 > 7.4 else 0)
        c = base
        if stripe and band is not None and band[0] < p[1] - p[2]*slope < band[1]: c = col(stripe)
        if d < .4: k -= .24
        elif d < .9: k -= .08
        return px(c, q(k))
    return paint


# Profili di fiancata: lista di (f, y). "c1/c2/c3" = colori della moto.
MODELS = {
 # 125 due tempi austriaca: spigolosa, snella, convogliatore a punta
 "ktm125": dict(
    tank=[(10, 19), (8, 23), (4, 24), (0, 22.2), (1, 18), (6.5, 17)],
    shroud=[(16.5, 20.5), (12, 24.6), (6, 22.8), (0, 20.2), (4, 17), (7, 11.5), (10, 15.5)],
    graphic=[(14.5, 20.6), (9, 22.2), (4, 19.4), (8, 14), (9.6, 17.6)],
    side=[(-2.5, 20.4), (-18, 23.2), (-15.5, 17.4), (-9, 14.2), (-4.5, 15.6)],
    plate=[(-7, 19.8), (-14.5, 21.4), (-12.5, 17.8), (-7.8, 16.2)],
    rear=((-12, -19, 22.4, 24.8, 3.0, 2.8), (-19, -25, 24.8, 27.4, 2.8, 1.8), (-25, -29, 27.4, 27.8, 1.8, .7)),
    seat=[(3.4, 22.4), (1, 23.8), (-8, 23.4), (-15, 24.6), (-15, 22.8), (-3, 20.8)], seatc="26272b",
    engine="2t", pipe="silver", front="duck", mask="ktm"),
 # 125 due tempi giapponese: linee a cuneo, parafanghi lunghi e tondi
 "yz125": dict(
    tank=[(10, 19), (8.5, 22.6), (4.5, 24), (0, 22.4), (1, 18), (6.5, 17)],
    shroud=[(13.5, 22.8), (8, 24.8), (1, 21), (3, 15.5), (11, 13), (15.5, 17.5)],
    graphic=[(12.5, 22), (6, 22.4), (2.5, 19), (10, 15), (13.5, 18.2)],
    side=[(-1.5, 21), (-12, 23), (-19, 22), (-12, 15.5), (-3.5, 13.8)],
    plate=[(-6, 20.4), (-13, 21.2), (-15.5, 20), (-10.5, 16.4), (-6.5, 16)],
    rear=((-11, -18, 22.2, 23.8, 3.4, 3.4), (-18, -24, 23.8, 24.2, 3.4, 3.0), (-24, -28, 24.2, 23.4, 3.0, 1.6)),
    seat=[(4.4, 22.6), (1.5, 24), (-9, 23), (-16, 23.8), (-16, 22.2), (-3, 20.4)], seatc="1a45b4",
    engine="2t", pipe="gold", front="long", mask="round"),
 # 450 quattro tempi: grossa, convogliatori avvolgenti, doppio silenziatore
 "crf450": dict(
    tank=[(11, 19), (9.5, 24), (4, 25.4), (-1, 22.8), (1, 18), (8, 17)],
    shroud=[(17.5, 22.5), (11, 25.8), (4, 23.6), (-1, 21), (2, 16), (7, 10), (13, 11.5), (14, 18)],
    graphic=[(16, 22), (9, 23.4), (3, 20.4), (6, 17.6), (13, 19)],
    side=[(-3, 21.4), (-12, 22.8), (-19, 23.8), (-17, 18), (-8, 12.8), (-4, 15)],
    plate=[(-8, 20.8), (-15.5, 22.2), (-14.6, 18.6), (-9, 15.4)],
    rear=((-12, -18, 22.8, 24.4, 3.6, 3.6), (-18, -23, 24.4, 25.6, 3.6, 3.4), (-23, -26, 25.6, 24.4, 3.4, 2.6)),
    seat=[(4, 23.2), (1, 25), (-8, 24), (-14, 24.8), (-14, 22.8), (-3, 20.8)], seatc="26272b",
    engine="4t", pipe="silver", front="wide", mask="crf"),
 # 690 supermotard: serbatoio alto, codino sottile, scarico sotto sella
 "ktm690": dict(
    tank=[(12, 19), (9, 24.6), (3, 26), (-3, 23), (-1, 18), (8, 16.5)],
    shroud=[(15, 23.4), (9, 25.6), (0, 23.4), (-3, 20), (4, 17.5), (9, 12.5), (13, 17)],
    graphic=[(13.5, 22.6), (7, 23.8), (1, 21.6), (6, 18), (10.5, 18.6)],
    side=[(-4, 21.4), (-16, 23.4), (-24, 26.2), (-18, 21), (-8, 17), (-5, 17.4)],
    plate=[(-10, 21.6), (-18, 23.8), (-16, 21.2), (-10.5, 19.4)],
    rear=((-14, -20, 23.2, 25.2, 2.8, 2.4), (-20, -25, 25.2, 27, 2.4, 1.6)),
    seat=[(1, 23.6), (-2, 24.6), (-9, 23.8), (-18, 25.6), (-18, 23.8), (-4, 21)], seatc="1b1c20",
    engine="big", pipe="carbon", front="short", mask="super"),
}


def bike(s):
    R, fa, ra = s["R"], s["fa"], s["ra"]
    M = MODELS[s["model"]]
    c1, c2, c3 = s["color"], s["color2"], s["color3"]
    m = Model(R+2)
    chrome, black, eng, frame = flat("chrome"), flat("black"), flat("engine"), flat(s.get("frame", "dark"))
    sm = s.get("super", False)
    four = M["engine"] != "2t"
    wide = {"ktm125": 4.1, "yz125": 4.3, "crf450": 5.0, "ktm690": 4.6}[s["model"]]
    m.g = "Body"
    m.prism(-2.6, 2.6, M["tank"], plast(c1))
    m.box(-1.2, 1.2, M["tank"][2][1]-.2, M["tank"][2][1]+.9, 3.4, 5.6, black)
    for sg in (-1, 1):
        m.prism(sg*2.7, sg*wide, M["shroud"], plast(c1))
        m.prism(sg*wide, sg*(wide+.45), M["graphic"], plast(c2, c3, (14.5, 16.4)))
        for i in range(5):                                       # radiatori
            m.box(sg*1.7, sg*3.2, 12+i*1.5, 12.7+i*1.5, 9.4, 10.6, black)
        m.prism(sg*2.3, sg*3.9, M["side"], plast(s.get("sidec", c1)))
        m.prism(sg*3.9, sg*4.25, M["plate"], plast(s.get("platec", c2)))
        m.prism(sg*4.25, sg*4.4, [(f*.55+M["plate"][0][0]*.45, y*.55+19*.45) for f, y in M["plate"]], flat(c3))
    m.prism(-2.4, 2.4, M["seat"], flat(M["seatc"]))
    for z0, z1, y0, y1, w0, w1 in M["rear"]:
        m.quad((-w0, y0, z0), (w0, y0, z0), (w1, y1, z1), (-w1, y1, z1), plast(s.get("rearc", c1)))
        m.both([(w0, y0, z0), (w1, y1, z1), (w1, y1-1.9, z1), (w0, y0-1.9, z0)], plast(s.get("rearc", c1)))
    tz, ty = M["rear"][-1][1], M["rear"][-1][3]
    m.g = "Lights"
    m.box(-1.2, 1.2, ty-2.0, ty-.7, tz-.2, tz+1.2, flat("red"))
    if sm:                                                       # portatarga e frecce
        m.beam((0, ty-2.2, tz+2), (0, ty-7, tz-1), 1.2, flat("plastic"))
        m.box(-2.6, 2.6, ty-9.6, ty-6.4, tz-1.8, tz-1.2, flat("plate"))
        for sg in (-1, 1):
            m.beam((sg*.5, ty-5.6, tz+.2), (sg*4.2, ty-5.6, tz-.6), .6, black)
            m.box(sg*3.6, sg*4.8, ty-6.2, ty-5.0, tz-1.2, tz+.2, flat("orange"))
    m.g = "Details"
    # motore: piccolo sul 2 tempi, alto e largo sul 4 tempi
    w = 3.9 if M["engine"] == "big" else 3.3 if four else 2.5
    case = [(8, 11), (7, 6.4), (1, 4.6), (-5, 6), (-6, 10), (-2, 12)]
    m.prism(-w, w, case if four else [(f*.85, 4.6+(y-4.6)*.92) for f, y in case], eng)
    head = [(6.5, 11), (9, 17), (3, 18.4), (0, 12)] if four else [(5.6, 10.8), (7.4, 14.6), (3, 15.8), (1, 11.4)]
    m.prism(-w+.9, w-.9, head, flat("engine", 1.6))
    nfin, base = (5, 12.2) if four else (7, 10.8)
    for i in range(nfin):
        y = base+i*(1.15 if four else .62); f = 6.2+i*.4
        m.box(-w+(.4 if four else .3), w-(.4 if four else .3), y, y+(.4 if four else .22), f-(6 if four else 4.4), f+.6, black)
    cover = s.get("cover", "carbon")
    for sg in (-1, 1):
        r = 3.1 if four else 2.4
        m.poly([(sg*(w+.25), 8+r*math.sin(a), .6+r*math.cos(a)) for a in [i*math.pi/6 for i in range(12)]], flat(cover))
        m.poly([(sg*(w+.35), 8+1.1*math.sin(a), .6+1.1*math.cos(a)) for a in [i*math.pi/4 for i in range(8)]], chrome)
        # telaio: trave grossa in alluminio sulla 450 e sulla YZ, traliccio sulle altre
        thick = 2.1 if s["model"] in ("crf450", "yz125") else 1.2
        m.beam((sg*1.9, 21.5, 11.5), (sg*2.4, 7, 8.6), 1.2, frame)
        m.beam((sg*1.9, 22.6, 10), (sg*2.6, 17, -3), thick, frame)
        m.beam((sg*2.6, 18, -3), (sg*2.6, 8, -6), 1.3, frame)
        m.beam((sg*2.4, 7, 8.6), (sg*2.6, 5, -3), 1.0, frame)
        m.beam((sg*2.0, 20, -2), (sg*1.8, 23, -17), .9, frame)
        if s["model"] in ("ktm125", "ktm690"):
            m.beam((sg*2.0, 21.8, 9), (sg*2.4, 9, -2), .8, frame)
        m.prism(sg*1.9, sg*3.0, [(-3, 11), (-4, 8.4), (ra-1.2, R-1), (ra-1.2, R+1.3)], flat(s.get("swing", "silver")))
        m.box(sg*w, sg*7.2, 6.6, 7.6, -3.4, -1.4, flat("silver"))
    # catena, corona, ammortizzatore
    for dy in (1.4, -1.4):
        m.beam((-3.4, 9+dy, -4), (-3.4, R+dy*1.9, ra), .5, flat("dark", rim=False))
    m.poly([(-3.6, R+3.4*math.sin(a), ra+3.4*math.cos(a)) for a in [i*math.pi/8 for i in range(16)]],
           lambda p, n, e: None if 1.2 < math.hypot(p[1]-R, p[2]-ra) < 2.4 and math.atan2(p[1]-R, p[2]-ra) % 1.05 < .6 else px(col(s.get("sprocket", "silver")), 1.0))
    m.beam((0, 19, -5), (0, 11, -7.5), 1.6, flat(s.get("shock", c3)))
    pipe = flat(M["pipe"])
    def tube_path(path, sizes, paint):
        for a, b, sz in zip(path, path[1:], sizes):
            m.beam(a, b, sz, paint)
    if M["engine"] == "2t":          # pancia di espansione davanti al motore + silenziatore corto
        tube_path([(1.6, 13, 7), (3.0, 11.5, 11), (3.6, 7.6, 10), (3.9, 7, 5), (4.0, 10.5, 0), (4.0, 15, -7), (4.0, 18, -13)],
                  (1.6, 2.6, 3.6, 3.4, 2.4, 1.3), pipe)
        m.prism(3.0, 5.2, [(-12.5, 19), (-13.5, 16.6), (-23, 21), (-22, 23.4)], flat("silver" if s["model"] == "yz125" else "black"))
        m.prism(3.4, 4.8, [(-22.4, 21), (-24.4, 22), (-23.6, 23.4), (-22, 22.8)], black)
    elif sm:                         # collettore e silenziatore alto sotto il codino
        tube_path([(2.6, 15.5, 6.5), (3.6, 12, 10), (3.8, 6.4, 7), (3.9, 8, -1), (4.2, 15, -8), (4.2, 19, -12)], (1.5,)*5, flat("silver"))
        m.prism(2.9, 6.2, [(-9.5, 20.4), (-11, 16.6), (-24, 21.4), (-22.5, 25)], pipe)
        m.prism(3.3, 5.8, [(-22.8, 21.8), (-24.8, 23), (-24, 25), (-22, 24.2)], flat("silver"))
        m.prism(-3.4, 3.4, [(8.5, 5), (6, 2.8), (-4, 3.2), (-5, 5)], plast(c2))          # puntale
    else:                            # quattro tempi: collettore cromato e due silenziatori grossi
        tube_path([(2.6, 15.5, 6.5), (3.8, 13, 10), (4.0, 8, 10), (4.0, 6.4, 5), (4.1, 10, -3), (4.4, 15.5, -9)], (1.8,)*5, flat("gold"))
        for sg in (-1, 1):
            m.prism(sg*3.0, sg*5.8, [(-8, 17.4), (-9.5, 13.6), (-24, 19.6), (-23, 23.4), (-12, 20)], pipe)
            m.prism(sg*3.4, sg*5.4, [(-23.4, 20), (-25.4, 21), (-24.6, 23), (-22.6, 22.6)], black)
    m.box(1.6, 2.4, 3.6, 4.4, -4, 7, black)
    return m


FRONT = {   # parafango anteriore: (z0, z1, dy0, dy1, w0, w1)
 "duck":  ((15, 9, -1.0, 1.6, .8, 2.6), (9, 1, 1.6, 2.6, 2.6, 3.0), (1, -8, 2.6, -.4, 3.0, 2.4)),
 "long":  ((16, 10, .8, 2.0, 2.0, 2.8), (10, 1, 2.0, 2.2, 2.8, 3.2), (1, -9, 2.2, -1.2, 3.2, 3.0)),
 "wide":  ((13, 8, -.8, 1.4, 2.6, 4.0), (8, 0, 1.4, 2.4, 4.0, 4.2), (0, -8, 2.4, -.2, 4.2, 3.4)),
 "short": ((8, 4, -1.4, .2, 2.6, 3.4), (4, -3, .2, .8, 3.4, 3.8), (-3, -8, .8, -1.2, 3.8, 3.0)),
}


def fork(s):
    R = s["R"]; m = Model(R+2); m.g = "Fork"
    M = MODELS[s["model"]]
    c1, c2 = s["color"], s["color2"]
    stan = flat(s.get("fork", "gold"))
    ax = lambda t, du=0.0, df=0.0: (du, R + (28-R)*t, -8.2*t + df)     # asse sterzo inclinato
    for sg in (-1, 1):
        m.beam(ax(0, sg*3.0), ax(.5, sg*3.0), 1.25, flat("chrome", rim=False))
        m.beam(ax(.45, sg*3.0), ax(1.0, sg*3.0), 1.8, stan)
        m.beam(ax(.06, sg*3.0, 1.1), ax(.52, sg*3.0, 1.1), 2.0, plast(s.get("guard", c1)))
        m.box(sg*2.3, sg*3.8, R-1.2, R+1.2, -1.1, 1.1, flat("dark"))
        m.beam((sg*1.5, 30.6, -9.2), (sg*5.5, 31.2, -9.4), .9, flat("black"))
        m.beam((sg*5.5, 31.2, -9.4), (sg*8.2, 31.0, -9.8), .9, flat("black"))
        m.beam((sg*8.0, 31.0, -9.8), (sg*11.0, 31.0, -10), 1.5, flat("dark"))
        m.beam((sg*7.6, 31.0, -8.8), (sg*10.4, 30.7, -8.2), .45, flat("silver", rim=False))
        if s.get("super"):
            m.beam((sg*7, 31.2, -9.4), (sg*8.5, 34.4, -9.4), .45, flat("black", rim=False))
            m.box(sg*7.2, sg*10.4, 34, 36, -9.8, -9.2, flat("black"))
            m.box(sg*3.8, sg*5.2, 25, 26.2, -5.4, -4.4, flat("orange"))
    m.box(-3.9, 3.9, R + (28-R)*.80 - .8, R + (28-R)*.80 + .8, -7.8, -5.4, flat("dark"))
    m.box(-3.9, 3.9, 27.4, 29.0, -9.4, -7.0, flat("silver"))
    m.box(-1.9, 1.9, 29, 31.2, -10, -8.4, flat("dark"))
    m.box(-3.4, 3.4, 30.4, 32.0, -9.9, -8.8, plast(s.get("barpad", c2)))
    fy = 2*R + 1.2
    fc = s.get("frontc", c1)
    for z0, z1, d0, d1, w0, w1 in FRONT[M["front"]]:
        y0, y1 = fy+d0, fy+d1
        m.quad((-w0, y0, z0), (w0, y0, z0), (w1, y1, z1), (-w1, y1, z1), plast(fc))
        m.both([(w0, y0, z0), (w1, y1, z1), (w1+.5, y1-1.1, z1), (w0+.5, y0-1.1, z0)], plast(fc))
    mask = M["mask"]
    def disc(u, y, z, r, mat):
        m.poly([(u+r*math.cos(a), y+r*math.sin(a), z) for a in [i*math.pi/5 for i in range(10)]],
               lambda p, n, e: px(col(mat if edge_dist(p, e) > .45 else "black"), 1.0))
    if mask == "ktm":        # tabella a punta con due feritoie
        m.prism(-3.4, 3.4, [(-1.4, 22), (-2.6, 26), (-5.2, 31), (-6.4, 28.4), (-4, 20.6)], plast(c1))
        m.quad((-3.0, 23, -1.3), (3.0, 23, -1.3), (1.8, 27.5, -3.0), (-1.8, 27.5, -3.0), plast(c2))
        for sg in (-1, 1):
            m.beam((sg*1.1, 23.6, -1.1), (sg*.7, 26.8, -2.4), .5, flat("black", rim=False))
    elif mask == "round":    # tabella tonda, larga
        m.prism(-3.8, 3.8, [(-1.6, 22.4), (-2.2, 26.4), (-4.2, 29.4), (-6.4, 29.2), (-4.2, 21.2)], plast(c2))
        m.poly([(2.4*math.cos(a), 25+2.4*math.sin(a), -.9 - (2.4*math.sin(a))*.16) for a in [i*math.pi/7 for i in range(14)]],
               lambda p, n, e: px(col("white" if edge_dist(p, e) > .6 else c1), 1.0))
    elif mask == "crf":      # tabella alta e rastremata, bordo rosso
        m.prism(-4.2, 4.2, [(-1.8, 24.6), (-5.6, 31.4), (-6.6, 30), (-4.2, 22)], plast(c1))
        m.prism(-3.0, 3.0, [(-.9, 20.6), (-1.6, 24.8), (-4.0, 23.6), (-3.6, 20)], plast(c2))
    else:                    # supermotard: mascherina con due proiettori sovrapposti
        m.prism(-3.9, 3.9, [(-1.2, 22), (-3, 28.5), (-5.4, 31.6), (-7, 28), (-4.4, 21)], plast(c1, "26272b", (18, 24)))
        m.prism(-2.4, 2.4, [(-.2, 21.6), (-1.8, 28), (-3.6, 27.4), (-2.6, 21)], flat("black"))
        disc(0, 23.4, .15, 1.6, "lamp"); disc(0, 26.6, -.45, 1.3, "drl")
        m.quad((-2.4, 29.4, -3.3), (2.4, 29.4, -3.3), (1.6, 33, -5.8), (-1.6, 33, -5.8), flat("glass"))
    return m
