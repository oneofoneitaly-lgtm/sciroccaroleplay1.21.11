"""Auto con la forma liscia del modello 3D e la texture dipinta a pixel come i primi veicoli.
I disegni (finestrini, fari, griglie, fughe) sono poligoni in coordinate delle viste di riferimento: vedi
auto_dipinte.py. Pixel di 1/3 di unita' = 48 texel per blocco, come il resto del catalogo - @Adryh01"""
import numpy as np
from scipy.spatial import cKDTree

import motore
import glbauto as G
import liscio
from stile import ruota

PIXEL = 3.0                 # pixel di disegno per unita' auto
TEXEL = 12.0                # texel di atlante per unita' (4 per pixel: i bordi restano netti)
S_RIF = 14.0                # scala delle viste di riferimento


# ------------------------------------------------------------------ dalle viste di riferimento alle unita' auto
def da_lato(pts):  return np.array([(-48 + x/S_RIF, -2 + (490 - y)/S_RIF) for x, y in pts])      # (f, y)
def da_alto(pts):  return np.array([(-48 + x/S_RIF, -23 + (644 - y)/S_RIF) for x, y in pts])     # (f, u)
def da_muso(pts):  return np.array([(-24 + x/S_RIF, -2 + (490 - y)/S_RIF) for x, y in pts])      # (u, y)


def dentro_(P, poli):
    x, y = P[:, 0], P[:, 1]
    inside = np.zeros(len(P), bool)
    for i in range(len(poli)):
        ax, ay = poli[i]; bx, by = poli[(i+1) % len(poli)]
        if ay != by:
            inside ^= ((ay > y) != (by > y)) & (x < ax + (y-ay)*(bx-ax)/(by-ay))
    return inside


def distanza(P, poli, chiuso=True):
    d = np.full(len(P), 1e9)
    for i in range(len(poli) if chiuso else len(poli)-1):
        a = poli[i]; e = poli[(i+1) % len(poli)] - a
        t = np.clip((P - a) @ e/(e @ e + 1e-12), 0, 1)
        d = np.minimum(d, np.linalg.norm(P - a - t[:, None]*e, axis=1))
    return d


# ------------------------------------------------------------------ pennello
class Tela:
    """i pixel da colorare: punto (u,y,f) agganciato alla griglia e vista da cui si guarda."""
    def __init__(self, p, n):
        self.p = (np.floor(p*PIXEL) + .5)/PIXEL
        self.n = n
        self.u, self.y, self.f = self.p.T
        a = np.abs(n)
        self.lato = (a[:, 0] >= .85*np.maximum(n[:, 1], a[:, 2]))
        self.alto = ~self.lato & (n[:, 1] >= a[:, 2])
        self.muso = ~self.lato & ~self.alto & (n[:, 2] > 0)
        self.coda = ~self.lato & ~self.alto & (n[:, 2] <= 0)
        self.col = np.zeros((len(p), 3)); self.k = np.ones(len(p))
        self.tinto = np.ones(len(p), bool)               # carrozzeria: prende il colore del meccanico
        self.alfa = np.ones(len(p), bool)

    def vista(self, v):
        if v == "lato": return self.lato, np.stack([self.f, self.y], 1)
        if v == "alto": return self.alto, np.stack([self.f, np.abs(self.u)], 1)
        sel = self.muso if v == "muso" else self.coda
        return sel, np.stack([-np.abs(self.u), self.y], 1)            # meta' sinistra specchiata

    def metti(self, sel, colore, k=None):
        """colore "carrozzeria" = vernice; altrimenti esadecimale."""
        if colore == "carrozzeria":
            self.tinto[sel] = True
        else:
            self.tinto[sel] = False
            self.col[sel] = motore.col(colore)
            self.k[sel] = 1.0
        if k is not None: self.k[sel] = k

    def poli(self, v, pts, colore, k=None, bordo=None, solo=None):
        vis, P = self.vista(v)
        if solo is not None: vis = vis & solo
        sel = vis & dentro_(P, pts)
        self.metti(sel, colore, k)
        if bordo:
            self.metti(sel & (distanza(P, pts) < bordo[0]), bordo[1])
        return sel

    def linea(self, v, pts, colore, largo=.34, k=None):
        vis, P = self.vista(v)
        self.metti(vis & (distanza(P, pts, False) <= largo/2 + .01), colore, k)


