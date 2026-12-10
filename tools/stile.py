"""Stile "pulito": tinte piatte con ombre a fasce, finestrini aperti con cornice nera, interni scuri,
cerchi argento a razze sottili. Forme, musi, fari e livree restano quelli di auto.py."""
import math
from motore import Model, col, px, flat, edge_dist
from auto import Car, wheel as ruota_tassellata
from livree import camo, livrea_lato


class Auto(Car):
    def __init__(self, s):
        if not s.get("square"):                       # fiancate lisce, senza gobbe sopra le ruote
            s.update(hump=min(s.get("hump", .5), .2), arch_room=min(s.get("arch_room", 1.9), 1.2),
                     crease=0.0, crown=min(s.get("crown", .9), .6))
        if s.get("seats") not in ("leather", "tan", "redleather"):
            s.update(seats="plastic", stitch="plastic")
        else:
            s["stitch"] = s["seats"]
        super().__init__(s)

    # ------------------------------------------------------------ vernice piatta
    def paint(self, p, n, e, arch=True, deck=False):
        s, R = self.s, self.R
        u, y, f = p; a = abs(u)
        side = abs(n[0]) > .5 and not deck
        yl, yt = self.low(f), self.top(f)
        sy = yt - s.get("drop", 3.0)
        near = 99
        for ax in (self.fa, self.ra):
            d = math.hypot(f-ax, y-R)
            if arch and y > yl-1 and d < R+1.15 and y-R > -R: return None
            near = min(near, d - (R+1.15))
        base = col(s["color"])
        if s.get("upper") and ((not side and f > self.wsb-1) or (side and y > sy-.2)): base = col(s["upper"])
        if s.get("rearc") and f < s["rearc"][1] + (y-yl)*.35: base = col(s["rearc"][0])
        if s.get("cline") and side:
            cf, cy, cr = s["cline"]
            if f < cf+cr*.55 and abs(math.hypot(f-cf, y-cy) - cr) < .75: return px(col("chrome"), 1.0)
        if s.get("lower") and y < yl+(sy-yl)*s.get("lowerh", .42): base = col(s["lower"])
        if s.get("camo"): base = camo(p, s["camo"])
        if s.get("forza"):
            c = livrea_lato(self, p, side, deck)
            if c is not None: return px(c, 1.0)
        st = s.get("stripes")
        if st and not side:
            c0, c1 = s.get("stripew", (1.2, 3.8))
            if c0 <= a < c1 or (st == "center" and a < .9): base = col(s["accent"])
        if side and s.get("livery") == "skyline" and f < 10:
            if (y-yl)/max(1, sy-yl) < min(1, (10-f)/34)*.8: base = col(s["accent"])
        if side and s.get("sidestripe") and yl+2.2 <= y < yl+3.6: base = col(s["accent"])
        if side:
            h = (y - yl)/max(1, sy - yl)
            k = .68 if h < .16 else .84 if h < .42 else .94 if h < .78 else 1.05
            if y > sy-.2: k = 1.04
            incavo = self.ra+R+2.5 < f - (y-yl)*.35 and f + (y-yl)*.2 < self.fa-R-1.5
            if incavo and .2 < h < .6 and not s.get("forza") and not s.get("camo"): k = .74     # scalfo della portiera
            if near < 1.4: k *= .88
            for fx in s["_doors"]:
                if yl+1.6 < y < yt+.2 and abs(f-fx) < .3: k *= .55
        else:
            k = 1.02 + .08*max(0, n[1])
            w = self.w(f)
            if f > self.wsb:
                if w*.2 < a - (f-self.wsb)*.02 < w*.44 and f < self.nose-1.5: k = .88            # nervature del cofano
                if abs(f-(self.wsb+1.2)) < .3: k = .6
            elif f < self.rwb:
                if abs(f-(self.rwb-1.2)) < .3: k = .6
            if s.get("hoodvents") and self.wsb+5 < f < self.wsb+12 and w*.34+1 < a < w*.34+3.4 and (f % 2.4) < 1.0:
                return px(col("black"), 1.0)
            if s.get("enginecover") and self.end+3 < f < self.rwb-2 and a < w-6.5:
                return px(col("black"), 1.3 if (f % 3.0) < 1.5 else 1.0)
        if s.get("intake"):
            i0, i1 = s["intake"]
            if side and i0 + (y-yl)*.45 < f < i1-1 and yl+2.6 < y < sy-1.2: return px(col("black"), 1.0)
        return px(base, k)

    def face(self, p, n, e, front):
        s = self.s
        u, y, f = p
        yl = self.low(f)
        if y < yl + s.get("bumperdark", 3.2): return px(col("black"), 1.6 if y > yl+1.4 else 1.0)
        if s.get("forza") and not front: return super().face(p, n, e, front)
        c = camo(p, s["camo"]) if s.get("camo") else col(s["color"])
        return px(c, .8 if y < yl+(self.top(f)-yl)*.5 else .96)

    # ------------------------------------------------------------ passaruota lisci in tinta
    def arches(self):
        m, s, R = self.m, self.s, self.R
        mat = s.get("flare_color", s["color"])
        wide = s.get("flare", .5)
        quadro = s.get("square")
        angs = [math.radians(a) for a in ((-12, 20, 48, 70, 110, 132, 160, 192) if quadro
                                          else (-12, 14, 40, 65, 90, 115, 140, 166, 192))]
        for ax in (self.fa, self.ra):
            def pt(a, r, du):
                if quadro:
                    k = max(1.0, min(1.0, .93/max(abs(math.cos(a)), abs(math.sin(a)), 1e-6))*1.12)
                    f = ax + r*k*math.cos(a); y = R + r*min(k, 1.06)*math.sin(a)
                else:
                    f = ax + r*math.cos(a); y = R + r*math.sin(a)
                return (self.w(f)+du, max(y, self.low(f)-.2), f)
            for a0, a1 in zip(angs, angs[1:]):
                i0, i1 = pt(a0, R+.9, wide), pt(a1, R+.9, wide)
                o0, o1 = pt(a0, R+2.1, wide*.6), pt(a1, R+2.1, wide*.6)
                m.both([i0, i1, o1, o0], flat(mat, rim=False))
                c0, c1 = pt(a0, R+2.1, -.05), pt(a1, R+2.1, -.05)
                m.both([o0, o1, c1, c0], flat(mat, rim=False))
                b0, b1 = pt(a0, R+.9, -3.6), pt(a1, R+.9, -3.6)
                m.both([i0, i1, b1, b0], flat("black", rim=False))
            wx = self.w(ax) - s["ww"] - 1.2
            m.both([(wx, R-3, ax-R-2), (wx, R+R*.9, ax-R*.8), (wx, R+R*.9, ax+R*.8), (wx, R-3, ax+R+2)],
                   flat("black", rim=False))

    def front(self):
        super().front()
        if self.s.get("grill", "slot") == "slot":                    # furgone: mascherina e presa bassa
            self.m.g = "Details"
            n, ny, yl = self.nose, self.hood[0][1], self.low(self.nose)
            g = ny - .9
            self.grill_patch([(-8.4, g), (8.4, g), (7.2, g-4.2), (-7.2, g-4.2)], "hbars", "chrome", .6, .8)
            self.grill_patch([(-9.0, g-5.8), (9.0, g-5.8), (8.0, yl+4.0), (-8.0, yl+4.0)], "mesh", None)

    # ------------------------------------------------------------ finestrini aperti, griglie nere
    def glass(self, p, n, e):
        return px(col("black"), 1.0) if edge_dist(p, e) < .55 else None

    def grill_patch(self, outline, kind, frame, dz=.5, fw=.55):
        m, n = self.m, self.nose
        us = [p[0] for p in outline]; ys = [p[1] for p in outline]
        cu, cy = sum(us)/len(us), sum(ys)/len(ys)
        passo = dict(vbars=2.4, fine=1.8, hbars=2.4, twinbars=2.8, dots=2.4).get(kind)
        def paint(p, nn, e):
            u, y = p[0], p[1]
            if kind in ("vbars", "fine") and ((u-cu) % passo) < .6: return px(col("chrome"), .95)
            if kind in ("hbars", "twinbars") and ((y-cy) % passo) < .55: return px(col("silver"), .8)
            if kind == "dots" and ((u-cu) % passo) < .6 and ((y-cy) % 2.0) < .6: return px(col("chrome"), .95)
            return px(col("black"), 1.0)
        m.poly([(u, y, n+dz) for u, y in outline], paint)
        if not frame: return
        dentro = []
        for u, y in outline:
            d = math.hypot(u-cu, y-cy)
            k = max(.3, 1 - fw*1.35/max(.5, d))
            dentro.append((cu + (u-cu)*k, cy + (y-cy)*k))
        z = n+dz+.35
        for i in range(len(outline)):
            j = (i+1) % len(outline)
            a, b, c, d = outline[i], outline[j], dentro[j], dentro[i]
            m.quad((a[0], a[1], z), (b[0], b[1], z), (c[0], c[1], z), (d[0], d[1], z), flat(frame, rim=False))
            m.quad((a[0], a[1], z), (b[0], b[1], z), (b[0], b[1], n-.1), (a[0], a[1], n-.1), flat(frame, rim=False))


