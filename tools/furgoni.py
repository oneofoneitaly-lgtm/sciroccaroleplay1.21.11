"""Code dritte dei furgoni: porte a battente (Sprinter) e portellone (Classe V)."""
import numpy as np
from motore import col, px, flat, edge_dist


def coda_van(car):
    m, s = car.m, car.s
    m.g = "Details"
    e = car.end
    pts = sorted([(y, f) for f, y in s["tail"]] + [(s["roof"][-1][1], s["roof"][-1][0])])
    ys, fs = zip(*pts)
    rf = lambda y: float(np.interp(y, ys, fs)) - .55                     # superficie della coda
    yl = car.low(e); belt = s["tail"][0][1]; top = car.H - 1.6
    wb = car.w(e)
    W = lambda y: wb - .9 if y <= belt else min(wb - .9, car.gx(y) - .2)  # mezza larghezza a quell'altezza
    black = flat("black", rim=False)

    def linea(u0, y0, u1, y1, sp=.55, paint=black):
        steps = [y0] + [y for y in (belt,) if min(y0, y1) < y < max(y0, y1)] + [y1]
        for a, b in zip(steps, steps[1:]):
            ta = 0 if y1 == y0 else (a-y0)/(y1-y0); tb = 1 if y1 == y0 else (b-y0)/(y1-y0)
            m.beam((u0+(u1-u0)*ta, a, rf(a)), (u0+(u1-u0)*tb, b, rf(b)), sp, paint)

    porte = s["vanrear"] == "porte"
    panda = s["vanrear"] == "panda"
    y0 = yl + 3.8
    for sg in (-1, 1):                                                   # contorno del vano
        linea(sg*(W(y0)-2.4), y0, sg*(W(belt)-2.4), belt)
        linea(sg*(W(belt)-2.4), belt, sg*(W(top)-2.0), top)
    linea(-(W(top)-2.0), top, W(top)-2.0, top)
    linea(-(W(y0)-2.4), y0, W(y0)-2.4, y0)
    if porte:
        linea(0, y0, 0, top, .7)                                         # battuta fra le due porte
        for sg in (-1, 1):
            for y in (y0+3, belt+1, top-4):                              # cerniere
                x = sg*(W(y)-2.4)
                m.box(x-.6, x+.6, y-1.2, y+1.2, rf(y)-.5, rf(y)+.1, flat("dark"))
            m.beam((sg*1.5, belt-3.2, rf(belt-3.2)-.5), (sg*1.5, belt+.8, rf(belt+.8)-.5), .8, flat("gloss"))
    else:
        linea(-(W(belt)-2.4), belt, W(belt)-2.4, belt, .8)              # fine del lunotto
        gr = "gloss" if panda else "chrome"                              # maniglia del portellone
        corto = W(belt)-3.5 if not panda else W(belt)-8
        my = belt-1.2 if panda else belt-2.2
        m.beam((-corto, my, rf(my)-.4), (corto, my, rf(my)-.4), .9, flat(gr, rim=False))
        linea(-6, top-1.6, 4, top-4.4, .45)                              # tergilunotto
        m.box(-4, 4, top+.2, top+1.0, rf(top)-1.6, rf(top), flat("red"))  # terzo stop

    def lente(p, n, ed):
        if edge_dist(p, ed) < .4: return px(col("black"), 1.0)
        y = p[1]
        if belt-2.2 < y < belt+.2: return px(col("lamp"), 1.0)
        if belt+.2 <= y < belt+2.2: return px(col("orange"), 1.0)
        return px(col("red"), 1.3 if (y % 2.2) < 1.2 else .85)
    h0, h1 = belt-7.5, belt+(10 if porte else 8.5)                       # fanali alti sui montanti
    if panda: h0, h1 = belt-3.5, top-1.0
    if not porte and not panda:
        coda_moderna(car, rf, W, linea, yl, belt, top, wb)
        return
    larg = 2.7 if panda else 1.9
    for sg in (-1, 1):
        for a, b in ((h0, belt), (belt, h1)):
            m.quad((sg*(W(a)-larg), a, rf(a)-.25), (sg*(W(a)+.5), a, rf(a)-.25),
                   (sg*(W(b)+.5), b, rf(b)-.25), (sg*(W(b)-larg), b, rf(b)-.25), lente)
    # paraurti con gradino
    m.box(-wb-.2, wb+.2, yl+.2, yl+(4.2 if panda else 2.6), e-1.9, e-.2, flat("plastic"))


def coda_moderna(car, rf, W, linea, yl, belt, top, wb):
    """coda da van attuale: fari LED verticali a C, spoiler, cromatura larga e diffusore."""
    m, e = car.m, car.end
    h0, h1 = belt-9.0, top-1.4
    def faro(p, n, ed):
        if edge_dist(p, ed) < .4: return px(col("black"), 1.0)
        y = p[1]; u = abs(p[0]) - (W(y)-3.0)                              # 0 = bordo interno
        if u > 1.9 and h0+1.0 < y < h1-1.0: return px(col("red"), 1.55)   # barra LED esterna
        if (h1-2.2 < y < h1-1.0 or h0+1.0 < y < h0+2.2) and u > .4: return px(col("red"), 1.55)
        if belt-3.0 < y < belt-1.4 and u < 1.9: return px(col("lamp"), .95)
        return px(col("red"), .55)
    for sg in (-1, 1):
        for a, b in ((h0, belt), (belt, h1)):
            m.quad((sg*(W(a)-3.0), a, rf(a)-.35), (sg*(W(a)+.55), a, rf(a)-.35),
                   (sg*(W(b)+.55), b, rf(b)-.35), (sg*(W(b)-3.0), b, rf(b)-.35), faro)
    # spoiler sul tetto con terzo stop
    ws = W(top)-1.0
    m.box(-ws, ws, top+.6, top+1.6, rf(top)-2.6, rf(top)+.6, flat("gloss"))
    m.box(-4, 4, top+.8, top+1.35, rf(top)-2.75, rf(top)-2.5, flat("red"))
    # cromatura sopra la targa, a tutta larghezza fra i fari
    y = belt-2.4; c = W(y)-3.6
    m.beam((-c, y, rf(y)-.5), (c, y, rf(y)-.5), 1.25, flat("chrome", rim=False))
    # vano targa incassato
    m.box(-6.2, 6.2, belt-8.0, belt-3.8, rf(belt-6)+.05, rf(belt-6)+.35, flat("black", rim=False))
    # paraurti, soglia cromata, diffusore e catarifrangenti
    m.box(-wb-.2, wb+.2, yl+2.4, yl+4.4, e-2.0, e-.2, flat(car.s["color"]))
    m.box(-wb+2.0, wb-2.0, yl+4.4, yl+4.8, e-2.15, e-1.0, flat("chrome", rim=False))
    m.box(-wb+.6, wb-.6, yl, yl+2.4, e-1.8, e-.2, flat("plastic"))
    m.box(-6.5, 6.5, yl+.5, yl+1.3, e-2.0, e-1.7, flat("silver", rim=False))
    for sg in (-1, 1):
        m.box(sg*(wb-5.4)-1.8, sg*(wb-5.4)+1.8, yl+2.8, yl+3.4, e-2.2, e-1.9, flat("red"))