# ------------------------------------------------------------------ geometria + cottura
def pelle_liscia(base, quanti=4600):
    """la forma continua con anche i vetri chiusi: i finestrini li apre il disegno, a bordo netto."""
    mats, TEX, R = base["mats"], base["TEX"], base["R"]
    P, N, _, _ = liscio.campioni(base["corpo_mesh"], mats, TEX, base["vernice"], .2)
    Pv, Nv, _, _ = liscio.campioni(base["vetri_mesh"], mats, TEX, base["vernice"], .2)
    P, N = np.vstack([P, Pv]), np.vstack([N, Nv])
    zs = [c[2] for c in base["centri"]]; w = base["misure"][0]*.34
    X, Z = np.meshgrid(np.arange(-w, w, .2), np.arange(min(zs)-R, max(zs)+R, .2))
    fondo = np.stack([X.ravel(), np.full(X.size, R*.62), Z.ravel()], 1)
    q = [np.array([x, R*.62, z]) for x, z in ((-w, min(zs)-R), (w, min(zs)-R), (w, max(zs)+R), (-w, max(zs)+R))]
    lastra = np.array([[q[0], q[1], q[2]], [q[0], q[2], q[3]]])
    return liscio.visti(liscio.fodera(P, N, fondo, quanti), lastra)