def ruota(R, ww, style, rim="silver", cal=None):
    """gomma tonda e liscia, cerchio argento a razze sottili. Il fuoristrada tiene le tassellate."""
    if style in ("dirt", "block"):
        return ruota_tassellata(R, ww, style, rim, cal)
    m = Model(0); m.g = "Wheel"
    hw = ww/2; N = 16
    rr = R*.70
    P = lambda u, r, i: (u, r*math.sin(2*math.pi*(i+.5)/N), r*math.cos(2*math.pi*(i+.5)/N))
    gomma = lambda k: (lambda p, n, e: px(col("tire"), k))
    argento = lambda k: (lambda p, n, e: px(col("c3c6ca"), k))
    razze = dict(five=5, twin5=10, y=10, six=6, multi=12, mesh=12, aero=8).get(style, 8)
    for i in range(N):
        m.quad(P(-hw+.5, R, i), P(-hw+.5, R, i+1), P(hw-.5, R, i+1), P(hw-.5, R, i), gomma(1.0))
        for sg in (-1, 1):
            m.quad(P(sg*(hw-.5), R, i), P(sg*(hw-.5), R, i+1), P(sg*hw, R*.9, i+1), P(sg*hw, R*.9, i), gomma(1.25))
            m.quad(P(sg*hw, R*.9, i), P(sg*hw, R*.9, i+1), P(sg*hw, rr, i+1), P(sg*hw, rr, i), gomma(1.05))
            m.quad(P(sg*hw, rr, i), P(sg*hw, rr, i+1), P(sg*(hw-.7), rr*.88, i+1), P(sg*(hw-.7), rr*.88, i), argento(.92))
    for sg in (-1, 1):
        def cerchio(p, n, e):
            d = math.hypot(p[1], p[2])/(rr*.9)
            a = math.atan2(p[1], p[2])
            if d < .13: return px(col("3a3b40"), 1.0)
            if d < .30: return px(col("c3c6ca"), 1.05)
            if d > .86: return px(col("c3c6ca"), .98)
            if cal and .34 < d < .84 and .25 < a < 1.35:
                fase = ((a - math.pi/2)*razze/(2*math.pi)) % 1.0
                if min(fase, 1-fase)*2*math.pi/razze*d*rr*.9 >= (.95 if razze <= 6 else .55): return px(col(cal), 1.1)
            fase = ((a - math.pi/2)*razze/(2*math.pi)) % 1.0
            if min(fase, 1-fase)*2*math.pi/razze*d*rr*.9 < (.95 if razze <= 6 else .55): return px(col("c3c6ca"), 1.0)
            return px(col("2c2d31"), 1.0)
        m.poly([P(sg*(hw-.55), rr*.9, i) for i in range(N)], cerchio)
    return m
