"""Carrozzerie ricalcate sulle auto vere: misure e profili in millimetri.
d = distanza dal paraurti anteriore, y = altezza da terra, u = distanza dalla mezzeria.
Finestrini, fari, griglie e fughe sono disegnati con i contorni di ogni modello."""
import math
import numpy as np
import motore
from motore import Model, col, px, flat, edge_dist, rgb
from stile import ruota


def cuoci(model, size, res=8.0):
    """come bake(), ma a risoluzione piu' alta: i contorni di fari e finestrini restano netti."""
    prima, motore.RES = motore.RES, res
    try: return motore.bake(model, size)
    finally: motore.RES = prima


def interp(pts, d):
    x, y = zip(*pts)
    return float(np.interp(d, x, y))


def dentro(poly, x, y):
    c = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (y-y0)*(x1-x0)/(y1-y0): c = not c
    return c


def bordo(poly, x, y):
    m = 1e9
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        dx, dy = x1-x0, y1-y0
        t = max(0, min(1, ((x-x0)*dx + (y-y0)*dy)/(dx*dx + dy*dy or 1)))
        m = min(m, math.hypot(x-x0-t*dx, y-y0-t*dy))
    return m


def bordo_esterno(poly, x, y):
    """come bordo(), ma senza la mezzeria: i pezzi speculari si uniscono senza riga in mezzo."""
    return min((linea([a, b], x, y) for a, b in zip(poly, poly[1:] + poly[:1]) if not (a[0] == 0 and b[0] == 0)), default=1e9)


def linea(pts, x, y):
    """distanza da una spezzata aperta."""
    m = 1e9
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        dx, dy = x1-x0, y1-y0
        t = max(0, min(1, ((x-x0)*dx + (y-y0)*dy)/(dx*dx + dy*dy or 1)))
        m = min(m, math.hypot(x-x0-t*dx, y-y0-t*dy))
    return m


TINTE = dict(nero="0e0f11", lucido="1b1c20", plastica="2b2c2f", cromo="c9cacd", argento="9a9da2",
             faro="b9d4ee", led="f4fbff", rosso="c4150f", rossoc="ff3b2c", rossos="6e0f0c",
             freccia="e8861c", bianco="e8e8e6", blu="1d4fb8")