def normali_morbide(T, giri=4):
    """normali ai vertici, mediate coi vicini: le viste cambiano lungo linee pulite."""
    P = T.reshape(-1, 3)
    _, primo, inv = np.unique(np.round(P*50).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    F = inv.reshape(-1, 3)
    nf = np.cross(T[:, 1]-T[:, 0], T[:, 2]-T[:, 0])
    V = np.zeros((len(primo), 3))
    for i in range(3): np.add.at(V, F[:, i], nf)
    for _ in range(giri):
        V /= np.linalg.norm(V, axis=1, keepdims=True) + 1e-12
        faccia = V[F].sum(1)
        nuovo = V*2
        for i in range(3): np.add.at(nuovo, F[:, i], faccia/3)
        V = nuovo
    V /= np.linalg.norm(V, axis=1, keepdims=True) + 1e-12
    return V[F]


def cuoci(T, disegna):
    albero = cKDTree(T.reshape(-1, 3))
    NV = normali_morbide(T)
    forme = liscio.orienta(T, albero, np.zeros((len(T)*3, 3)), True)
    area = sum(np.prod(q.max(0) - q.min(0) + 2*liscio.ORLO) for *_, q in forme)*1.25
    res = min(TEXEL, float(np.sqrt(.76*liscio.LATO**2/area)))
    punti, normali, info, sfuma = [], [], [], []
    for i, (a, t, v, n, q) in enumerate(forme):
        lo = q.min(0) - liscio.ORLO; s = q.max(0) + liscio.ORLO - lo
        w, h = max(2, int(np.ceil(s[0]*res))), max(2, int(np.ceil(s[1]*res)))
        X, Y = np.meshgrid(lo[0] + (np.arange(w)+.5)/res, lo[1] + (h - np.arange(h)-.5)/res)
        p = np.stack([X, Y], -1)
        mm = q.mean(0); dist = np.full(X.shape, -1e9)
        for k in range(3):
            e = q[(k+1) % 3]-q[k]; ne = np.array([e[1], -e[0]]); ne /= np.linalg.norm(ne)+1e-12
            if np.dot(mm-q[k], ne) > 0: ne = -ne
            dist = np.maximum(dist, (p - q[k]) @ ne)
        masc = dist <= liscio.ORLO
        if not masc.any(): masc[h//2, w//2] = True
        yy, xx = np.nonzero(masc); pp = p[yy, xx]
        P3 = a + np.outer(pp[:, 0], t) + np.outer(pp[:, 1], v)
        # normale interpolata fra i vertici del triangolo
        tri = T[i]; e1, e2 = tri[1]-tri[0], tri[2]-tri[0]
        M = np.array([[e1 @ e1, e1 @ e2], [e1 @ e2, e2 @ e2]])
        st = np.linalg.solve(M + np.eye(2)*1e-9, np.stack([(P3-tri[0]) @ e1, (P3-tri[0]) @ e2]))
        B = np.clip(np.stack([1-st[0]-st[1], st[0], st[1]], 1), 0, 1); B /= B.sum(1, keepdims=True) + 1e-12
        nn = B @ NV[i]
        if np.dot(nn.mean(0), n) < 0: nn = -nn
        punti.append(P3); normali.append(nn)
        # la luce del gioco e' a facce: qui si compensa, cosi' le superfici sembrano continue
        sfuma.append(np.clip(liscio.luce(nn)/liscio.luce(n), .85, 1.1))
        info.append((yy, xx, w, h, (a + t*(lo[0] + w/res/2) + v*(lo[1] + h/res/2)), t, v))
    tela = Tela(np.concatenate(punti), np.concatenate(normali))
    disegna(tela)
    # grana a blocchetti, come i primi veicoli
    g = np.floor(tela.p*[.5, 1/1.5, 1/3]).astype(np.int64)
    h_ = (g[:, 0]*73856093 ^ g[:, 1]*19349663 ^ g[:, 2]*83492791) & 0xffffffff
    h_ ^= h_ >> 13
    k = tela.k + (((h_*0x5bd1e995 & 0xffffffff) >> 20) % 5 - 2)*.0
    k = np.round(k/.045)*.045                                      # ombre a gradini
    base = np.where(tela.tinto[:, None], motore.rgb(motore.GRIGIO), tela.col)
    rgb = base*k[:, None] + (255-base*k[:, None])*(np.maximum(0, k-1)*.35)[:, None]
    rgb = np.clip(rgb*np.concatenate(sfuma)[:, None], 0, 255).astype(np.uint8)
    ritagli, i0 = [], 0
    for yy, xx, w, h, centro, t, v in info:
        sl = slice(i0, i0+len(yy)); i0 += len(yy)
        for tinto in (False, True):
            qui = tela.alfa[sl] & (tela.tinto[sl] == tinto)
            if qui.sum() < 3: continue
            tx = np.zeros((h, w, 4), np.uint8)
            tx[yy[qui], xx[qui], :3] = rgb[sl][qui]
            tx[yy[qui], xx[qui], 3] = 255
            ritagli.append((tx, centro, t, v, w/res/2, h/res/2, tinto, True))
    print("  triangoli", len(T), "texel per unita'", round(res, 1))
    return ritagli


def monta(base, spec):
    R = base["R"]
    ritagli = cuoci(pelle_liscia(base), spec["disegna"]) + liscio.abitacolo(base)
    # fondo scuro dentro i passaruota
    fondi = {}
    for u, y, f in base["centri"]:
        fondi[(np.sign(u), round(f))] = (np.sign(u)*(abs(u) - spec["gomma"]/2 - 1.2), f)
    for u, f in fondi.values():
        ritagli.append(liscio.piatto((u, R + 1.0, f), (0, 0, 1), (0, 1, 0), R + 1.4, R*.95, (14, 14, 15)))
    pivot = R + 2
    img, parti = liscio.componi(ritagli, pivot, "Body")
    print("elementi carrozzeria", len(parti), "atlante", img.shape[0])
    rimg, rparti = motore.bake(ruota(R, spec["gomma"], spec["razze"], "silver", spec.get("pinza")), 128)
    for p in rparti: p["tinto"] = False
    print("elementi ruota", len(rparti), "atlante", rimg.shape[0])
    base.update(corpo=(img, parti, spec["colore"]), ruota=(rimg, rparti), pivot=pivot)
    return base
