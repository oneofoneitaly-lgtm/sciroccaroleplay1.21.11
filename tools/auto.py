"""Costruzione di un'auto: carrozzeria a sezioni, abitacolo, passaruota, fari, griglie, dettagli, ruote."""
import math
import numpy as np
from motore import Model, col, px, q, jitter, flat, edge_dist, rgb, C


def mir(p):
    return (-p[0], p[1], p[2])


class Car:
    def __init__(self, s):
        self.s = s
        self.R = s["R"]; self.yb = s["yb"]; self.fa = s["fa"]; self.ra = s["ra"]
        self.hood, self.tail = s["hood"], s["tail"]
        self.nose, self.end = self.hood[0][0], self.tail[-1][0]
        self.wsb, self.rwb = self.hood[-1][0], self.tail[0][0]
        self.green = [self.hood[-1]] + s["roof"] + [self.tail[0]]       # profilo dell'abitacolo
        self.H = max(y for _, y in s["roof"])
        wn, wf, wm, wr, wt = s["w"]
        self.wpts = [(self.end, wt), (self.end+5, (wt+wr)/2+.4), (self.ra-self.R, wr), (self.ra+self.R, wr), (0, wm),
                     (self.fa-self.R, wf), (self.fa+self.R, wf), (self.nose-5, (wn+wf)/2+.4), (self.nose, wn)]
        self.wpts.sort()
        self.top_pts = sorted(self.hood + self.tail)
        self.m = Model(self.R + 2)

    # ------------------------------------------------------------ misure lungo l'auto
    def w(self, f):
        x, y = zip(*self.wpts)
        return float(np.mean([np.interp(f+d, x, y) for d in (-2.5, 0, 2.5)]))

    def top(self, f):
        if self.rwb <= f <= self.wsb:
            return float(np.interp(f, [self.rwb, self.wsb], [self.tail[0][1], self.hood[-1][1]]))
        x, y = zip(*self.top_pts)
        return float(np.interp(f, x, y))

    def low(self, f):
        return self.yb + max(0, f-(self.nose-7))*self.s.get("chin", .22) + max(0, (self.end+8)-f)*self.s.get("tailup", .28)

    def over(self, f):
        d = min(abs(f-self.fa), abs(f-self.ra))
        t = max(0, min(1, 1 - (d - self.R*.3)/(self.R*2.1)))      # raccordo lungo: fiancata senza gobbe
        return t*t*(3-2*t)                      # parafango morbido, senza punte

    def section(self, f):
        s, R = self.s, self.R
        yt, w, yl, ov = self.top(f), self.w(f), self.low(f), self.over(f)
        crown = s.get("crown", .9)
        sy = max(yl+3, yt - s.get("drop", 3.0))
        fh = s.get("hump", .5)
        top = yt + fh + max(0, 2*R + s.get("arch_room", 1.9) - yt - fh)*ov
        mid = yl + (sy-yl)*.46
        tuck = s.get("tuck", .55)
        inner = yt + max(0, 2*R + 1.2 - yt)*ov
        pts = [(w-2.0, yl, f), (w-.55, yl+1.8, f), (w, mid, f), (w-.15, sy-1.2, f), (w-tuck-.3, sy, f),
               (w-2.1, top, f), (w-5.6-1.2*ov, inner, f), (w*.34, yt+crown*.75+s.get("crease", .25), f), (0, yt+crown, f)]
        return pts

    # ------------------------------------------------------------ vernice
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
            if f < cf+cr*.55 and abs(math.hypot(f-cf, y-cy) - cr) < .75: return px(col("chrome"), 1.0 if y > cy else .8)
        if s.get("lower") and y < yl+(sy-yl)*s.get("lowerh", .42): base = col(s["lower"])
        if s.get("camo"): base = camo(p, s["camo"])
        if s.get("forza"):
            c = livrea_lato(self, p, side, deck)
            if c is not None: return px(c, q(1.0 + jitter(p)*.5))
        st = s.get("stripes")
        if st and not side:
            c0, c1 = s.get("stripew", (1.2, 3.8))
            if c0 <= a < c1 or (st == "center" and a < .9): base = col(s["accent"])
        if side and s.get("livery") == "skyline" and f < 10:
            t = (10 - f)/34
            h = (y-yl)/max(1, sy-yl)
            if h < min(1, t)*.95 and (int(f//2) + int(y//1.5)) % 3 != 0 and h < .8: base = col(s["accent"])
        if side and s.get("sidestripe") and yl+2.2 <= y < yl+3.6: base = col(s["accent"])
        k = 1.0 + jitter(p)
        if side:
            h = (y - yl)/max(1, sy - yl)
            k += -.30 if h < .10 else -.17 if h < .24 else -.07 if h < .44 else .02 if h < .64 else -.03 if h < .78 else .06
            if abs(y - (sy-.9)) < .35: k += .20                                 # filo di luce sulla nervatura
            if abs(y - (sy-1.7)) < .35: k -= .10
            if y > sy: k += .07
            if near < 1.6: k -= .22
            elif near < 3.2: k -= .09
            # fughe delle portiere
            for fx in s["_doors"]:
                if yl+1.6 < y < yt+.2:
                    if s.get("d4") and abs(f-fx) < .34: return px(col("black"), 1.0)
                    elif abs(f-fx) < .24: k -= .42
                    elif abs(f-fx-.55) < .24: k += .12
            if s["_doors"] and s["_doors"][-1] < f < s["_doors"][0] and abs(y-(yl+2.1)) < .24: k -= .32
        else:
            k += .06 + .07*max(0, n[1])
            w = self.w(f)
            if f > self.wsb:
                for hu, depth in ((w*.34, .26), (w-5.8, .30)):
                    if abs(a-hu) < .26 and f < self.nose-1.5: k -= depth
                    elif abs(a-hu-.55) < .26 and f < self.nose-1.5: k += .12
                if abs(f-(self.wsb+1.2)) < .3: k -= .3
                if abs(f-(self.nose-1.6)) < .3 and a < w-4: k -= .3
            elif f < self.rwb:
                if abs(a-(w-5.4)) < .26 and f > self.end+1.5: k -= .30
                if abs(f-(self.rwb-1.2)) < .3: k -= .3
            if s.get("hoodvents") and self.wsb+5 < f < self.wsb+12 and w*.34+1 < a < w*.34+3.4 and (f % 1.8) < .8:
                return px(col("black"), 1.0)
            if s.get("enginecover") and self.end+3 < f < self.rwb-2 and a < w-6.5:
                return px(col("black" if (f % 2.4) < 1.1 else "carbon"), 1.0)
        if s.get("intake"):
            i0, i1 = s["intake"]
            if side and i0 < f < i1 and yl+2.6 < y < sy-1.2:
                slant = (y-yl)*.45
                if i0+slant < f < i1 and not (f > i1-1): return px(col("black"), .9 if (y % 2.2) < 1 else 1.5)
        return px(base, q(k))

    # ------------------------------------------------------------ carrozzeria
    def body(self):
        m, s = self.m, self.s
        keys = {self.nose, self.end, self.wsb, self.rwb, self.nose-2, self.nose-5, self.end+2, self.end+5}
        for ax in (self.fa, self.ra):
            keys |= {ax + d*self.R for d in (-1.55, -1.05, -.6, 0, .6, 1.05, 1.55)}
        keys |= {f for f, _ in self.top_pts}
        fs = sorted((f for f in keys if self.end <= f <= self.nose), reverse=True)
        merged = [fs[0]]
        for f in fs[1:]:
            if merged[-1]-f > 1.4 or f in (self.wsb, self.rwb, self.end): merged.append(f)
        fs = []
        for a, b in zip(merged, merged[1:]):
            fs.append(a)
            n = int((a-b)//6.5)
            fs += [a - (a-b)*i/(n+1) for i in range(1, n+1)]
        fs.append(merged[-1])
        self.fs = fs
        secs = [self.section(f) for f in fs]
        bed = s.get("bed")
        side = lambda p, n, e: self.paint(p, n, e, True)
        deck = lambda p, n, e: self.paint(p, n, e, False, True)
        for i in range(len(secs)-1):
            A, B = secs[i], secs[i+1]
            cabin = fs[i] <= self.wsb+.01 and fs[i+1] >= self.rwb-.01
            inbed = bed and fs[i] <= self.rwb+.01
            for k in range(8):
                if cabin and k >= 5: continue
                if inbed and k >= 5: continue
                paint = side if k < 5 else deck
                m.both([A[k], B[k], B[k+1], A[k+1]], paint)
        self.secs = secs
        # muso e coda
        m.poly(secs[0] + [mir(p) for p in reversed(secs[0][:-1])], lambda p, n, e: self.face(p, n, e, True))
        last = secs[-1]
        if s.get("rear3d"):
            self.tail3d(last)
        elif bed:
            last = last[:6]
            m.poly(last + [mir(p) for p in reversed(last)], lambda p, n, e: self.face(p, n, e, False))
        else:
            m.poly(last + [mir(p) for p in reversed(last[:-1])], lambda p, n, e: self.face(p, n, e, False))
        # fondo
        for i in range(len(secs)-1):
            A, B = secs[i], secs[i+1]
            if min(abs(fs[i]-self.fa), abs(fs[i]-self.ra)) < self.R+1: continue
            m.quad(A[0], B[0], mir(B[0]), mir(A[0]), flat("black", rim=False))
        if bed:
            wi = self.w(self.ra) - 3.6; top = self.tail[0][1]; fl = top - 7
            m.quad((-wi, fl, self.rwb), (wi, fl, self.rwb), (wi, fl, self.end+1), (-wi, fl, self.end+1),
                   lambda p, n, e: px(col("dark"), .8 if (p[0] % 3) < 1 else 1.15))
            m.both([(wi, fl, self.rwb), (wi, top+.6, self.rwb), (wi, top+.6, self.end+1), (wi, fl, self.end+1)], flat("plastic"))
            for fz in (self.rwb-.2, self.end+1):
                m.quad((-wi, fl, fz), (wi, fl, fz), (wi, top, fz), (-wi, top, fz), flat(s["color"]))
            for i in range(len(secs)-1):
                A, B = secs[i], secs[i+1]
                if fs[i] <= self.rwb+.01:
                    m.both([A[5], B[5], (wi, B[5][1], fs[i+1]), (wi, A[5][1], fs[i])], flat("plastic"))

    # ------------------------------------------------------------ coda scolpita: paraurti, portellone, labbro
    def rdf(self, y):
        yl, sy = self.low(self.end), self.top(self.end) - self.s.get("drop", 3.0)
        return float(np.interp(y, [yl, yl+1.7, yl+4.6, yl+5.8, sy-2.4, sy, sy+1.2], [.4, -1.7, -2.2, -.6, -.5, -1.1, 0]))

    def tail3d(self, last):
        s, m = self.s, self.m
        e = self.end; yl = self.low(e); sy = self.top(e) - s.get("drop", 3.0)
        ys = sorted({yl, yl+1.7, yl+4.6, yl+5.8, (yl+5.8+sy-2.4)/2, sy-2.4, sy})
        prof = last[:5]
        wy = lambda y: float(np.interp(y, [p[1] for p in prof], [p[0] for p in prof]))
        self.seam = self.w(e) - 5.4
        def paint(p, n, ed):
            u, y = p[0], p[1]; a = abs(u)
            if y < yl+2.0: return px(col("black"), 1.0)
            if y < yl+s.get("bumperdark", 3.6): return px(col("carbon"), q(1.0+jitter(p)))
            if abs(y-(yl+5.8)) < .32: return px(col("black"), 1.0)
            if abs(a-self.seam) < .3 and y > yl+5.8: return px(col("black"), 1.0)
            if s.get("chrome") and abs(y-(yl+4.9)) < .4: return px(col("chrome"), 1.0)
            k = 1.0 + jitter(p)
            k += -.10 if y < yl+4.6 else .12 if y < yl+5.5 else -.05 if y < (yl+sy)/2+1 else .05
            if abs(y-(sy-.5)) < .4: k += .18
            if abs(a-self.seam-.6) < .3 and y > yl+5.8: k += .14
            c = col(s.get("upper", s["color"])) if y > sy-.5 else col(s["color"])
            return px(c, q(k))
        for y0, y1 in zip(ys, ys[1:]):
            d0, d1 = self.rdf(y0), self.rdf(y1)
            a0, a1 = wy(y0)-1.3, wy(y1)-1.3
            m.quad((-a0, y0, e+d0), (a0, y0, e+d0), (a1, y1, e+d1), (-a1, y1, e+d1), paint)
            m.both([(wy(y0), y0, e+.05), (wy(y1), y1, e+.05), (a1, y1, e+d1), (a0, y0, e+d0)], paint)
        a = wy(sy)
        cap = [(a-1.3, sy, e+self.rdf(sy)), (a, sy, e)] + last[5:]
        cap = cap + [mir(p) for p in reversed(cap[:-1])]
        m.poly([(u, y, f) for u, y, f in cap], paint)
        m.both([(a, sy, e), last[4], last[5]], paint)

    # ------------------------------------------------------------ muso e coda (dipinti)
    def face(self, p, n, e, front):
        s = self.s
        u, y, f = p; a = abs(u)
        yl = self.low(f)
        if y < yl+1.4: return px(col("black"), 1.0)
        if y < yl + s.get("bumperdark", 3.2): return px(col("carbon"), q(1.0+jitter(p)))
        k = 1.0 + jitter(p)
        ytop = self.top(f)
        k += -.12 if y < yl+(ytop-yl)*.45 else .04
        if abs(y-(ytop-1.1)) < .3: k += .16
        d = edge_dist(p, e)
        if d < .5: k -= .2
        c = camo(p, s["camo"]) if s.get("camo") else col(s["color"])
        if s.get("forza") and not front:
            t = livrea_coda(self, p)
            if t is not None: return px(t, 1.0)
        return px(c, q(k))

    # ------------------------------------------------------------ passaruota veri, svasati
    def arches(self):
        m, s, R = self.m, self.s, self.R
        mat = s.get("flare_color", s["color"])
        lipmat = s.get("lip", "black")
        wide = s.get("flare", .5)
        angs = [math.radians(a) for a in (-12, 22, 52, 90, 128, 158, 192)] if not s.get("square") else \
               [math.radians(a) for a in (-12, 20, 48, 70, 110, 132, 160, 192)]
        for ax in (self.fa, self.ra):
            def pt(a, r, du):
                f = ax + r*math.cos(a); y = R + r*math.sin(a)
                if s.get("square"):
                    k = min(1.0, .93/max(abs(math.cos(a)), abs(math.sin(a)), 1e-6))
                    k = max(1.0, k*1.12)
                    f = ax + r*k*math.cos(a); y = R + r*min(k, 1.06)*math.sin(a)
                return (self.w(f)+du, max(y, self.low(f)-.2), f)
            for a0, a1 in zip(angs, angs[1:]):
                i0, i1 = pt(a0, R+1.0, wide), pt(a1, R+1.0, wide)
                o0, o1 = pt(a0, R+2.2, -.05), pt(a1, R+2.2, -.05)
                paint = flat(mat)
                m.both([i0, i1, o1, o0], paint)
                b0, b1 = pt(a0, R+1.0, -3.6), pt(a1, R+1.0, -3.6)
                m.both([i0, i1, b1, b0], flat(lipmat, rim=False))
            # interno scuro del vano
            wx = self.w(ax) - s["ww"] - 1.2
            m.both([(wx, R-3, ax-R-2), (wx, R+R*.9, ax-R*.8), (wx, R+R*.9, ax+R*.8), (wx, R-3, ax+R+2)],
                   flat("black", rim=False))

    # ------------------------------------------------------------ minigonne, splitter, diffusore
    def aero(self):
        m, s = self.m, self.s
        m.g = "Details"
        sk = s.get("skirt", "carbon")
        f0, f1 = self.fa-self.R-1.8, self.ra+self.R+1.8
        mid = (f0+f1)/2
        for a, b in ((f0, mid), (mid, f1)):
            ua, ub = self.w(a)+.35, self.w(b)+.35
            m.both([(ua, self.yb-.4, a), (ub, self.yb-.4, b), (ub, self.yb+1.7, b), (ua, self.yb+1.7, a)], flat(sk))
            m.both([(ua, self.yb-.4, a), (ub, self.yb-.4, b), (ub-2, self.yb-.4, b), (ua-2, self.yb-.4, a)], flat("black"))
        # splitter anteriore
        n = self.nose; y = self.low(n)-.2
        wn, w5 = self.w(n), self.w(n-6)
        sp = s.get("splitter", "carbon")
        if sp:
            ext = s.get("splitext", 1.4)
            pts = [(-w5-.5, y-.4, n-6), (-wn+.5, y, n+ext*.7), (-wn*.45, y, n+ext), (wn*.45, y, n+ext), (wn-.5, y, n+ext*.7), (w5+.5, y-.4, n-6)]
            for (a, b) in zip(pts, pts[1:]):
                m.quad((a[0], y, a[2]), (b[0], y, b[2]), (b[0]*.8, y, b[2]-3), (a[0]*.8, y, a[2]-3), flat(sp))
                m.quad((a[0], y, a[2]), (b[0], y, b[2]), (b[0], y+.9, b[2]), (a[0], y+.9, a[2]), flat(sp))
        # diffusore con pinne
        e = self.end; y = self.low(e)
        wt = self.w(e)
        dz = -1.9 if s.get("rear3d") else 0
        m.quad((-wt+1.5, y-.8, e-.2+dz), (wt-1.5, y-.8, e-.2+dz), (wt-1.5, y+1.8, e-.3+dz), (-wt+1.5, y+1.8, e-.3+dz), flat("carbon"))
        if s.get("fins", True):
            for u in (-wt*.38, -wt*.13, wt*.13, wt*.38):
                m.prism(u-.25, u+.25, [(e-1.6, y-.9), (e+3, y-.9), (e-.3, y+1.7)], flat("black"))
        ex = s.get("exhaust", "twin")
        if ex:
            r = s.get("exr", 1.35)
            if s.get("rear3d"): e -= 1.0
            xs = {"twin": [wt-4.2], "quad": [wt-3.6, wt-6.8], "center": [1.7], "rect": [wt-4.6]}[ex]
            yy = y+1.0 if ex != "center" else s.get("exy", y+5.5)
            for x in xs:
                for sg in (-1, 1):
                    m.tube((sg*x, yy, e+1), r, -3.0, flat("chrome"), flat("black", rim=False))
            e = self.end

    # ------------------------------------------------------------ fari e frecce
    def lamp_paint(self, kind, box):
        """box = (a0,a1,y0,y1) del faro; coordinate relative per disegnare lente, LED e freccia."""
        a0, a1, y0, y1 = box
        def paint(p, n, e):
            a = abs(p[0]); y = p[1]
            t = max(0, min(1, (a-a0)/max(.1, a1-a0)))
            h = max(0, min(1, (y-y0-self._slant*t)/max(.1, y1-y0)))
            d = edge_dist(p, e)
            if d < .42: return px(col("black"), 1.0)
            if kind == "rect":          # fari squadrati con proiettori
                if h < .2: return px(col("orange"), 1.0)
                return px(col("drl"), 1.0) if (t*4) % 2 < 1.1 and h < .85 else px(col("silver"), .9)
            if kind == "angel":         # doppio proiettore
                for c in (.28, .70):
                    r = math.hypot((t-c)*(a1-a0), (h-.52)*(y1-y0))
                    if r < .75: return px(col("lamp"), 1.0)
                    if r < 1.35: return px(col("drl"), 1.0)
                if h < .14 and t > .7: return px(col("orange"), 1.0)
                return px(col("gloss"), 1.15 if h > .75 else 1.0)
            if kind == "drl":           # lama LED sopra, lenti sotto
                if h > .66: return px(col("drl"), 1.0)
                if h < .18 and t > .55: return px(col("orange"), 1.0)
                return px(col("lamp"), .92) if (t*5) % 1.6 < .8 and h < .5 else px(col("gloss"), 1.25)
            if kind == "ylamp":         # firma a Y da supercar
                if abs(h-.55) < .16 or (abs((t-.45)*2 - (h-.55)) < .18 and h < .55): return px(col("drl"), 1.0)
                return px(col("gloss"), 1.2 if h > .7 else .9)
            return px(col("lamp"), 1.0)
        return paint

    def lights(self):
        m, s = self.m, self.s
        m.g = "Lights"
        n = self.nose; kind = s.get("lamp", "drl")
        ny = self.hood[0][1]
        self._slant = s.get("slant", .7)
        if kind in ("drl", "angel", "rect", "ylamp"):
            hh = s.get("lamph", 3.2); top = ny - s.get("lampdrop", .5)
            wn = self.w(n); a0 = wn - s.get("lampw", 6.5); a1 = wn
            paint = self.lamp_paint(kind, (a0, wn+2.2, top-hh, top))
            sl = self._slant
            F = n+.45
            m.both([(a0, top-hh, F), (a1-.2, top-hh+sl, F), (a1-.2, top+sl*.6, F), (a0, top-sl*.4, F)], paint)
            f2 = n - s.get("wrap", 5.0)
            u2 = self.w(f2)+.45
            m.both([(a1-.2, top-hh+sl, F), (u2, top-hh+sl*1.8, f2), (u2, top-.4+sl, f2), (a1-.2, top+sl*.6, F)], paint)
        elif kind == "round":
            r = s.get("lampr", 2.4); cu = self.w(n) - r - 1.0; cy = ny - r - .8
            def ring(p, nn, e):
                d = math.hypot(abs(p[0])-cu, p[1]-cy)/r
                if d > .82: return px(col("chrome"), 1.0)
                if d > .60: return px(col("gloss"), 1.0)
                if d > .42: return px(col("drl"), 1.0)
                return px(col("lamp"), .9 if (p[1]-cy) < 0 else 1.0)
            for sg in (-1, 1):
                m.tube((sg*cu, cy, n-.2), r, 1.2, flat("black"), ring)
        elif kind == "super":          # fari allungati sul cofano
            def paint(p, nn, e):
                if edge_dist(p, e) < .4: return px(col("black"), 1.0)
                t = (p[2]-(n-11))/11
                if abs(abs(p[0]) - (self.w(p[2])-4.2)) < .55: return px(col("drl"), 1.0)
                return px(col("gloss"), 1.35 if t > .5 else 1.0)
            L = s.get("lampl", 9.0)
            pts = []
            for f, a_in, a_out in ((n-.6, 6.8, 2.0), (n-L*.5, 5.8, 1.9), (n-L, 3.9, 2.3)):
                sec = self.section(f)
                yy = max(sec[5][1], sec[6][1]) + .35
                pts.append(((self.w(f)-a_in, yy, f), (self.w(f)-a_out, sec[5][1]+.35, f)))
            for (i0, o0), (i1, o1) in zip(pts, pts[1:]):
                m.both([i0, o0, o1, i1], paint)
        if kind in LAMPS:
            LAMPS[kind](self)
        if s.get("popup"):
            for sg in (-1, 1):
                f = n-5.5; y = self.top(f)+1.2
                m.quad((sg*3.5, y, f+3), (sg*9.5, y, f+3), (sg*9.5, y+.2, f-3), (sg*3.5, y+.2, f-3),
                       lambda p, nn, e: px(col("black"), 1.0) if edge_dist(p, e) < .35 else px(col(s["color"]), 1.05))
        self.rear_lights()

    def rear_lights(self):
        m, s = self.m, self.s
        e = self.end; ty = self.tail[-1][1]; wt = self.w(e)
        kind = s.get("rear", "slim"); F = e-.45
        top = ty - s.get("reardrop", .9)
        if s.get("rear3d"): F = e-1.45
        def led(p, n, ed):
            if edge_dist(p, ed) < .4: return px(col("black"), 1.0)
            h = (p[1]-top)
            if kind == "tribar":
                return px(col("red"), 1.15) if (abs(p[0]) % 2.4) < 1.5 else px(col("black"), 1.0)
            if (abs(p[0]) % 3.0) < .5: return px(col("darkred"), 1.0)
            return px(col("red"), 1.35 if h > -1.1 else 1.0 if h > -2.4 else .75)
        if kind == "slim":
            m.both([(wt-9, top-2.2, F), (wt-.3, top-1.9, F), (wt-.3, top+.2, F), (wt-9, top-.3, F)], led)
            m.both([(wt-.3, top-1.9, F), (self.w(e+4)+.45, top-1.6, e+4), (self.w(e+4)+.45, top, e+4), (wt-.3, top+.2, F)], led)
        elif kind == "L":
            m.both([(wt-8, top-2.0, F), (wt-3.2, top-2.0, F), (wt-3.2, top-4.4, F), (wt-.3, top-4.4, F), (wt-.3, top+.2, F), (wt-8, top-.2, F)], led)
        elif kind == "bar":
            m.quad((-wt+.5, top-1.8, F), (wt-.5, top-1.8, F), (wt-.5, top, F), (-wt+.5, top, F), led)
            m.both([(wt-.5, top-3.2, F-.05), (wt-.5, top, F-.05), (wt-4, top, F-.05), (wt-4, top-1.8, F-.05)], led)
        elif kind == "round4":
            def ring(p, n, ed):
                cu = min((wt-3.2, wt-8.0), key=lambda c: abs(abs(p[0])-c))
                d = math.hypot(abs(p[0])-cu, p[1]-(top-2.2))
                return px(col("orange" if d < .7 else "red" if d < 1.7 else "chrome" if d < 2.1 else "black"), 1.0)
            for sg in (-1, 1):
                for cu in (wt-3.2, wt-8.0):
                    rr_ = 2.15
                    if s.get("rear3d"):
                        rr_ = 2.5 if cu == wt-3.2 else 2.0
                    m.tube((sg*cu, top-2.2, e+.1), rr_, -1.9 if s.get("rear3d") else -.9, flat("black"), ring)
        elif kind == "tribar":
            m.both([(wt-8.5, top-4.8, F), (wt-1, top-4.8, F), (wt-1, top, F), (wt-8.5, top-.3, F)], led)
        elif kind == "vertical":
            m.both([(wt-2.6, top-8, F), (wt-.2, top-8, F), (wt-.2, top, F), (wt-2.6, top, F)], led)
        elif kind == "blade":
            m.both([(wt-10, top-.9, F), (wt-.4, top-1.4, F), (wt-.4, top, F), (wt-10, top, F)], led)
            m.both([(wt-1.8, top-5, F-.05), (wt-.4, top-5, F-.05), (wt-.4, top-1.2, F-.05), (wt-1.8, top-1.2, F-.05)], led)
        if kind in ("audi", "bmw", "limo"):
            self.tail_lamps(kind, top)
        # targa
        pf = e-1.2 if s.get("rear3d") else e-.55; py = self.low(e)+6.4 if s.get("rear3d") else s.get("platey", ty-7)
        m.quad((-4.6, py, pf), (4.6, py, pf), (4.6, py+3, pf), (-4.6, py+3, pf), self.plate(py))

    def tail_lamps(self, kind, top):
        """fari che dal fianco entrano nel portellone, uniti da una fascia."""
        m, s = self.m, self.s
        e = self.end; wt = self.w(e)-.4; F = e-1.55; seam = self.w(e)-5.4
        def lens(p, n, ed):
            if edge_dist(p, ed) < .4: return px(col("black"), 1.0)
            a = abs(p[0]); y = p[1]
            if abs(a-seam) < .3: return px(col("black"), 1.0)
            if kind == "audi":
                if y > top-1.1: return px(col("red"), 1.45)
                if (a % 2.0) < .8 and y > top-2.9: return px(col("red"), 1.15)
                return px(col("darkred"), 1.0)
            if kind == "bmw":
                if y > top-1.2 or (a > wt-2.0 and y > top-4.4): return px(col("red"), 1.4)
                if y < top-3.4: return px(col("red"), 1.1)
                return px(col("darkred"), .8)
            if abs(y-(top-1.0)) < .45: return px(col("red"), 1.4)
            return px(col("darkred"), 1.0 if (a % 1.6) < .9 else 1.35)
        if kind == "audi":
            pts = [(seam-4.8, top-.5), (wt, top+.4), (wt, top-3.2), (seam+1, top-3.4), (seam-3.6, top-2.4)]
        elif kind == "bmw":
            pts = [(seam-5.0, top-.3), (wt, top+.4), (wt, top-4.8), (wt-3.2, top-4.8), (wt-3.6, top-2.6), (seam-3.8, top-2.1)]
        else:
            pts = [(seam-5.5, top-.2), (wt, top+.3), (wt, top-2.6), (seam-5.0, top-1.9)]
        for sg in (-1, 1):
            m.poly([(sg*u, y, F) for u, y in pts], lens)
            for a, b in zip(pts, pts[1:] + pts[:1]):
                m.quad((sg*a[0], a[1], F), (sg*b[0], b[1], F), (sg*b[0], b[1], e-.3), (sg*a[0], a[1], e-.3), flat("darkred", rim=False))
        # giro sul fianco
        f2 = e+4.5; w2 = self.w(f2)+.45
        m.both([(wt, top-3.0, F), (w2, top-2.0, f2), (w2, top-.2, f2), (wt, top+.4, F)], lens)
        a = seam-4.6
        strip = flat("chrome" if s.get("chrome") else "gloss", rim=False)
        m.quad((-a, top-1.8, F+.1), (a, top-1.8, F+.1), (a, top-.6, F+.1), (-a, top-.6, F+.1), strip)

    def plate(self, y0):
        def paint(p, n, e):
            u, y = p[0], p[1]
            if edge_dist(p, e) < .35: return px(col("black"), 1.0)
            if abs(u) > 3.5: return px(rgb("2f55a8"), 1.0)
            if y0+.8 < y < y0+2.2 and (u+10) % 1.1 < .7: return px(col("dark"), 1.0)
            return px(col("plate"), 1.0)
        return paint

    # ------------------------------------------------------------ griglie
    def grill_patch(self, outline, kind, frame, dz=.5, fw=.55):
        """outline = [(u,y)] sul muso; cornice sporgente + trama."""
        m = self.m; n = self.nose
        us = [p[0] for p in outline]; ys = [p[1] for p in outline]
        cu = (min(us)+max(us))/2
        def paint(p, nn, e):
            u, y = p[0], p[1]
            if kind == "vbars":
                return px(col("chrome"), 1.0) if ((u-cu) % 1.9) < .6 else px(col("black"), 1.0)
            if kind == "fine":
                return px(col("chrome"), 1.05) if ((u-cu) % 1.15) < .5 else px(col("dark"), .7)
            if kind == "hbars":
                return px(col("silver"), .9) if (y % 1.8) < .55 else px(col("black"), 1.0)
            if kind == "honey":
                h = (u + (1.0 if int(y/1.1) % 2 else 0)) % 2.0
                return px(col("black"), .8) if h > .45 and (y % 1.1) > .35 else px(col("plastic"), 1.1)
            if kind == "dots":
                h = (u + (.9 if int(y/1.2) % 2 else 0)) % 1.8
                return px(col("chrome"), 1.0) if h < .6 and (y % 1.2) < .6 else px(col("black"), 1.0)
            if kind == "twinbars":
                return px(col("silver"), .85) if (y % 2.0) < .5 and abs(abs(u)-abs(cu)) > .3 else px(col("black"), 1.0)
            return px(col("black"), .8 if (y % 2.4) < 1.2 else 1.2)
        m.poly([(u, y, n+dz) for u, y in outline], paint)
        if frame:
            c = np.array([sum(us)/len(us), sum(ys)/len(ys)])
            inner = []
            for u, y in outline:
                v = np.array([u, y]) - c
                inner.append(c + v*max(.3, 1 - fw/max(.5, np.linalg.norm(v))*1.35))
            for i in range(len(outline)):
                j = (i+1) % len(outline)
                m.quad((outline[i][0], outline[i][1], n+dz+.35), (outline[j][0], outline[j][1], n+dz+.35),
                       (inner[j][0], inner[j][1], n+dz+.35), (inner[i][0], inner[i][1], n+dz+.35), flat(frame, rim=False))
                m.quad((outline[i][0], outline[i][1], n+dz+.35), (outline[j][0], outline[j][1], n+dz+.35),
                       (outline[j][0], outline[j][1], n-.1), (outline[i][0], outline[i][1], n-.1), flat(frame))

    def front(self):
        s, m = self.s, self.m
        m.g = "Details"
        n = self.nose; ny = self.hood[0][1]; yl = self.low(n)
        wn = self.w(n)
        g = s.get("grill", "slot")
        top = ny - .7; bot = yl + 3.6
        P = self.grill_patch
        if g in NOSES:
            NOSES[g](self, P, wn, ny, yl)
            self.front_plate(s.get("fplate", yl+.5))
            return
        if g == "singleframe":
            gw = s.get("gw", 7.5)
            P([(-gw*.72, top), (gw*.72, top), (gw, top-2.2), (gw*.7, yl+1.8), (-gw*.7, yl+1.8), (-gw, top-2.2)], "honey", s.get("frame", "gloss"))
        elif g == "kidney_tall":
            for sg in (-1, 1):
                P([(sg*.35, ny-.4), (sg*4.2, ny-.4), (sg*5.2, ny-2.4), (sg*4.0, yl+2.2), (sg*1.0, yl+2.2)][::sg], "twinbars", s.get("frame", "gloss"))
        elif g == "kidney_wide":
            for sg in (-1, 1):
                P([(sg*.35, top), (sg*5.4, top), (sg*6.4, top-1.6), (sg*5.2, top-4.4), (sg*.9, top-4.4)][::sg], "vbars", "chrome")
        elif g == "panamericana":
            gw = s.get("gw", 7)
            P([(-gw*.8, top), (gw*.8, top), (gw, bot+1), (gw*.75, bot-1.2), (-gw*.75, bot-1.2), (-gw, bot+1)], "vbars", "chrome")
        elif g == "diamond":
            P([(-8, top-.4), (8, top-.4), (6, bot-.2), (-6, bot-.2)], "dots", "chrome")
        elif g == "maybach":
            P([(-8, ny+.2), (8, ny+.2), (8.4, bot-.6), (-8.4, bot-.6)], "fine", "chrome", .7, .8)
        elif g == "pantheon":
            P([(-6.6, ny+1.4), (0, ny+2.2), (6.6, ny+1.4), (6.6, yl+2.4), (-6.6, yl+2.4)], "fine", "chrome", 1.0, 1.0)
            m.prism(-.35, .35, [(n-.4, ny+2.2), (n-1.6, ny+5.4), (n-3.2, ny+3.8), (n-2.0, ny+2.1)], flat("chrome", rim=False))
        elif g == "horseshoe":
            P([(-3.4, ny+.4), (3.4, ny+.4), (4.6, ny-2.6), (3.6, yl+2.4), (-3.6, yl+2.4), (-4.6, ny-2.6)], "honey", "chrome", .8, .8)
        elif g == "mustang":
            P([(-9, top), (9, top), (7.4, top-4), (4.5, bot-.6), (-4.5, bot-.6), (-7.4, top-4)], "honey", "gloss")
        elif g == "truck":
            gw = s.get("gw", 10)
            P([(-gw, top), (gw, top), (gw+.6, bot+1.2), (gw*.8, bot-1), (-gw*.8, bot-1), (-gw-.6, bot+1.2)], "hbars", s.get("frame", "plastic"), .6, 1.1)
        elif g == "crosshair":
            P([(-8.5, top), (8.5, top), (9.5, bot), (-9.5, bot)], "honey", "chrome", .6, 1.0)
            m.box(-8.8, 8.8, (top+bot)/2-.45, (top+bot)/2+.45, n+.7, n+1.2, flat("chrome", rim=False))
            m.box(-.5, .5, bot, top, n+.7, n+1.2, flat("chrome", rim=False))
        elif g == "gwagen":
            P([(-8, top), (8, top), (8, bot-.4), (-8, bot-.4)], "vbars", "chrome", .7, .9)
        elif g == "skyline":
            P([(-6.5, top-.6), (6.5, top-.6), (5.5, top-3.4), (-5.5, top-3.4)], "honey", "gloss")
        # prese basse laterali
        iy = yl+1.6
        ih = s.get("inth", 3.4)
        if s.get("intakes", True):
            for sg in (-1, 1):
                P([(sg*(wn-5.8), iy+ih), (sg*(wn-.8), iy+ih*.85), (sg*(wn-1.4), iy), (sg*(wn-4.8), iy)][::sg], s.get("intk", "mesh"), "carbon", .45, .5)
            P([(-wn*.38, iy+2.3), (wn*.38, iy+2.3), (wn*.32, iy), (-wn*.32, iy)], "honey", None, .45)
        self.front_plate(bot-2.2)
        if s.get("bumperbar"):
            m.box(-wn-.4, wn+.4, yl+.2, yl+2.8, n-.4, n+1.0, flat(s["bumperbar"]))

    def front_plate(self, y0):
        n = self.nose
        self.m.quad((-4.4, y0, n+1.35), (4.4, y0, n+1.35), (4.4, y0+2.5, n+1.35), (-4.4, y0+2.5, n+1.35), self.plate(y0))

    def surf(self, u, f, lift=.35):
        """punto sulla superficie del cofano."""
        pts = sorted((p[0], p[1]) for p in self.section(f)[4:])
        return (u, float(np.interp(u, [p[0] for p in pts], [p[1] for p in pts])) + lift, f)

    # ------------------------------------------------------------ abitacolo
    def cab_w(self):
        s = self.s
        base = min(self.w(self.wsb), self.w(self.rwb)) - 1.9
        return base, base - s.get("tumble", 2.8)

    def gx(self, y):
        belt = min(self.hood[-1][1], self.tail[0][1])
        wc, wr = self.cab_w()
        return wc - (wc-wr)*max(0, min(1, (y-belt)/(self.H-belt)))

    def glass(self, p, n, e):
        d = (p[2] + p[1]*1.6 + abs(p[0])*.7) % 21
        a = 120 if d < 1.6 else 92 if 3 < d < 4 else 52
        c = col("white") if a > 60 else col("glass")
        return px(c, 1.0, a)

    def cabin(self):
        m, s = self.m, self.s
        m.g = "Roof"
        G = self.green
        roofc = s.get("roofc", s["color"])
        pillar = s.get("pillar", roofc)
        wc, wr = self.cab_w()
        n = len(G)
        pt = lambda i, dx=0.0, dy=0.0: (self.gx(G[i][1])+dx, G[i][1]+dy, G[i][0])
        def roofp(p, nn, e):
            u, y, f = p; a = abs(u)
            k = 1.04 + jitter(p)
            base = col(roofc)
            if s.get("stripes"):
                c0, c1 = s.get("stripew", (1.2, 3.8))
                if c0 <= a < c1: base = col(s["accent"])
            d = edge_dist(p, e)
            if a > self.gx(y)-1.1: k -= .22
            elif a > self.gx(y)-2.0: k += .12
            if s.get("sunroof") and a < self.gx(y)-3 and s["sunroof"][0] < f < s["sunroof"][1]: return px(col("gloss"), 1.3 if (f+a) % 9 < 1.5 else 1.0)
            if s.get("rooflines") and (a % 3.2) < .7 and a < self.gx(y)-2: k -= .2
            return px(base, q(k))
        # superfici alte: parabrezza, tetto, lunotto
        for i in range(n-1):
            f0, y0 = G[i]; f1, y1 = G[i+1]
            steep = abs(y1-y0) > .32*abs(f1-f0) and (i == 0 or i == n-2 or y0 < self.H-2.5 or y1 < self.H-2.5)
            a0, a1 = self.gx(y0), self.gx(y1)
            if steep:
                solid_back = s.get("rear_solid") and i >= n-2-s["rear_solid"]+1
                if s.get("louvers") and i >= n//2:
                    m.quad((-a0, y0, f0), (a0, y0, f0), (a1, y1, f1), (-a1, y1, f1),
                           lambda p, nn, e: px(col(roofc), .95) if edge_dist(p, e) < 1.4 else (px(col("black"), 1.0) if (p[2] % 2.6) < 1.3 else self.glass(p, nn, e)))
                else:
                    chiuso = s.get("solid") is not None and max(f0, f1) <= s["solid"]
                    m.quad((-a0, y0, f0), (a0, y0, f0), (a1, y1, f1), (-a1, y1, f1),
                           (lambda p, nn, e: self.paint(p, nn, e, False, True)) if chiuso else self.glass)
                    for sg in (-1, 1):
                        m.quad((sg*a0, y0+.2, f0), (sg*a1, y1+.2, f1), (sg*(a1-1.4), y1+.2, f1), (sg*(a0-1.4), y0+.2, f0),
                               flat(pillar, rim=False))
                    for (aa, yy, ff, d) in ((a0, y0, f0, 1), (a1, y1, f1, -1)):
                        t = .8/max(1.0, math.hypot(f1-f0, y1-y0))
                        m.quad((-aa, yy+.2, ff), (aa, yy+.2, ff), (aa+(a1-a0)*t*d, yy+.2+(y1-y0)*t*d, ff+(f1-f0)*t*d),
                               (-aa-(a1-a0)*t*d, yy+.2+(y1-y0)*t*d, ff+(f1-f0)*t*d), flat("black", rim=False))
            else:
                c = .4
                for sg in (-1, 1):
                    m.quad((sg*a0, y0, f0), (sg*a1, y1, f1), (sg*a1*.55, y1+c, f1), (sg*a0*.55, y0+c, f0), roofp)
                    m.quad((sg*a0*.55, y0+c, f0), (sg*a1*.55, y1+c, f1), (0, y1+c*1.15, f1), (0, y0+c*1.15, f0), roofp)
                for fz, aa, yy in ((f0, a0, y0), (f1, a1, y1)):
                    m.poly([(-aa, yy, fz), (-aa*.55, yy+c, fz), (0, yy+c*1.15, fz), (aa*.55, yy+c, fz), (aa, yy, fz)], flat(roofc, rim=False))
        # fiancata vetrata
        side = [(self.gx(y), y, f) for f, y in G]
        if s.get("solid") is None:
            m.both(side, self.glass)
        else:
            cut = s["solid"]
            def taglia(avanti):
                out = []
                for (f0, y0), (f1, y1) in zip(G, G[1:] + G[:1]):
                    in0, in1 = (f0 >= cut) == avanti, (f1 >= cut) == avanti
                    if in0: out.append((self.gx(y0), y0, f0))
                    if in0 != in1:
                        t = (cut-f0)/(f1-f0); y = y0+(y1-y0)*t
                        out.append((self.gx(y), y, cut))
                return out
            m.both(taglia(True), self.glass)
            m.both(taglia(False), lambda p, nn, e: self.paint(p, nn, e, False) if s.get("forza") is None else px(livrea_vano(self, p), q(1.0+jitter(p))))
        out = .22
        for i in range(n-1):                                     # cornici e montanti
            (u0, y0, f0), (u1, y1, f1) = side[i], side[i+1]
            for sg in (-1, 1):
                m.quad((sg*(u0+out), y0, f0), (sg*(u1+out), y1, f1), (sg*(u1+out), y1-1.35, f1), (sg*(u0+out), y0-1.35, f0), flat(pillar, rim=False))
                if s.get("chrome"):
                    m.quad((sg*(u0+out+.08), y0-1.35, f0), (sg*(u1+out+.08), y1-1.35, f1), (sg*(u1+out+.08), y1-1.85, f1), (sg*(u0+out+.08), y0-1.85, f0), flat("chrome", rim=False))
        if s.get("solid") is not None:
            for sg in (-1, 1):
                x = self.gx(s["solid"] and self.H-3) + .5
                m.quad((sg*(wc+.35), self.hood[-1][1], s["solid"]+.9), (sg*x, self.H-1, s["solid"]+.9),
                       (sg*x, self.H-1, s["solid"]-.9), (sg*(wc+.35), self.hood[-1][1], s["solid"]-.9), flat("gloss", rim=False))
        if s.get("solid") is not None:                         # paratia dietro i sedili
            bx = self.gx(self.H-2) - .4
            m.quad((-wc+.4, self.yb+1, s["solid"]), (wc-.4, self.yb+1, s["solid"]), (bx, self.H-1, s["solid"]), (-bx, self.H-1, s["solid"]), flat("dark"))
        belt_f, belt_r = G[0], G[-1]
        def belty(f):
            return float(np.interp(f, [belt_r[0], belt_f[0]], [belt_r[1], belt_f[1]]))
        def topy(f):
            xs = [p[0] for p in G][::-1]; ys = [p[1] for p in G][::-1]
            return float(np.interp(f, xs, ys))
        for sg in (-1, 1):
            r_ = (max(belt_r[0], s["solid"]), belty(max(belt_r[0], s["solid"]))) if s.get("solid") is not None else belt_r
            m.quad((sg*(wc+.3), belt_f[1]-.1, belt_f[0]), (sg*(wc+.3), r_[1]-.1, r_[0]),
                   (sg*(wc+.25), r_[1]+.75, r_[0]), (sg*(wc+.25), belt_f[1]+.75, belt_f[0]), flat("chrome" if s.get("chrome") else "gloss", rim=False))
        for fp, width in s.get("pillars", []):
            yy0, yy1 = belty(fp)+.3, topy(fp)-.5
            for sg in (-1, 1):
                m.quad((sg*(wc+.38), yy0, fp+width/2), (sg*(wc+.38), yy0, fp-width/2),
                       (sg*(self.gx(yy1)+.38), yy1, fp-width/2), (sg*(self.gx(yy1)+.38), yy1, fp+width/2), flat("gloss" if s.get("blackb", True) else pillar))
        if s.get("cpillar") is not None:
            fc, lean = s["cpillar"]
            pts = [(fc, belty(fc)+.2)]
            tf = fc + lean
            pts.append((tf, topy(tf)-.2))
            pts += [(f, y) for f, y in G[1:-1] if f < tf]
            pts.append((belt_r[0], belt_r[1]+.2))
            for sg in (-1, 1):
                m.poly([(sg*(self.gx(y)+.45), y, f) for f, y in pts], flat(pillar, rim=False))
        if s.get("rack"):
            f0, f1 = G[1][0]-2, G[-2][0]+2
            y = self.H+1.6; a = self.gx(self.H)-1.2
            for sg in (-1, 1):
                m.beam((sg*a, y, f0), (sg*a, y, f1), 1.0, flat("gloss"))
                for f in (f0-1, (f0+f1)/2, f1+1):
                    m.beam((sg*a, self.H, f), (sg*a, y, f), .9, flat("gloss"))
        if s.get("roofspoiler"):
            f, y = G[-2]
            a = self.gx(y)
            m.prism(-a+.4, a-.4, [(f+3, y+.7), (f-3.2, y+.9), (f-3.2, y+.1), (f+1, y-.5)], flat(s.get("spoilerc", "gloss")))
        # antenna a pinna
        if s.get("fin", True):
            f, y = G[-2]
            m.prism(-.45, .45, [(f+5.5, y+.7), (f+1.8, y+3.0), (f+.8, y+2.9), (f+.6, y+.7)], flat(s.get("finc", "gloss")))

    def interior(self):
        m, s = self.m, self.s
        m.g = "Interior"
        wc, _ = self.cab_w()
        wi = wc - .9
        belt = min(self.hood[-1][1], self.tail[0][1])
        wsb, rwb = self.wsb, self.rwb
        floor = self.yb+1
        seat = s.get("seats", "interior2")
        accent = s.get("stitch", "redleather")
        m.quad((-wi, floor, wsb), (wi, floor, wsb), (wi, floor, rwb), (-wi, floor, rwb), flat("black"))
        for sg in (-1, 1):                                        # pannelli porta
            def door(p, n, e):
                y, f = p[1], p[2]
                if abs(y-(belt-3.6)) < .8 and (f % 13) < 7: return px(col(seat), 1.1)
                if abs(y-(belt-1.6)) < .35: return px(col("chrome"), .85)
                return px(col("interior"), q(1.0 - (.3 if y < floor+3 else 0) + jitter(p)))
            m.quad((sg*(wc+.1), floor, wsb), (sg*(wc+.1), floor, rwb), (sg*(wc+.1), belt+.4, rwb), (sg*(wc+.1), belt+.4, wsb), door)
        for fz in (wsb, rwb):
            m.quad((-wc, floor, fz), (wc, floor, fz), (wc, belt, fz), (-wc, belt, fz), flat("interior"))
        # cruscotto, schermi, console, specchietto
        m.prism(-wi, wi, [(wsb, belt+.1), (wsb-2.6, belt+.5), (wsb-3.8, belt-1.2), (wsb-3.4, belt-4), (wsb, belt-4.4)], flat("dark"))
        def screen(p, n, e):
            if edge_dist(p, e) < .35: return px(col("black"), 1.0)
            return px(col("screen"), 1.2 if (p[0]*.6+p[1]) % 3 < .9 else .65)
        m.quad((-9.2, belt-.8, wsb-4.0), (-3.8, belt-.8, wsb-4.0), (-3.8, belt+1.4, wsb-3.4), (-9.2, belt+1.4, wsb-3.4), screen)
        m.quad((-2.6, belt-2.2, wsb-4.1), (2.8, belt-2.2, wsb-4.1), (2.8, belt+.7, wsb-3.5), (-2.6, belt+.7, wsb-3.5), screen)
        for u in (-12, 5.2, 11):
            m.box(u-1.2, u+1.2, belt-2.4, belt-1.4, wsb-4.0, wsb-3.7, flat("chrome"))
        sf = s["seatf"]
        m.prism(-1.8, 1.8, [(wsb-3.4, belt-3.4), (sf-6, s["seat"]+1.6), (sf-6, floor), (wsb-3.4, floor)], flat("gloss"))
        m.box(-.6, .6, s["seat"]+1.6, s["seat"]+3.6, sf+2.5, sf+4, flat("chrome"))
        m.box(-2.2, 2.2, self.H-3.4, self.H-1.8, self.s["roof"][0][0]-1.5, self.s["roof"][0][0]-.9, flat("gloss"))
        # volante tondo, davanti al guidatore
        cx, cy, cf, r = -6.5, belt-1.4, min(wsb-5.6, sf+9), 3.1
        ring = [(cx + r*math.cos(i*math.pi/5), cy + r*math.sin(i*math.pi/5), cf - .3*r*math.sin(i*math.pi/5)) for i in range(10)]
        for i in range(10):
            m.beam(ring[i], ring[(i+1) % 10], 1.0, flat("gloss", rim=False))
        for i in (0, 5, 7.5):
            a = i*math.pi/5
            m.beam((cx, cy, cf), (cx + r*math.cos(a), cy + r*math.sin(a), cf - .3*r*math.sin(a)), .7, flat("dark", rim=False))
        m.box(cx-1.1, cx+1.1, cy-.9, cy+.9, cf-.5, cf+.5, flat("plastic"))
        # sedili sagomati
        sy = s["seat"]
        htop = min(self.H-2.6, sy+13.5)
        def stitched(p, n, e):
            if abs(abs(abs(p[0])-6.5)-2.1) < .3: return px(col(accent), 1.0)
            k = 1.0 + jitter(p) - (.18 if edge_dist(p, e) < .5 else 0)
            if (p[1] % 2.6) < .45: k -= .1
            return px(col(seat), q(k))
        def chair(cu, f0, top):
            y0 = max(floor, sy-2.2)
            m.prism(cu-3.2, cu+3.2, [(f0+4.5, sy-.2), (f0+4, y0), (f0-4, y0), (f0-4, sy)], stitched)
            for sg in (-1, 1):
                m.prism(cu+sg*3.0, cu+sg*4.4, [(f0+3.5, sy+1.2), (f0-4, sy+2.4), (f0-4, y0), (f0+3.5, y0)], flat(seat))
                m.prism(cu+sg*2.9, cu+sg*4.3, [(f0-2.4, sy+1), (f0-4.6, top-4.4), (f0-6.6, top-4.6), (f0-5.4, sy)], flat(seat))
            m.prism(cu-3.0, cu+3.0, [(f0-3.2, sy), (f0-5.4, top-3.6), (f0-7.4, top-3.9), (f0-5.8, sy)], stitched)
            m.prism(cu-2.0, cu+2.0, [(f0-5.2, top-2.9), (f0-5.8, top), (f0-7.6, top-.4), (f0-7, top-3.1)], flat(seat))
            for sg in (-1, 1):
                m.beam((cu+sg*1.1, top-3.7, f0-6.4), (cu+sg*1.1, top-2.9, f0-6.5), .5, flat("chrome", rim=False))
        for cu in (-6.5, 6.5):
            chair(cu, sf, htop)
        for fr in s.get("file", []):                              # file di sedili singoli (van)
            for cu in (-6.5, 6.5):
                chair(cu, fr, htop)
        if s.get("rearseat", True) and sf-17 > rwb:
            f0 = sf-13
            m.prism(-wi+.4, wi-.4, [(f0+3, sy), (f0+2.6, floor), (f0-4, floor), (f0-4, sy)], flat(seat))
            m.prism(-wi+.4, wi-.4, [(f0-3.4, sy), (f0-5.4, min(htop-3, sy+9)), (f0-7.2, min(htop-3.3, sy+8.7)), (f0-5.8, sy)], flat(seat))
            for cu in (-6.5, 6.5):
                m.box(cu-1.9, cu+1.9, min(htop-3, sy+9), min(htop-.6, sy+11.4), f0-7, f0-5.6, flat(seat))

    # ------------------------------------------------------------ dettagli
    def details(self):
        m, s = self.m, self.s
        m.g = "Details"
        wsb = self.wsb; belt = self.hood[-1][1]
        wc, _ = self.cab_w()
        mc = s.get("mirrorc", s["color"])
        for sg in (-1, 1):                                       # specchietti
            mw = self.w(wsb-3)
            m.beam((sg*(wc+.2), belt+.5, wsb-3), (sg*(mw+1.2), belt+1.4, wsb-3.6), .9, flat("gloss"))
            x0, x1 = mw+.6, mw+4.0
            m.prism(sg*x0, sg*x1, [(wsb-1.8, belt+1.3), (wsb-2.2, belt+3.1), (wsb-4.0, belt+3.4), (wsb-4.4, belt+1.2)], flat(mc))
            m.quad((sg*(x0+.4), belt+1.6, wsb-4.45), (sg*(x1-.4), belt+1.6, wsb-4.45), (sg*(x1-.4), belt+3.0, wsb-4.2),
                   (sg*(x0+.4), belt+3.0, wsb-4.2), flat("mirrorglass"))
            m.box(sg*(x1-1.4), sg*(x1+.1), belt+1.9, belt+2.4, wsb-1.9, wsb-1.6, flat("orange", rim=False))
        for fh in s["_handles"]:                                  # maniglie
            y = self.top(fh) - s.get("drop", 3.0) - .1
            for sg in (-1, 1):
                x = self.w(fh)
                m.box(sg*(x-.3), sg*(x+.45), y-.5, y+.35, fh-1.6, fh+1.6, flat(s.get("handle", "chrome" if s.get("chrome") else "gloss"), rim=False))
        f1, y1 = self.green[0]; f2, y2 = self.green[1]           # tergicristalli
        dx, dy = (f2-f1), (y2-y1)
        at = lambda u, t: (u, y1 + dy*t + .45, f1 + dx*t + .3)
        m.beam(at(-9.5, .03), at(-1.5, .24), .55, flat("black", rim=False))
        m.beam(at(.8, .03), at(8.5, .2), .55, flat("black", rim=False))
        e = self.end; ty = self.tail[-1][1]; wt = self.w(e)
        w = s.get("wing")
        if w == "lip":
            m.prism(-wt+1, wt-1, [(e+3.6, ty+.3), (e-.6, ty+1.5), (e-.8, ty+.5), (e+.6, ty-.4)], flat(s.get("wingc", "carbon")))
        elif w in ("gt", "high"):
            hh = 7.0 if w == "gt" else 5.0
            for sg in (-1, 1):
                m.prism(sg*5.6, sg*7.0, [(e+7.5, ty), (e+4.4, ty+hh), (e+2.8, ty+hh), (e+4.6, ty)], flat("black"))
                m.prism(sg*(wt+.1), sg*(wt+.8), [(e+6, ty+hh-.6), (e+5.4, ty+hh+2.4), (e-.6, ty+hh+2.6), (e-.8, ty+hh-.8)], flat("carbon"))
            m.prism(-wt-.2, wt+.2, [(e+5.8, ty+hh-.4), (e+3, ty+hh+.9), (e-.2, ty+hh+1.5), (e+.2, ty+hh+.4)], flat(s.get("wingc", "carbon")))
        elif w == "duck":
            m.prism(-wt+.6, wt-.6, [(e+5, ty+.2), (e-.4, ty+2.8), (e-1.0, ty+2.2), (e+1.4, ty-.5)], flat(s.get("wingc", s["color"])))
        if s.get("vanrear"):
            coda_van(self)
        if s.get("spare"):
            cy = s.get("sparey", ty-5)
            m.tube((0, cy, e+.1), 7.4, -3.6, flat("tire"),
                   lambda p, n, ed: px(col("tire" if math.hypot(p[0], p[1]-cy) > 5.4 else s["color"]), 1.0 if math.hypot(p[0], p[1]-cy) > 1.4 else 1.4), N=12)
        if s.get("steps"):
            for sg in (-1, 1):
                x = self.w(0)
                m.box(sg*(x-.4), sg*(x+2.0), self.yb-1.8, self.yb-.8, self.ra+self.R+2, self.fa-self.R-2, flat(s["steps"]))
        if s.get("scoop"):
            m.prism(-4, 4, [(wsb+16, self.top(wsb+16)), (wsb+14.5, self.top(wsb+14.5)+2.0), (wsb+6, self.top(wsb+6)+1.7), (wsb+3, self.top(wsb+3)+.4)], flat(s["color"]))
        if s.get("roofbar"):
            f, y = self.green[1]
            m.box(-9, 9, y+1.2, y+2.4, f-3, f-1.4, flat("gloss"))
            for u in (-7, -3.5, 0, 3.5, 7):
                m.box(u-1.1, u+1.1, y+1.4, y+2.2, f-1.4, f-1.1, flat("lamp", rim=False))
        if s.get("splitroof"):                                     # nervature sul cofano (Bugatti)
            for f0, f1 in ((self.end+4, self.rwb), (self.rwb, self.green[-2][0]), (self.green[-2][0], self.green[1][0])):
                y0 = (self.top(f0) if f0 <= self.rwb else self.H) + 1.4
                y1 = (self.top(f1) if f1 <= self.rwb else self.H) + 1.4
                m.beam((0, y0, f0), (0, y1, f1), 1.1, flat(s["accent"], rim=False))

    def build(self):
        s = self.s
        mid = (self.wsb+self.rwb)/2
        if s.get("d4"):
            f0, f2 = min(self.wsb-1.0, self.fa-self.R-.8), self.ra+self.R+1.6
            if s.get("doorf"): f0, f2 = s["doorf"]
            b = (f0+f2)/2
            s["_doors"] = (f0, b, f2); s["_handles"] = (b+3.2, f2+3.2)
            s["pillars"] = [(b, 2.2), (f2, 1.1)] + s.get("xpillars", [])
        elif s.get("doors", 4) == 4:
            s["_doors"] = (self.wsb-1.2, mid+1, self.rwb+4.5)
            s["_handles"] = (mid+4.5, self.rwb+8)
            s.setdefault("pillars", [(mid+1, 1.7)])
        else:
            s["_doors"] = (self.wsb-1.2, s["seatf"]-9)
            s["_handles"] = (s["seatf"]-5.5,)
            s.setdefault("pillars", [(s["seatf"]-9, 1.8)])
        self.m.g = "Body"; self.body(); self.arches()
        self.aero(); self.lights(); self.front()
        self.cabin(); self.interior(); self.details()
        return self.m


# ---------------------------------------------------------------- ruote
def disc(m, hu, r, paint, N=16):
    m.poly([(hu, r*math.sin(2*math.pi*(i+.5)/N), r*math.cos(2*math.pi*(i+.5)/N)) for i in range(N)], paint)


def wheel(R, ww, style, rim="chrome", cal=None):
    """ruota con pneumatico spesso, canale, disco freno e razze incassate (su entrambi i lati)."""
    from motore import flat
    m = Model(0); m.g = "Wheel"
    hw = ww/2; N = 16
    rr = R*.70
    ang = lambda i: 2*math.pi*(i+.5)/N
    P = lambda u, r, a: (u, r*math.sin(a), r*math.cos(a))
    tread = lambda p, n, e: px(col("tire"), 1.25 if abs(p[0]) < .35 or abs(abs(p[0])-hw*.55) < .3 else (.8 if (math.atan2(p[1], p[2])*R) % 2.2 < .6 else 1.05))

    def wall(p, n, e):
        d = math.hypot(p[1], p[2])/R
        if d < .70: return None
        return px(col("tire"), 1.55 if .845 < d < .875 else 1.2 if d > .93 else .85 if d < .76 else 1.0)
    Rt = R
    if style == "dirt":                       # gomma tassellata
        Rt = R - .75
        for i in range(18):
            t = 2*math.pi*i/18
            for u0, u1, sh in ((-hw+.2, -.25, 0), (.25, hw-.2, math.pi/18)):
                a0, a1 = t+sh-.075, t+sh+.075
                m.quad(P(u0, R, a0), P(u1, R, a0), P(u1, R, a1), P(u0, R, a1), flat("tire", rim=False))
                for a_ in (a0, a1):
                    m.quad(P(u0, Rt, a_), P(u1, Rt, a_), P(u1, R, a_), P(u0, R, a_), flat("tire"))
    for i in range(N):
        a0, a1 = ang(i), ang(i+1)
        R_, R = R, Rt
        m.quad(P(-hw+.45, R, a0), P(-hw+.45, R, a1), P(hw-.45, R, a1), P(hw-.45, R, a0), tread)
        for sg in (-1, 1):
            m.quad(P(sg*(hw-.45), R, a0), P(sg*(hw-.45), R, a1), P(sg*hw, R*.93, a1), P(sg*hw, R*.93, a0), flat("tire", rim=False))
            m.quad(P(sg*hw, R*.93, a0), P(sg*hw, R*.93, a1), P(sg*hw, rr, a1), P(sg*hw, rr, a0), wall)
            # labbro del cerchio e canale
            m.quad(P(sg*hw, rr, a0), P(sg*hw, rr, a1), P(sg*(hw-.1), rr*.87, a1), P(sg*(hw-.1), rr*.87, a0), flat(rim, rim=False))
            m.quad(P(sg*(hw-.1), rr*.87, a0), P(sg*(hw-.1), rr*.87, a1), P(sg*(hw-1.5), rr*.84, a1), P(sg*(hw-1.5), rr*.84, a0), flat("dark", rim=False))
        R = R_
    for sg in (-1, 1):
        def brake(p, n, e):
            d = math.hypot(p[1], p[2])
            a = math.atan2(p[1], p[2])
            if cal and rr*.45 < d < rr*.80 and .35 < a < 1.45: return px(col(cal), 1.0)
            if rr*.38 < d < rr*.74: return px(col("disc"), 1.1 if (d % 1.2) < .6 else .85)
            return px(col("black"), 1.0)
        disc(m, sg*(hw-1.5), rr*.85, brake)
        face = sg*(hw-.35)
        def spoke(a, w0, w1, r0=.14, r1=.87, off=0.0, mat=rim):
            c, s_ = math.cos(a), math.sin(a)
            tz, ty = -s_, c
            def v(r, w, o):
                return (face, r*rr*s_ + (w/2+o)*ty, r*rr*c + (w/2+o)*tz)
            m.quad(v(r0, w0, off), v(r1, w1, off), v(r1, -w1, off), v(r0, -w0, off), flat(mat))
        if style == "five":
            for i in range(5): spoke(i*2*math.pi/5 + math.pi/2, rr*.26, rr*.42)
        elif style == "twin5":
            for i in range(5):
                a = i*2*math.pi/5 + math.pi/2
                spoke(a-.13, rr*.12, rr*.15); spoke(a+.13, rr*.12, rr*.15)
        elif style == "six":
            for i in range(6): spoke(i*math.pi/3 + math.pi/2, rr*.15, rr*.24)
        elif style == "multi":
            for i in range(10): spoke(i*math.pi/5 + math.pi/2, rr*.11, rr*.17)
        elif style == "y":
            for i in range(5):
                a = i*2*math.pi/5 + math.pi/2
                spoke(a, rr*.22, rr*.18, .14, .52); spoke(a-.17, rr*.12, rr*.13, .48, .87); spoke(a+.17, rr*.12, rr*.13, .48, .87)
        elif style == "mesh":
            for i in range(14): spoke(i*math.pi/7, rr*.07, rr*.10)
        elif style == "aero":
            def plate(p, n, e):
                d = math.hypot(p[1], p[2])/rr
                a = math.atan2(p[1], p[2])
                if .45 < d < .78 and math.cos(a*6) > .55: return px(col("black"), 1.0)
                return px(col(rim), q(1.05 - (.2 if d > .8 else 0) + (.1 if d < .3 else 0)))
            disc(m, face, rr*.86, plate)
        elif style == "block":          # fuoristrada: 6 razze larghe
            for i in range(6): spoke(i*math.pi/3, rr*.28, rr*.34)
        elif style == "dirt":
            for i in range(18): spoke(i*math.pi/9, rr*.035, rr*.035, .1, .9)
        disc(m, sg*(hw-.15), rr*(.24 if style != "dirt" else .2), flat(rim), 10)
        disc(m, sg*hw, rr*.09, flat("black", rim=False), 8)
    return m

from musi import NOSES, LAMPS
from livree import camo, livrea_lato, livrea_coda, livrea_vano
from furgoni import coda_van