class Sagoma:
    def __init__(self, s):
        self.s = s
        self.L = s["L"]
        self.k = min(18.5, 92000/self.L)/1000                    # unita' per millimetro
        self.R = s["dia"]/2*self.k
        self.m = Model(self.R + 2)
        self.cowl, self.rb = s["cinta"][0][0], s["cinta"][-1][0]

    # coordinate del modello
    def P(self, u, y, d): return (u*self.k, y*self.k, (self.L/2 - d)*self.k)
    def mm(self, p): return abs(p[0])/self.k, p[1]/self.k, self.L/2 - p[2]/self.k

    def W(self, d): return interp(self.s["larghezza"], d)
    def alto(self, d): return interp(self.s["profilo"], d)
    def basso(self, d): return interp(self.s["fondo"], d)
    def cinta(self, d): return interp(self.s["cinta"], d)
    def corpo(self, d):
        """cima della scocca: il profilo fuori dall'abitacolo, la linea di cintura dentro."""
        return self.cinta(d) if self.cowl < d < self.rb else self.alto(d)

    # ------------------------------------------------------------ tinte
    def tinta(self, nome, k=1.0):
        return px(col(TINTE.get(nome, nome)), k)

    def disegni(self, lista, x, y):
        """[(contorno, tinta, cornice_mm o None, tinta cornice)]: l'ultimo che contiene il punto vince."""
        for voce in reversed(lista):
            poly, tinta = voce[0], voce[1]
            if dentro(poly, x, y):
                if len(voce) > 2 and bordo(poly, x, y) < voce[2]: return self.tinta(voce[3])
                if tinta.startswith("barre:"):                  # griglia a lamelle: barre:passo
                    return self.tinta("argento") if (y % float(tinta[6:])) < 16 else self.tinta("nero")
                if tinta.startswith("liste:"):                  # listelli verticali
                    return self.tinta("cromo") if (x % float(tinta[6:])) < 22 else self.tinta("nero")
                if tinta == "vernice": return None
                return self.tinta(tinta)
        return None

    def vernice(self, k=1.0):
        return px(col(self.s["color"]), k)

    def lato(self, p, n, e):
        s = self.s
        u, y, d = self.mm(p)
        for ax in s["assi"]:                                    # vano ruota
            if self.nel_vano(d - ax, y, 0): return None
        c = self.disegni(s.get("fianco", []), d, y)
        if c is not None: return c
        yb, yt = self.basso(d), self.corpo(d)
        h = (y-yb)/max(1, yt-yb)
        if y < yb + s.get("minigonna", 70): return self.tinta("nero", 1.4)
        if s.get("plastica_bassa") and y < s["plastica_bassa"]: return self.tinta("plastica")
        for tratto in s.get("fughe", []):
            if linea(tratto, d, y) < 9: return self.vernice(.55)
        for md, my in s.get("maniglie", []):
            if abs(d-md) < 75 and abs(y-my) < 18: return self.tinta(s.get("c_maniglie", "lucido"))
        for tratto, k in s.get("nervature", []):                # pieghe della lamiera: luce sopra, ombra sotto
            if tratto[0][0] <= d <= tratto[-1][0]:
                q = y - interp(tratto, d)
                if 0 <= q < 16: return self.vernice(1.25)
                if -k*.7 < q < 0: return self.vernice(.82 + .18*min(1, -q/(k*.7)))
        return self.vernice(float(np.interp(h, [0, .18, .45, .62, .84, 1.0], [.76, .88, 1.0, .97, 1.08, 1.2])))

    def sopra(self, p, n, e):
        s = self.s
        u, y, d = self.mm(p)
        c = self.disegni(s.get("cofano", []), u, d)
        if c is not None: return c
        if d < self.cowl:
            for tratto in s.get("pieghe_cofano", []):
                q = linea([(a, b) for b, a in tratto], u, d)
                if q < 22: return self.vernice(.8)
                if q < 48: return self.vernice(1.14)
            if abs(d - (self.cowl-60)) < 12: return self.vernice(.55)
            if d < self.cowl-60 and abs(u - self.W(d)*.80) < 9: return self.vernice(.6)
        return self.vernice(1.13)

    # ------------------------------------------------------------ vano ruota
    def nel_vano(self, dx, y, extra):
        s = self.s
        r = s["dia"]/2
        a = s.get("arco", 55) + extra
        n = 3.6 if s.get("squadrato") else 2.0
        return (abs(dx)/(r+a))**n + (max(0, y-r)/(r+a))**n < 1 and y > r - r*.75

    def passaruota(self):
        m, s = self.m, self.s
        m.g = "Body"
        r = s["dia"]/2
        a = s.get("arco", 55); largo = s.get("cornice", 38); sporgo = s.get("sporgo", 14)
        n = 3.6 if s.get("squadrato") else 2.0
        tinta = s.get("c_arco")
        mat = flat(tinta, rim=False) if tinta else (lambda p, nn, e: self.vernice(1.02))
        for ax in s["assi"]:
            def pt(t, extra, du, giu=False):
                c, sn = math.cos(t), math.sin(t)
                d = ax - (r+extra)*math.copysign(abs(c)**(2/n), c)
                y = r + (r+extra)*math.copysign(abs(sn)**(2/n), sn)
                y = max(y, self.basso(d))
                return self.P(self.W(d)+du, y, d)
            ang = [math.radians(g) for g in (-14, 6, 28, 52, 74, 90, 106, 128, 152, 174, 194)]
            for t0, t1 in zip(ang, ang[1:]):
                i0, i1 = pt(t0, a, sporgo), pt(t1, a, sporgo)
                o0, o1 = pt(t0, a+largo, sporgo*.4), pt(t1, a+largo, sporgo*.4)
                m.both([i0, i1, o1, o0], mat)
                m.both([pt(t0, a, -170), pt(t1, a, -170), i1, i0], flat("141416", rim=False))
            wu = self.W(ax) - s["gomma"] - 90
            m.both([self.P(wu, r*.9, ax-r-a), self.P(wu, r+a, ax-r*.8), self.P(wu, r+a, ax+r*.8), self.P(wu, r*.9, ax+r+a)],
                   flat("0e0f11", rim=False))

    # ------------------------------------------------------------ scocca
    def stazioni(self):
        s = self.s
        base = {self.cowl, self.rb, 0, self.L}
        base |= {d for d, _ in s["profilo"]} | {d for d, _ in s["larghezza"]}
        base |= {ax + k for ax in s["assi"] for k in (-330, 0, 330)}
        base |= {80, 200, self.L-80, self.L-200}
        base = sorted(d for d in base if 0 <= d <= self.L)
        out = [base[0]]
        for d in base[1:]:
            if d - out[-1] > 45 or d in (self.cowl, self.rb, self.L): out.append(d)
        fitte = []
        for a, b in zip(out, out[1:]):
            n = max(1, int((b-a)//330) + (1 if (b-a) > 330 else 0))
            fitte += [a + (b-a)*i/n for i in range(n)]
        return fitte + [out[-1]]

    def sezione(self, d):
        W, T, B = self.W(d), self.corpo(d), self.basso(d)
        mid = B + (T-B)*.56
        abit = self.cowl < d < self.rb
        pts = [(W-95, B), (W-22, B+110), (W, mid), (W-14, T-95), (W-62, T-22)]
        if abit:
            pts.append((self.cab(d)[0], T))
        else:
            pts += [(W-175, T+4), (W*.45, T+self.s.get("bombatura", 28)), (0, T+self.s.get("bombatura", 28)+6)]
        return [self.P(u, y, d) for u, y in pts]

    def scocca(self):
        m = self.m
        m.g = "Body"
        ds = self.stazioni()
        secs = [self.sezione(d) for d in ds]
        mir = lambda p: (-p[0], p[1], p[2])
        for i in range(len(ds)-1):
            A, B = secs[i], secs[i+1]
            nA, nB = len(A), len(B)
            for k in range(8):
                if k+1 >= max(nA, nB): break
                a0, a1 = A[min(k, nA-1)], A[min(k+1, nA-1)]
                b0, b1 = B[min(k, nB-1)], B[min(k+1, nB-1)]
                paint = self.lato if k < 4 else self.sopra
                m.both([a0, b0, b1, a1], paint)
        for sec, quale in ((secs[0], "muso"), (secs[-1], "coda")):
            mezzo = sec[:-1] if len(sec) > 6 else sec
            m.poly(sec + [mir(p) for p in reversed(mezzo)], lambda p, n, e, q=quale: self.faccia(p, n, e, q))

    def faccia(self, p, n, e, quale):
        s = self.s
        u, y, d = self.mm(p)
        c = self.disegni(s[quale], u, y)
        if c is not None: return c
        yb, yt = self.basso(d), self.alto(d)
        if y < yb + s.get("sotto_" + quale, 110): return self.tinta("nero", 1.4)
        return self.vernice(.96 if y < yb+(yt-yb)*.45 else 1.1)

    # ------------------------------------------------------------ abitacolo
    def cab(self, d):
        """mezza larghezza dell'abitacolo alla cintura e al tetto."""
        s = self.s
        W = self.W(d)
        return W - s.get("spalla", 105), min(W - s.get("spalla", 105) - 40, s["tetto"])

    def gx(self, d, y):
        b, t = self.cab(d)
        c = self.cinta(d); cima = self.s["h"]
        k = max(0, min(1, (y-c)/max(1, cima-c)))
        return b + (t-b)*k**1.15

    def vetro(self, y, d, u=0):
        s = self.s
        sf = max(0, min(1, (y - self.cinta(d))/max(1, s["h"] - self.cinta(d))))   # 0 alla base, 1 al tetto
        t = (d*.55 + y*1.3 + u*.5) % 2600
        luce = max(0, 1 - abs(t-420)/170) + .5*max(0, 1 - abs(t-760)/60)
        base = np.array((18, 28, 40)) + np.array((26, 38, 52))*sf
        c = base + (np.array((150, 185, 215)) - base)*min(1, luce)*.55
        return (int(c[0]), int(c[1]), int(c[2]), 222)

    def fiancata_vetri(self, p, n, e):
        s = self.s
        u, y, d = self.mm(p)
        for tratto in s.get("montanti", []):                     # montante nero fra i vetri
            if linea(tratto[0], d, y) < tratto[1] and any(dentro(v, d, y) for v in s["vetri"]): return self.tinta("lucido")
        for v in s["vetri"]:
            if dentro(v, d, y):
                return self.tinta("cromo" if s.get("cromature") else "nero") if bordo(v, d, y) < 28 else self.vetro(y, d)
        c = self.disegni(s.get("fianco", []), d, y)
        if c is not None: return c
        for tratto in s.get("fughe", []):
            if linea(tratto, d, y) < 9: return self.vernice(.55)
        montante = s.get("c_montanti")
        return self.tinta(montante) if montante else self.vernice(.98)

    def cabina(self):
        m, s = self.m, self.s
        m.g = "Roof"
        tc = s.get("roofc") or s["color"]
        a, b = s["parabrezza"]                                   # (cowl, inizio tetto)
        c, z = s["lunotto"]                                      # (fine tetto, base)
        ds = sorted({self.cowl, self.rb, a, b, c, z} | {d for d, _ in s["profilo"] if self.cowl < d < self.rb}
                    | {d for d, _ in s["cinta"]})
        ds = [d for d in ds if self.cowl <= d <= self.rb]
        fitte = []
        for x0, x1 in zip(ds, ds[1:]):
            n = max(1, int(math.ceil((x1-x0)/280)))
            fitte += [x0 + (x1-x0)*i/n for i in range(n)]
        ds = fitte + [ds[-1]]
        for x0, x1 in zip(ds, ds[1:]):
            h0, h1 = self.alto(x0), self.alto(x1)
            c0, c1 = self.cinta(x0), self.cinta(x1)
            h0, h1 = max(h0, c0), max(h1, c1)
            w0, w1 = self.gx(x0, h0), self.gx(x1, h1)
            # fiancata in due fasce, per seguire la bombatura del vetro
            def lato(x, h, cc, t):
                y = cc + (h-cc)*t
                return self.P(self.gx(x, y), y, x)
            for t0, t1 in ((0, .55), (.55, 1)):
                m.both([lato(x0, h0, c0, t0), lato(x1, h1, c1, t0), lato(x1, h1, c1, t1), lato(x0, h0, c0, t1)],
                       self.fiancata_vetri)
            vetro = x1 <= b + 1 or x0 >= c - 1
            def cielo(p, n, e, vetro=vetro, x0=x0, x1=x1):
                u, y, d = self.mm(p)
                g = self.gx(d, y)
                if vetro:
                    if d > c-1:                          # lunotto: cornice misurata in altezza
                        cornice = y > self.alto(c)-45 or y < self.cinta(self.rb)+45
                    else:
                        cornice = abs(d-b) < 45 or d < self.cowl+45
                    if u > g-55 or cornice:
                        return self.tinta("nero") if u <= g-14 or not s.get("c_montanti_tetto") else self.vernice(.95)
                    if d > c and any(abs(y-v) < 7 for v in s.get("sbrinatore", [])): return px(rgb("0d141c"), 1.0, 190)
                    return self.vetro(y, d, u)
                if u > g-60: return self.vernice(.9) if not s.get("c_montanti") else self.tinta(s["c_montanti"])
                for t in s.get("righe_tetto", []):
                    if abs(u-t) < 14: return px(col(tc), .75)
                return px(col(tc), 1.08)
            bomb = 26
            P = self.P
            m.both([P(w0, h0, x0), P(w1, h1, x1), P(w1*.55, h1+bomb, x1), P(w0*.55, h0+bomb, x0)], cielo)
            m.both([P(w0*.55, h0+bomb, x0), P(w1*.55, h1+bomb, x1), P(0, h1+bomb+6, x1), P(0, h0+bomb+6, x0)], cielo)

    def interni(self):
        m, s = self.m, self.s
        m.g = "Interior"
        k = self.k
        buio = lambda c: flat(c, rim=False)
        def box(u0, u1, y0, y1, d0, d1, mat):
            m.box(u0*k, u1*k, y0*k, y1*k, (self.L/2-d1)*k, (self.L/2-d0)*k, mat)
        W = self.W((self.cowl+self.rb)/2) - 160
        pav = self.basso(self.cowl) + 90
        box(-W, W, pav-20, pav, self.cowl-80, self.rb, buio("141416"))
        cc = self.cinta(self.cowl)
        box(-W, W, cc-190, cc-20, self.cowl+40, self.cowl+330, buio("1d1d1f"))
        box(-150, 150, cc-170, cc-50, self.cowl+330, self.cowl+345, buio("2a6f9a"))
        pelle = s.get("pelle", "2b2c2f")
        for d in s["sedili"]:
            for u in (-W*.52, W*.52):
                box(u-230, u+230, pav, pav+200, d-250, d+230, buio(pelle))
                box(u-220, u+220, pav+200, pav+720, d+180, d+300, buio(pelle))
                box(u-120, u+120, pav+720, min(pav+900, s["h"]-170), d+200, d+300, buio(pelle))
        vd = s["sedili"][0] - 430; u = -W*.52; yv = cc - 40
        giro = [self.P(u + 180*math.cos(i*math.pi/5), yv + 180*math.sin(i*math.pi/5), vd) for i in range(10)]
        for i in range(10):
            m.beam(giro[i], giro[(i+1) % 10], 55*k, buio("0e0f11"))

    # ------------------------------------------------------------ coda in rilievo
    def sup(self, y):
        """distanza dal muso della superficie posteriore all'altezza y (dal profilo vero)."""
        d = self.L
        while d > self.L*.6 and self.alto(d) < y: d -= 6
        return d

    def sup_muso(self, y):
        d = 0
        while d < self.L*.3 and self.alto(d) < y: d += 6
        return d

    def rilievo(self, poly, tinta, sporge=30, bordo_mm=16, c_bordo="nero", strisce=(), specchia=True, c_striscia="rossoc", muso=False):
        """pezzo che segue la coda e sporge di 'sporge' mm: contorno in (u,y), strisce = LED o modanature."""
        m = self.m
        m.g = "Lights"
        def disegna(p, n, e, pl=poly):
            u, y, d = self.mm(p)
            u = abs(u) if specchia else self.mm_u(p)
            for tratto, spess in strisce:
                if linea(tratto, u, y) < spess: return self.tinta(c_striscia, 1.12)
            if (bordo_esterno(pl, u, y) if specchia else bordo(pl, u, y)) < bordo_mm: return self.tinta(c_bordo)
            if tinta.startswith("barre:"): return self.tinta("argento" if (y % float(tinta[6:])) < 13 else "nero")
            if tinta.startswith("nido:"):                      # nido d'ape
                p_ = float(tinta[5:]); riga = int(y // (p_*.62))
                x = (u + (p_/2 if riga % 2 else 0)) % p_
                return self.tinta("48494d" if x < 10 or (y % (p_*.62)) < 9 else "nero")
            if tinta == "vernice": return self.vernice(1.1)
            if tinta == "bianco":                              # targa: finti caratteri
                alto = max(v for _, v in pl) - min(v for _, v in pl)
                q = (y - min(v for _, v in pl))/alto
                if .24 < q < .76 and u < 185 and (u % 52) < 30 and not 62 < u < 80: return self.tinta("lucido")
            return self.tinta(tinta, 1.12 if y > (min(v for _, v in pl) + max(v for _, v in pl))/2 else .92)
        ys = [y for _, y in poly]
        y0, y1 = min(ys), max(ys)
        n = max(1, int(math.ceil((y1-y0)/55)))
        tagli = [y0 + (y1-y0)*i/n for i in range(n+1)]
        def taglia(pts, lim, sopra):
            out = []
            for a, b in zip(pts, pts[1:] + pts[:1]):
                ia, ib = (a[1] >= lim) == sopra, (b[1] >= lim) == sopra
                if ia: out.append(a)
                if ia != ib:
                    t = (lim-a[1])/(b[1]-a[1]); out.append((a[0]+(b[0]-a[0])*t, lim))
            return out
        pos = (lambda sg, u, y, off: self.P(sg*u, y, self.sup_muso(y) - off)) if muso else \
              (lambda sg, u, y, off: self.P(sg*u, y, self.sup(y) + off))
        segni = (1, -1) if specchia else (1,)
        for a, b in zip(tagli, tagli[1:]):
            fetta = taglia(taglia(poly, a, True), b, False)
            if len(fetta) < 3: continue
            for sg in segni:
                m.poly([pos(sg, u, y, sporge) for u, y in fetta], disegna)
        fianco = flat(TINTE.get(c_bordo, c_bordo), rim=False) if c_bordo != "vernice" else (lambda p, n, e: self.vernice(.9))
        for a, b in zip(poly, poly[1:] + poly[:1]):
            if specchia and a[0] == 0 and b[0] == 0: continue
            k = max(1, int(math.ceil(abs(b[1]-a[1])/90)))
            pts = [(a[0]+(b[0]-a[0])*i/k, a[1]+(b[1]-a[1])*i/k) for i in range(k+1)]
            for (u0, v0), (u1, v1) in zip(pts, pts[1:]):
                for sg in segni:
                    m.quad(pos(sg, u0, v0, sporge), pos(sg, u1, v1, sporge), pos(sg, u1, v1, -25), pos(sg, u0, v0, -25), fianco)

    def mm_u(self, p): return p[0]/self.k

    def coda3d(self):
        for chiave, davanti in (("coda3d", False), ("muso3d", True)):
            for pezzo in self.s.get(chiave, []):
                extra = dict(pezzo[2]) if len(pezzo) > 2 else {}
                if davanti: extra["muso"] = True; extra.setdefault("c_striscia", "led")
                self.rilievo(pezzo[0], pezzo[1], **extra)

    # ------------------------------------------------------------ dettagli
    def dettagli(self):
        m, s = self.m, self.s
        m.g = "Details"
        k = self.k
        def box(u0, u1, y0, y1, d0, d1, mat):
            m.box(u0*k, u1*k, y0*k, y1*k, (self.L/2-d1)*k, (self.L/2-d0)*k, mat)
        md, my = s["specchi"]
        mc = s.get("mirrorc", s["color"])
        for sg in (-1, 1):
            g = self.gx(md, my)
            m.beam(self.P(sg*(g-20), my-40, md), self.P(sg*(g+110), my-10, md+30), 60*k, flat("1b1c20", rim=False))
            x0, x1 = sorted((sg*(g+80), sg*(g+275)))
            sagoma = [(md-45, my+5), (md+10, my+80), (md+105, my+92), (md+150, my+45), (md+125, my-45), (md+25, my-50)]
            m.prism(x0*k, x1*k, [((self.L/2-d)*k, y*k) for d, y in sagoma], flat(mc, rim=False))
            box(x0+25, x1-25, my-20, my+60, md+148, md+156, flat("7f97a8", rim=False))
            box(x0-4, x1+4, my+8, my+24, md-48, md+40, flat("e8861c", rim=False))
        for u0, u1, y0, y1, d0, d1, c in s.get("blocchi", []):
            box(u0, u1, y0, y1, d0, d1, flat(s["color"] if c == "vernice" else TINTE.get(c, c), rim=False))
            if u0 > 0: box(-u1, -u0, y0, y1, d0, d1, flat(s["color"] if c == "vernice" else TINTE.get(c, c), rim=False))
        for tratto, spess, c in s.get("barre", []):
            for sg in (-1, 1):
                for (d0, y0), (d1, y1) in zip(tratto, tratto[1:]):
                    m.beam(self.P(sg*(self.gx(d0, y0)-70), y0, d0), self.P(sg*(self.gx(d1, y1)-70), y1, d1),
                           spess*k, flat(TINTE.get(c, c), rim=False))
        for u, y, r in s.get("scarichi", []):
            for sg in (-1, 1):
                m.tube((sg*u*k, y*k, (self.L/2 - self.L + 90)*k), r*k, -130*k, flat("9a9da2", rim=False), flat("0e0f11", rim=False))

    def ruote(self):
        s = self.s
        if s.get("cerchio_sport"): rim = cerchio_sport(self.R, s["gomma"]*self.k, s.get("pinza"), *s["cerchio_sport"])
        else: rim = ruota(self.R, s["gomma"]*self.k, s.get("cerchio", "twin5"), "silver", s.get("pinza"))
        track = (self.W(s["assi"][0]) - s["gomma"]/2 - 15)*self.k
        return rim, track

    def build(self):
        self.scocca(); self.passaruota(); self.interni(); self.cabina(); self.coda3d(); self.dettagli()
        return self.m


def cerchio_sport(R, ww, pinza, chiaro="c3c6ca", scuro="17181a"):
    """gomma ribassata e cerchio grande a cinque razze doppie."""
    m = Model(0); m.g = "Wheel"
    hw = ww/2; N = 24
    rr = R*.77
    P = lambda u, r, i: (u, r*math.sin(2*math.pi*i/N), r*math.cos(2*math.pi*i/N))
    tono = lambda c, k=1.0: (lambda p, n, e: px(col(c), k))
    for i in range(N):
        m.quad(P(-hw+.45, R, i), P(-hw+.45, R, i+1), P(hw-.45, R, i+1), P(hw-.45, R, i), tono("1c1d20"))
        for sg in (-1, 1):
            m.quad(P(sg*(hw-.45), R, i), P(sg*(hw-.45), R, i+1), P(sg*hw, R*.93, i+1), P(sg*hw, R*.93, i), tono("26272a", 1.2))
            m.quad(P(sg*hw, R*.93, i), P(sg*hw, R*.93, i+1), P(sg*hw, rr, i+1), P(sg*hw, rr, i), tono("1c1d20"))
            m.quad(P(sg*hw, rr, i), P(sg*hw, rr, i+1), P(sg*(hw-.45), rr*.91, i+1), P(sg*(hw-.45), rr*.91, i), tono(chiaro, 1.08))
    for sg in (-1, 1):
        def fondo(p, n, e):
            d = math.hypot(p[1], p[2])/rr; a = math.atan2(p[1], p[2])
            if pinza and .42 < d < .80 and -.25 < a < .95: return px(col(pinza), 1.1)
            if .3 < d < .74: return px(col("77797d"), 1.0 if int(d*22) % 2 else .86)
            return px(col(scuro), 1.0)
        def razze(p, n, e):
            r = math.hypot(p[1], p[2]); d = r/rr; a = math.atan2(p[1], p[2])
            if d < .09: return px(col(scuro), 1.0)
            if d < .24: return px(col(chiaro), 1.12)
            if d > .83: return px(col(chiaro), 1.0)
            passo = 2*math.pi/5
            q = (a - math.pi/2 + passo/2) % passo - passo/2          # angolo dalla razza piu' vicina
            scarto = abs(q)*r
            larg = rr*(.075 + .13*d)
            if scarto < larg and scarto > rr*.028: return px(col(chiaro), 1.1 if q > 0 else .88)
            return None
        m.poly([P(sg*(hw-.9), rr*.92, i) for i in range(N)], fondo)
        m.poly([P(sg*(hw-.4), rr*.92, i) for i in range(N)], razze)
    return m


# ================================================================= le auto vere
def rett(x0, x1, y0, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


# ---------------- Audi RS3 Sportback (8Y): 4389 x 1851 x 1436, passo 2631
RS3 = dict(
    color="579c34", roofc="17181a", mirrorc="1b1c20", L=4389, h=1436, gomma=265, assi=(895, 3526),
    larghezza=[(0, 690), (90, 815), (300, 900), (895, 940), (1450, 895), (2000, 890), (2900, 900), (3526, 945), (4050, 905), (4290, 825), (4389, 740)],
    profilo=[(0, 690), (55, 755), (170, 805), (500, 880), (900, 940), (1350, 985), (2050, 1355), (2400, 1428), (2750, 1436),
             (3200, 1405), (3650, 1350), (3870, 1310), (4180, 1065), (4300, 980), (4389, 820)],
    fondo=[(0, 190), (300, 150), (895, 175), (3526, 190), (4000, 260), (4389, 340)],
    cinta=[(1350, 985), (2000, 985), (2900, 1015), (3500, 1065), (3800, 1100), (4180, 1065)],
    tetto=600, parabrezza=(1350, 2080), lunotto=(3830, 4180),
    vetri=[[(1500, 1000), (1720, 1130), (2090, 1325), (2420, 1385), (2900, 1380), (3300, 1340), (3620, 1250), (3700, 1185), (3560, 1085), (2900, 1035), (2000, 1000)]],
    montanti=[([(2590, 990), (2630, 1400)], 55), ([(3330, 1040), (3390, 1345)], 22)],
    fughe=[[(1360, 975), (1310, 700), (1340, 290), (3060, 290)], [(2600, 1000), (2600, 290)], [(3350, 1045), (3420, 800), (3060, 480), (3060, 290)]],
    maniglie=[(2420, 885), (3240, 920)],
    nervature=[([(240, 755), (1300, 850), (2600, 890), (3600, 975), (4200, 960)], 70), ([(1320, 440), (3060, 470)], 120)],
    pieghe_cofano=[[(200, 330), (1290, 560)]],
    fianco=[([(25, 705), (180, 765), (470, 812), (400, 735), (190, 675), (40, 655)], "faro", 16, "nero"),
            ([(4090, 975), (4389, 975), (4389, 885), (4210, 895)], "rosso", 14, "rossos"),
            (rett(1300, 3100, 190, 255), "lucido")],
    cofano=[],
    muso=[(rett(-1, 760, 175, 235), "lucido")],
    coda=[(rett(-1, 700, 590, 612), "lucido")],
    sbrinatore=[1120, 1170, 1220, 1270],
    coda3d=[
        ([(285, 940), (420, 985), (770, 975), (800, 930), (770, 860), (560, 850), (400, 890)], "rossos",
         dict(sporge=34, strisce=[([(330, 940), (440, 962), (760, 950)], 11), ([(760, 950), (755, 885)], 11),
                                  ([(500, 925), (545, 878)], 9), ([(590, 925), (635, 878)], 9), ([(680, 925), (722, 878)], 9)])),
        ([(0, 925), (285, 940), (285, 905), (0, 890)], "lucido", dict(sporge=16, bordo_mm=4)),
        ([(0, 870), (80, 868), (80, 838), (0, 838)], "cromo", dict(sporge=24, bordo_mm=5)),
        ([(0, 815), (320, 812), (300, 665), (0, 665)], "nero", dict(sporge=2, bordo_mm=26, c_bordo="lucido")),
        ([(0, 795), (255, 795), (255, 685), (0, 685)], "bianco", dict(sporge=12, bordo_mm=3)),
        ([(195, 795), (255, 795), (255, 685), (195, 685)], "blu", dict(sporge=16, bordo_mm=2, c_bordo="blu")),
        ([(0, 610), (610, 615), (790, 590), (800, 310), (690, 245), (0, 235)], "lucido", dict(sporge=24)),
        ([(660, 560), (760, 540), (770, 370), (690, 330)], "barre:52", dict(sporge=40, c_bordo="lucido")),
        ([(470, 440), (640, 440), (668, 400), (668, 350), (640, 312), (470, 312), (442, 350), (442, 400)], "cromo",
         dict(sporge=60, bordo_mm=14, c_bordo="argento")),
        ([(482, 418), (628, 418), (645, 376), (628, 334), (482, 334), (465, 376)], "nero", dict(sporge=66, bordo_mm=3)),
        ([(0, 330), (30, 330), (30, 230), (0, 230)], "plastica", dict(sporge=80)),
        ([(150, 335), (180, 335), (180, 235), (150, 235)], "plastica", dict(sporge=80)),
        ([(300, 335), (330, 335), (330, 240), (300, 240)], "plastica", dict(sporge=80)),
        ([(620, 650), (760, 650), (750, 622), (625, 622)], "rosso", dict(sporge=34, bordo_mm=6)),
        ([(0, 1318), (170, 1316), (170, 1296), (0, 1296)], "rosso", dict(sporge=60, bordo_mm=4)),
        ([(-20, 1078), (30, 1075), (330, 1180), (315, 1200), (-30, 1105)], "lucido", dict(sporge=28, bordo_mm=3, specchia=False)),
    ],
    specchi=(1560, 1060), sedili=(2150, 3050),
    blocchi=[(-540, 540, 1322, 1362, 3780, 3985, "lucido"), (-22, 22, 1420, 1500, 3200, 3380, "lucido")],
    pinza="c8141a",
    muso3d=[
        ([(0, 735), (330, 728), (455, 600), (360, 335), (0, 325)], "argento", dict(sporge=14, bordo_mm=8)),
        ([(0, 705), (310, 700), (420, 595), (340, 365), (0, 355)], "nido:80", dict(sporge=19, bordo_mm=18, c_bordo="lucido")),
        ([(455, 668), (610, 700), (815, 722), (830, 668), (700, 625), (500, 622)], "1a2430",
         dict(sporge=22, bordo_mm=15, strisce=[([(480, 645), (700, 655), (815, 705)], 13), ([(560, 690), (615, 650)], 9), ([(660, 700), (715, 662)], 9)])),
        ([(480, 560), (775, 575), (800, 300), (640, 255), (520, 300)], "nido:60", dict(sporge=16, bordo_mm=30, c_bordo="lucido")),
        ([(0, 285), (700, 275), (780, 200), (0, 190)], "lucido", dict(sporge=38, bordo_mm=6, c_bordo="plastica")),
        ([(0, 470), (255, 470), (255, 375), (0, 375)], "bianco", dict(sporge=26, bordo_mm=3)),
        ([(195, 470), (255, 470), (255, 375), (195, 375)], "blu", dict(sporge=29, bordo_mm=2, c_bordo="blu")),
    ],
    dia=665, arco=34, cornice=22, cerchio_sport=("c3c6ca", "17181a"),
)

# ---------------- BMW M4 Competition (G82): 4794 x 1887 x 1393, passo 2857
M4 = dict(
    color="e6d41c", roofc="17181a", mirrorc="1b1c20", L=4794, h=1393, gomma=285, assi=(880, 3737),
    larghezza=[(0, 700), (110, 840), (350, 915), (880, 955), (1500, 898), (2200, 893), (2900, 905), (3737, 965), (4400, 915), (4680, 840), (4794, 760)],
    profilo=[(0, 770), (60, 800), (220, 825), (700, 885), (1200, 935), (1780, 975), (2450, 1310), (2750, 1383), (3050, 1393),
             (3450, 1355), (3850, 1250), (4220, 1105), (4560, 1085), (4700, 1105), (4794, 900)],
    fondo=[(0, 180), (350, 135), (880, 160), (3737, 170), (4300, 280), (4794, 380)],
    cinta=[(1780, 975), (2500, 975), (3300, 1010), (3750, 1060), (4220, 1105)],
    tetto=585, parabrezza=(1780, 2520), lunotto=(3330, 4220),
    vetri=[[(1930, 990), (2150, 1130), (2500, 1290), (2820, 1335), (3200, 1320), (3550, 1245), (3830, 1150), (3860, 1115), (3700, 1050), (3300, 1022), (2500, 990)]],
    montanti=[([(3030, 990), (3100, 1360)], 38)],
    fughe=[[(1740, 965), (1660, 700), (1730, 280), (3080, 280), (3140, 600), (3060, 995)]],
    maniglie=[(2920, 880)],
    nervature=[([(300, 765), (1700, 850), (3000, 880), (3800, 985), (4650, 950)], 70), ([(1650, 400), (3100, 430)], 150)],
    pieghe_cofano=[[(180, 190), (1300, 300), (1710, 520)]],
    fianco=[([(30, 718), (220, 775), (560, 808), (470, 742), (200, 690), (45, 672)], "faro", 16, "nero"),
            ([(1390, 580), (1520, 690), (1565, 690), (1475, 390), (1390, 370)], "nero", 18, "lucido"),
            ([(4480, 1005), (4770, 975), (4790, 890), (4600, 900)], "rosso", 14, "rossos"),
            (rett(1320, 3300, 135, 245), "lucido")],
    cofano=[],
    muso=[(rett(-1, 760, 150, 220), "lucido")],
    coda=[(rett(-1, 820, 1040, 1052), "lucido")],
    sbrinatore=[1170, 1220, 1270],
    coda3d=[
        ([(300, 985), (470, 1020), (800, 1010), (835, 960), (820, 835), (720, 825), (690, 925), (470, 940), (320, 950)], "rossos",
         dict(sporge=40, strisce=[([(345, 968), (480, 992), (775, 982), (778, 862)], 13), ([(560, 962), (752, 958), (755, 868)], 7)])),
        ([(0, 962), (95, 962), (95, 922), (0, 922)], "cromo", dict(sporge=18, bordo_mm=6, c_bordo="lucido")),
        ([(0, 850), (330, 848), (300, 665), (0, 665)], "nero", dict(sporge=2, bordo_mm=24, c_bordo="lucido")),
        ([(0, 825), (260, 825), (260, 705), (0, 705)], "bianco", dict(sporge=12, bordo_mm=3)),
        ([(200, 825), (260, 825), (260, 705), (200, 705)], "blu", dict(sporge=16, bordo_mm=2, c_bordo="blu")),
        ([(0, 600), (560, 615), (800, 585), (820, 300), (700, 215), (0, 205)], "lucido", dict(sporge=26)),
        ([(660, 565), (780, 550), (790, 380), (730, 330), (690, 470)], "barre:56", dict(sporge=44, c_bordo="lucido")),
        ([(406, 330), (391, 375), (353, 402), (307, 402), (269, 375), (254, 330), (269, 285), (307, 258), (353, 258), (391, 285)], "cromo", dict(sporge=72, bordo_mm=12, c_bordo="argento")),
        ([(380, 330), (370, 359), (345, 378), (315, 378), (290, 359), (280, 330), (290, 301), (315, 282), (345, 282), (370, 301)], "nero", dict(sporge=76, bordo_mm=3)),
        ([(576, 330), (561, 375), (523, 402), (477, 402), (439, 375), (424, 330), (439, 285), (477, 258), (523, 258), (561, 285)], "cromo", dict(sporge=72, bordo_mm=12, c_bordo="argento")),
        ([(550, 330), (540, 359), (515, 378), (485, 378), (460, 359), (450, 330), (460, 301), (485, 282), (515, 282), (540, 301)], "nero", dict(sporge=76, bordo_mm=3)),
        ([(0, 330), (30, 330), (30, 195), (0, 195)], "plastica", dict(sporge=60)),
        ([(120, 330), (150, 330), (150, 200), (120, 200)], "plastica", dict(sporge=60)),
        ([(630, 650), (770, 645), (765, 620), (635, 622)], "rosso", dict(sporge=34, bordo_mm=6)),
    ],
    specchi=(1990, 1050), sedili=(2650, 3450),
    blocchi=[(-610, 610, 1103, 1132, 4585, 4772, "lucido"), (-130, 130, 1108, 1128, 4770, 4790, "rosso"),
             (-22, 22, 1370, 1455, 3350, 3540, "lucido")],
    pinza="2d6fd0",
    muso3d=[
        ([(16, 300), (40, 755), (245, 772), (385, 660), (362, 335), (248, 232), (70, 232)], "argento", dict(sporge=24, bordo_mm=10)),
        ([(44, 325), (66, 725), (232, 742), (352, 648), (332, 350), (232, 262), (88, 262)], "barre:74", dict(sporge=31, bordo_mm=20, c_bordo="lucido")),
        ([(430, 672), (560, 705), (815, 728), (835, 665), (680, 630), (470, 635)], "1a2430",
         dict(sporge=19, bordo_mm=15, strisce=[([(505, 655), (545, 690), (610, 668), (655, 700), (715, 678), (805, 712)], 11)])),
        ([(430, 560), (640, 590), (820, 600), (845, 270), (640, 215), (560, 330)], "nido:70", dict(sporge=18, bordo_mm=40, c_bordo="lucido")),
        ([(0, 215), (700, 205), (800, 140), (0, 135)], "lucido", dict(sporge=44, bordo_mm=6, c_bordo="plastica")),
        ([(0, 345), (240, 345), (240, 250), (0, 250)], "bianco", dict(sporge=38, bordo_mm=3)),
        ([(180, 345), (240, 345), (240, 250), (180, 250)], "blu", dict(sporge=41, bordo_mm=2, c_bordo="blu")),
    ],
    dia=700, arco=34, cornice=22, cerchio_sport=("8d9096", "121315"),
)

# ---------------- Fiat Panda City Cross: 3705 x 1662 x 1630, passo 2300
PANDA = dict(
    color="dc1a1e", mirrorc="26272a", L=3705, h=1560, dia=610, gomma=195, assi=(755, 3055), squadrato=True,
    arco=55, cornice=85, c_arco="2b2c2f", plastica_bassa=420, spalla=55, bombatura=30, cerchio="five",
    larghezza=[(0, 640), (80, 760), (260, 815), (755, 831), (1200, 815), (2500, 815), (3055, 831), (3500, 815), (3660, 780), (3705, 720)],
    profilo=[(0, 790), (60, 880), (180, 940), (500, 1020), (900, 1075), (1600, 1475), (1950, 1550), (2500, 1560),
             (3100, 1548), (3500, 1525), (3600, 1480), (3668, 1100), (3695, 900), (3705, 700)],
    fondo=[(0, 280), (300, 230), (755, 260), (3055, 280), (3705, 380)],
    cinta=[(900, 1075), (1500, 1065), (2600, 1075), (3300, 1105), (3668, 1100)],
    tetto=660, parabrezza=(900, 1620), lunotto=(3540, 3668),
    vetri=[[(1080, 1095), (1630, 1430), (1720, 1465), (2170, 1470), (2170, 1105)],
           [(2270, 1470), (2850, 1470), (2900, 1420), (2900, 1130), (2860, 1105), (2270, 1105)],
           [(3030, 1180), (3080, 1135), (3330, 1145), (3390, 1200), (3370, 1410), (3320, 1455), (3070, 1455), (3030, 1400)]],
    c_montanti=None,
    fughe=[[(1060, 1075), (990, 800), (1060, 420), (2170, 420), (2210, 1080)], [(2230, 1080), (2230, 420), (2720, 420), (2960, 780), (2970, 1100)]],
    maniglie=[(2020, 975), (2800, 985)],
    nervature=[([(1050, 640), (3000, 650)], 60)],
    pieghe_cofano=[[(200, 420), (880, 520)]],
    fianco=[([(20, 760), (130, 850), (260, 860), (240, 700), (30, 680)], "faro", 22, "nero"),
            ([(3520, 1500), (3600, 1470), (3680, 1060), (3560, 1060)], "rosso", 18, "rossos"),
            (rett(1260, 2560, 470, 560), "plastica"),
            (rett(0, 230, 280, 640), "plastica")],
    cofano=[],
    muso=[([(0, 790), (390, 790), (420, 835), (0, 845)], "nero", 20, "cromo"),                          # feritoia
          ([(430, 660), (480, 630), (690, 640), (730, 690), (720, 830), (680, 860), (470, 850), (430, 810)], "faro", 34, "nero"),
          ([(530, 700), (640, 700), (660, 745), (640, 790), (535, 790), (510, 745)], "led", 20, "argento"),
          (rett(-1, 720, 270, 590), "plastica"),
          ([(0, 330), (330, 330), (400, 470), (0, 470)], "barre:55"),
          (rett(-1, 255, 490, 605), "bianco"), (rett(190, 255, 490, 605), "blu"),
          ([(480, 330), (660, 330), (660, 420), (500, 420)], "faro", 15, "nero"),
          (rett(-1, 420, 270, 320), "argento"),
          ([(0, 700), (60, 730), (0, 760), (-60, 730)], "cromo")],
    coda=[(rett(-1, 700, 280, 300), "plastica")],
    sbrinatore=[1180, 1240, 1300, 1360],
    coda3d=[
        ([(585, 1470), (690, 1465), (735, 1380), (745, 1085), (700, 1050), (600, 1065), (570, 1200)], "rosso",
         dict(sporge=38, strisce=[([(625, 1420), (645, 1100)], 12)])),
        ([(585, 1235), (735, 1235), (740, 1160), (592, 1160)], "bianco", dict(sporge=46, bordo_mm=10)),
        ([(592, 1155), (738, 1155), (742, 1095), (600, 1095)], "freccia", dict(sporge=46, bordo_mm=8)),
        ([(0, 1030), (530, 1030), (540, 650), (0, 650)], "vernice", dict(sporge=18, bordo_mm=7)),
        ([(0, 990), (170, 990), (170, 945), (0, 945)], "lucido", dict(sporge=40, bordo_mm=4)),
        ([(0, 880), (270, 880), (270, 740), (0, 740)], "bianco", dict(sporge=30, bordo_mm=12)),
        ([(205, 868), (258, 868), (258, 752), (205, 752)], "blu", dict(sporge=34, bordo_mm=2, c_bordo="blu")),
        ([(0, 640), (700, 640), (760, 560), (750, 330), (640, 280), (0, 275)], "plastica", dict(sporge=55, bordo_mm=14, c_bordo="lucido")),
        ([(0, 400), (360, 400), (300, 285), (0, 285)], "argento", dict(sporge=75, bordo_mm=8)),
        ([(520, 520), (680, 520), (680, 470), (520, 470)], "rosso", dict(sporge=72, bordo_mm=8)),
        ([(-30, 1140), (20, 1140), (380, 1260), (365, 1285), (-30, 1175)], "lucido", dict(sporge=28, bordo_mm=3, specchia=False)),
        ([(0, 1505), (190, 1502), (190, 1475), (0, 1475)], "rosso", dict(sporge=70, bordo_mm=4)),
    ],
    specchi=(1180, 1130), sedili=(1850, 2700),
    blocchi=[(-430, 430, 1495, 1532, 3480, 3650, "vernice"), (-20, 20, 1560, 1640, 3050, 3220, "lucido")],

    barre=[([(1900, 1590), (2200, 1625), (3150, 1620), (3350, 1580)], 55, "lucido")],
)

AUTO = dict(rs3=RS3, m4=M4, panda=PANDA)
