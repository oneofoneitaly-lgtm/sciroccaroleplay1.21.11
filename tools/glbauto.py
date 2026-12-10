"""Converte un modello 3D .glb in un modello item di Minecraft fatto di pannelli inclinati.

Ogni pannello e' un rettangolo con la sua texture, "fotografata" dal modello vero:
i triangoli quasi complanari finiscono nello stesso pannello, i ritagli restano trasparenti.
Uso:  python3 tools/glbauto.py <file.glb> <id>
"""
import io, json, math, os, struct, sys
import numpy as np
from numba import njit
from PIL import Image, ImageDraw
from scipy import ndimage

import motore

UNITA = 18.5            # unita' auto per metro (16 = 1 blocco)
RES = 6.5               # texel per unita'
GRIGIO = 236.0
LENTE_ROSSA = 185

CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


# ------------------------------------------------------------------ lettura del file
def leggi(path):
    d = open(path, "rb").read()
    n = struct.unpack_from("<I", d, 12)[0]
    j = json.loads(d[20:20+n]); dati = d[20+n+8:]

    def acc(i):
        a = j["accessors"][i]; v = j["bufferViews"][a["bufferView"]]
        t = CT[a["componentType"]]; c = NC[a["type"]]; largo = c*t().itemsize
        off = v.get("byteOffset", 0) + a.get("byteOffset", 0); passo = v.get("byteStride", 0) or largo
        raw = np.frombuffer(dati, np.uint8, count=(a["count"]-1)*passo + largo, offset=off)
        idx = np.arange(a["count"])[:, None]*passo + np.arange(largo)[None, :]
        return np.frombuffer(raw[idx].tobytes(), t).reshape(a["count"], c)

    imgs = []
    for im in j.get("images", []):
        v = j["bufferViews"][im["bufferView"]]; o = v.get("byteOffset", 0)
        imgs.append(Image.open(io.BytesIO(dati[o:o+v["byteLength"]])).convert("RGBA"))

    def matrice(nd):
        if "matrix" in nd: return np.array(nd["matrix"], float).reshape(4, 4).T
        M = np.eye(4); x, y, z, w = nd.get("rotation", [0, 0, 0, 1])
        R = np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
                      [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
        M[:3, :3] = R*np.array(nd.get("scale", [1, 1, 1])); M[:3, 3] = nd.get("translation", [0, 0, 0])
        return M

    pezzi = []

    def visita(i, P):
        nd = j["nodes"][i]; M = P @ matrice(nd)
        if "mesh" in nd:
            for p in j["meshes"][nd["mesh"]]["primitives"]:
                a = p["attributes"]
                V = acc(a["POSITION"]).astype(float) @ M[:3, :3].T + M[:3, 3]
                I = acc(p["indices"]).astype(np.int64).reshape(-1, 3)
                if np.linalg.det(M[:3, :3]) < 0: I = I[:, ::-1]
                uv = acc(a["TEXCOORD_0"]).astype(float) if "TEXCOORD_0" in a else np.zeros((len(V), 2))
                N = acc(a["NORMAL"]).astype(float) @ np.linalg.inv(M[:3, :3])
                N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
                pezzi.append(dict(nome=nd.get("name", ""), mat=p.get("material", 0), V=V, I=I, uv=uv, N=N))
        for c in nd.get("children", []): visita(c, M)

    for r in j["scenes"][j.get("scene", 0)]["nodes"]: visita(r, np.eye(4))

    mats = []
    for m in j["materials"]:
        p = m.get("pbrMetallicRoughness", {})
        f = np.array(p.get("baseColorFactor", [1, 1, 1, 1]), float)
        f[:3] = np.power(f[:3], 1/2.2)
        tx = p.get("baseColorTexture")
        tex = imgs[j["textures"][tx["index"]]["source"]] if tx else Image.new("RGBA", (4, 4), (255, 255, 255, 255))
        tex = np.array(tex.resize((1024, 1024), Image.LANCZOS)).astype(float)*f
        mats.append(dict(nome=m.get("name", ""), tex=np.clip(tex, 0, 255).astype(np.uint8),
                         metallo=p.get("metallicFactor", 1.0)))
    return pezzi, mats, j["asset"].get("extras", {})


# ------------------------------------------------------------------ niente loghi
# per ogni modello: riquadri da cancellare nelle texture (x0, y0, x1, y1 su 1024), dischi dei coprimozzi
# (cx, cy, raggio) e pezzi 3D da buttare (nome del pezzo, riquadro u0 u1 y0 y1 attorno al loro centro).
LOGHI = {
    "2021 Audi RS3 Sportback": dict(
        riquadri={"material": [(0, 0, 368, 190), (20, 228, 155, 290), (122, 490, 735, 735)],
                  "emiss_SW": [(0, 0, 368, 190), (20, 228, 155, 290), (122, 490, 735, 735)],
                  "int1": [(566, 0, 642, 172), (524, 518, 685, 568), (288, 858, 430, 916), (285, 586, 365, 620),
                           (30, 700, 200, 722)],
                  "emiss_int": [(566, 0, 642, 172), (524, 518, 685, 568), (288, 858, 430, 916), (285, 586, 365, 620),
                                (30, 700, 200, 722)],
                  "misc1": [(290, 542, 684, 652)],
                  "cab1": [(660, 466, 742, 514), (678, 340, 724, 358), (170, 926, 210, 950)]},
        dischi={"wheel1": [(511, 513, 44), (88, 88, 74)]},
        pezzi=[("BOOT_mm_misc", -2.6, 2.6, 16.6, 18.6), ("FRONTBUMPER_mm_misc", -2.8, 2.8, 10.1, 12.6),
               ("BOOT_mm_misc", -10, -6, 12.8, 14.2), ("FRONTBUMPER_mm_misc", 6, 8.8, 10.4, 11.3)],
        # davanti gli anelli hanno il loro stampo nella griglia: si toglie tutto il riquadro e si chiude liscio
        lisci=[(-3.4, 3.4, 10.25, 12.7, 38.6, 39.7)],
        # nella texture della vernice resta l'ombra cotta di stemma e scritta: (u0 u1 y0 y1) sul dietro
        ombre=[(-3, 3, 16, 19.4), (-11, -5, 12.4, 14.6)]),
}


def cancella_texture(mats, ricetta):
    for x in mats:
        breve = x["nome"].split("_mm_")[-1]
        for x0, y0, x1, y1 in ricetta["riquadri"].get(breve, ()):
            q = x["tex"][y0:y1, x0:x1]
            bordo_ = np.concatenate([q[0], q[-1], q[:, 0], q[:, -1]])
            q[..., :3] = np.median(bordo_[:, :3], axis=0).astype(np.uint8)
        for cx, cy, r in ricetta["dischi"].get(breve, ()):
            Y, X = np.ogrid[:1024, :1024]
            d = (X-cx)**2 + (Y-cy)**2 <= r*r
            px = x["tex"][d][:, :3]
            x["tex"][d, :3] = np.median(px[px.max(1) < 170], axis=0).astype(np.uint8)


def pezzi_logo(m, nomi, ricetta):
    """triangoli degli stemmi 3D: blocchetti collegati il cui centro cade nei riquadri della ricetta."""
    via = np.zeros(len(m.V), bool)
    vid = m.vertici(.02)
    for pezzo, u0, u1, y0, y1 in ricetta["pezzi"]:
        for k, nome in enumerate(nomi):
            if pezzo not in nome: continue
            T = np.nonzero(m.pezzo == k)[0]
            capo = {}

            def radice(i):
                while capo.setdefault(i, i) != i:
                    capo[i] = capo[capo[i]]; i = capo[i]
                return i
            for a, b, c in vid[T]:
                ra = radice(a); capo[radice(b)] = ra; capo[radice(c)] = ra
            comp = {}
            for i in T: comp.setdefault(radice(vid[i][0]), []).append(i)
            for idx in comp.values():
                P = m.V[idx].reshape(-1, 3); lo, hi = P.min(0), P.max(0); c = (lo+hi)/2
                if u0 <= c[0] <= u1 and y0 <= c[1] <= y1 and abs(c[2]) > 30 and (hi-lo)[:2].max() < 6:
                    via[idx] = True
    return via


def spiana(m, mats, ricetta):
    """ridipinge la vernice dove la texture aveva l'ombra di uno stemma."""
    carr = next(i for i, x in enumerate(mats) if x["nome"].endswith("ext1"))
    tex = mats[carr]["tex"]
    rosso = lambda q: (q[..., 0] > 45) & (q[..., 0] > 2.1*q[..., 1].astype(float)) & (q[..., 0] > 2.1*q[..., 2].astype(float))
    c = m.V.mean(1)
    for u0, u1, y0, y1 in ricetta.get("ombre", ()):
        T = np.nonzero((m.mat == carr) & (c[:, 0] > u0) & (c[:, 0] < u1) & (c[:, 1] > y0) & (c[:, 1] < y1) & (c[:, 2] < -34))[0]
        masc = Image.new("L", (1024, 1024), 0)
        d = ImageDraw.Draw(masc)
        for t in m.uv[T]:
            q = (t - np.floor(t.min(0)))*1024
            d.polygon([tuple(p) for p in q], fill=255, outline=255)
        s = (np.array(masc) > 0) & rosso(tex)
        if s.any():
            tex[s, :3] = np.percentile(tex[s][:, :3], 70, axis=0).astype(np.uint8)


def lisciare(m, mats, ricetta):
    """toglie lo stampo di uno stemma dalla griglia e mette al suo posto una piastra scura liscia."""
    scuro = np.zeros((1024, 1024, 4), np.uint8); scuro[:] = (24, 24, 26, 255)
    for u0, u1, y0, y1, zmin, zpiastra in ricetta.get("lisci", ()):
        c = m.V.mean(1)
        m = m.parte(~((c[:, 0] > u0) & (c[:, 0] < u1) & (c[:, 1] > y0) & (c[:, 1] < y1) & (c[:, 2] > zmin)))
        mats.append(dict(nome="piastra", tex=scuro, metallo=0.0))
        A, B, C, D = [(u0, y0, zpiastra), (u1, y0, zpiastra), (u1, y1, zpiastra), (u0, y1, zpiastra)]
        V = np.array([[A, B, C], [A, C, D]], float)
        N = np.tile([0., 0, 1], (2, 3, 1))
        m = Mesh.unisci(m, Mesh(V, np.zeros((2, 3, 2)), N, np.full(2, len(mats)-1), np.full(2, m.pezzo.max()+1)))
    return m


# ------------------------------------------------------------------ un profilo per modello
RS3 = "2021 Audi RS3 Sportback"
PROFILI = {
    "BMW m4 CSL 2023": dict(
        lunghezza=4.794, vernice=["M4xNME_Paint"],
        vetri=["M4xNME_GlassClear", "GlassClear.005", "GlassClear.004"],
        via=["_Badge", "badge_csl"],                                   # stemmi: via del tutto
        via_regola=lambda nome: "grille_F_csl.001" in nome,   # scritta CSL
        via_pezzi=["intercooler", "driveshaft", "fueltank", "transmission", "enginebay", "strutbrace"],
        ruota=lambda nome, mat: ("wheels_" in nome or "brakedisc" in nome or "Object_" in nome) and "caliper" not in mat,
        fari=["taillight_top.001", "LS8.001", "brake.002", "fogred"],
        tinte={"M4xNME_Black": (.45, 0), "mechanical": (.6, 0), "Scene_-_Root.002": (1, 20), "amdb11_misc.002": (1, 16)},
        cerchi={"M4xNME_Black": (1.2, 26), "M4xNME_silver": (1.15, 20)}),
    "2023 Lamborghini Urus Performante": dict(
        lunghezza=5.137, vernice=["Paint_Material"],
        vetri=["Window_Material"], via=["LightEmissiveA_Material"],
        ruota=lambda nome, mat: mat.endswith("Wheel3A_Material"),
        fari=["LightA_Material"],
        # scudetto sul cerchio e scritte sulle gomme
        riquadri={"Wheel3A_Material": [(0, 0, 262, 322), (150, 268, 252, 392), (385, 830, 645, 890),
                                       (735, 722, 815, 795), (262, 972, 410, 1024)]},
        toppe=[(1.0, 13.4, 15.0, 44.0)], scuri=["ManufacturerPlateA_Material"],
        # nello stesso materiale ci sono stemma, scritte e le strisce tricolori: restano solo le strisce
        uv_via={"BadgeA_Material": lambda u, v: ((u < .52) & (v < .53)) | (v > .655) | ((u > .55) & (v > .19) & (v < .525))},
        tinte={}, cerchi={"Wheel3A_Material": (2.2, 34)}),
}


def prepara(m, mats, prof):
    """loghi, targhe e tinte del profilo; -> (mesh, triangoli da buttare)."""
    for x in mats:
        for suff, (k, piu) in prof.get("tinte", {}).items():
            if x["nome"].endswith(suff) or (suff == "M4xNME_Black" and suff in x["nome"]):
                x["tex"][..., :3] = np.clip(x["tex"][..., :3]*float(k) + piu, 0, 255).astype(np.uint8)
        for suff, rett in prof.get("riquadri", {}).items():
            if x["nome"].endswith(suff):
                for x0, y0, x1, y1 in rett:
                    q = x["tex"][y0:y1, x0:x1]
                    b = np.concatenate([q[0], q[-1], q[:, 0], q[:, -1]])
                    q[..., :3] = np.percentile(b[:, :3], 40, axis=0).astype(np.uint8)
        if x["nome"].endswith(tuple(prof.get("scuri", ["\0"]))):
            x["tex"][..., :3] = (22, 22, 24)
    if "toppe" in prof:                                 # stemmi in rilievo: diventano lamiera liscia
        vern = next(i for i, x in enumerate(mats) if x["nome"].endswith(prof["vernice"][0]))
        c = m.V.mean(1)
        for xm, y0, y1, z0 in prof["toppe"]:
            sel = (np.abs(c[:, 0]) < xm) & (c[:, 1] > y0) & (c[:, 1] < y1) & (c[:, 2] > z0)
            m.mat[sel] = vern
            # sopra ci va un tassello di lamiera: chiude l'incavo dove stava lo stemma
            P = m.V[sel].reshape(-1, 3)
            b, a0 = np.polyfit(P[:, 1], P[:, 2], 1)
            a0 += np.percentile(P[:, 2] - (a0 + b*P[:, 1]), 97) + .05
            q = np.array([[sx*xm, y, a0 + b*y] for sx, y in ((-1, y0), (1, y0), (1, y1), (-1, y1))])
            n = np.array([0, -b, 1.0]); n /= np.linalg.norm(n)
            m.N[sel] = n                                     # niente ombre di rilievo dentro l'incavo
            S = m.V[sel]; S[..., 2] = np.minimum(S[..., 2], a0 + b*S[..., 1] - .1); m.V[sel] = S
            m.__init__(np.concatenate([m.V, q[[[0, 1, 2], [0, 2, 3]]]]),
                       np.concatenate([m.uv, np.full((2, 3, 2), .5)]),
                       np.concatenate([m.N, np.tile(n, (2, 3, 1))]),
                       np.concatenate([m.mat, [vern, vern]]), np.concatenate([m.pezzo, [0, 0]]))
            c = m.V.mean(1)
    via = np.zeros(len(m.V), bool)
    for suff, regola in prof.get("uv_via", {}).items():
        for i, x in enumerate(mats):
            if x["nome"].endswith(suff):
                c = m.uv.mean(1) % 1.0
                via |= (m.mat == i) & regola(c[:, 0], c[:, 1])
    return via


# ------------------------------------------------------------------ rasterizzatore
@njit(cache=True)
def _raster(P, Z, UV, K, MAT, TEX, soglia, colore, zbuf, tid, scrivi):
    """P: (n,3,2) pixel; Z: profondita' (maggiore = piu' vicino); K: ombra ai vertici; tid: triangolo vinto."""
    H, W = zbuf.shape
    for i in range(P.shape[0]):
        ax, ay = P[i, 0, 0], P[i, 0, 1]; bx, by = P[i, 1, 0], P[i, 1, 1]; cx, cy = P[i, 2, 0], P[i, 2, 1]
        det = (bx-ax)*(cy-ay) - (cx-ax)*(by-ay)
        if abs(det) < 1e-9: continue
        x0 = max(int(math.floor(min(ax, bx, cx))), 0); x1 = min(int(math.ceil(max(ax, bx, cx))), W)
        y0 = max(int(math.floor(min(ay, by, cy))), 0); y1 = min(int(math.ceil(max(ay, by, cy))), H)
        m = MAT[i]
        for y in range(y0, y1):
            for x in range(x0, x1):
                px = x+.5; py = y+.5
                s = ((px-ax)*(cy-ay) - (cx-ax)*(py-ay))/det
                t = ((bx-ax)*(py-ay) - (px-ax)*(by-ay))/det
                r = 1-s-t
                if s < -1e-6 or t < -1e-6 or r < -1e-6: continue
                z = r*Z[i, 0] + s*Z[i, 1] + t*Z[i, 2]
                if z <= zbuf[y, x]: continue
                u = r*UV[i, 0, 0] + s*UV[i, 1, 0] + t*UV[i, 2, 0]
                v = r*UV[i, 0, 1] + s*UV[i, 1, 1] + t*UV[i, 2, 1]
                tu = int((u - math.floor(u))*1023.999); tv = int((v - math.floor(v))*1023.999)
                a = TEX[m, tv, tu, 3]
                if a < soglia: continue
                k = r*K[i, 0] + s*K[i, 1] + t*K[i, 2]
                for c in range(3):
                    colore[y, x, c] = min(255.0, TEX[m, tv, tu, c]*k)
                colore[y, x, 3] = a
                tid[y, x] = i
                if scrivi: zbuf[y, x] = z


def tela(h, w):
    return (np.zeros((h, w, 4), np.float32), np.full((h, w), -1e18), np.full((h, w), -1, np.int32))


# ------------------------------------------------------------------ preparazione
class Mesh:
    """triangoli sciolti: V (n,3,3) in unita' auto (u, y, f), uv, normali morbide, materiale, pezzo."""
    def __init__(self, V, uv, N, mat, pezzo):
        self.V, self.uv, self.N, self.mat, self.pezzo = V, uv, N, mat, pezzo
        c = np.cross(V[:, 1]-V[:, 0], V[:, 2]-V[:, 0])
        self.area = np.linalg.norm(c, axis=1)/2
        n = c/(2*self.area[:, None] + 1e-12)
        # u = -x capovolge il verso dei triangoli: la normale geometrica segue quella del file
        verso = np.sign((n*N.sum(1)).sum(1)); verso[verso == 0] = 1
        self.n = n*verso[:, None]

    def parte(self, m):
        return Mesh(self.V[m], self.uv[m], self.N[m], self.mat[m], self.pezzo[m])

    @staticmethod
    def unisci(a, b):
        return Mesh(*[np.concatenate([getattr(a, k), getattr(b, k)]) for k in ("V", "uv", "N", "mat", "pezzo")])

    def vertici(self, passo=.02):
        """indice comune dei vertici coincidenti, (n,3)."""
        q = np.round(self.V.reshape(-1, 3)/passo).astype(np.int64)
        return np.unique(q, axis=0, return_inverse=True)[1].reshape(-1, 3)


def carica(path):
    pezzi, mats, extra = leggi(path)
    prof = PROFILI.get(extra.get("title", ""), {})
    scala = 100*UNITA
    if prof.get("lunghezza"):                          # modelli in un'altra unita': si parte dalla misura vera
        z = np.concatenate([p["V"][:, 2] for p in pezzi])
        L = prof["lunghezza"]
        scala = L/np.ptp(z)*min(18.5, 92.0/L)
    V, uv, N, mat, pz, nomi = [], [], [], [], [], []
    for k, p in enumerate(pezzi):
        I = p["I"]
        v = p["V"][I]*scala; n = p["N"][I].copy()
        v[..., 0] *= -1; n[..., 0] *= -1              # u = destra dell'auto
        V.append(v); uv.append(p["uv"][I]); N.append(n)
        mat.append(np.full(len(I), p["mat"])); pz.append(np.full(len(I), k)); nomi.append(p["nome"])
    m = Mesh(*[np.concatenate(x) for x in (V, uv, N)], np.concatenate(mat), np.concatenate(pz))
    lo, hi = m.V.reshape(-1, 3).min(0), m.V.reshape(-1, 3).max(0)
    m.V -= np.array([(lo[0]+hi[0])/2, lo[1], (lo[2]+hi[2])/2])
    return m, mats, nomi, extra


def ombra(N):
    """luce morbida cotta nella texture: segue le curve vere, non le facce dei pannelli."""
    y = N[..., 1]
    return .93 + .17*np.clip(y, 0, 1) - .13*np.clip(-y, 0, 1)


def base(vista):
    d = np.array(vista, float); d /= np.linalg.norm(d)
    r = np.cross([0, 1, 0], d) if abs(d[1]) < .99 else np.array([1., 0, 0])
    r /= np.linalg.norm(r)
    return r, np.cross(d, r), d


def visibili(m, mats, TEX, trasparente):
    """triangoli che si vedono da fuori guardando da tante direzioni (i vetri non coprono)."""
    visto = np.zeros(len(m.V), bool)
    P3 = m.V.reshape(-1, 3)
    centro = (P3.min(0)+P3.max(0))/2
    ray = np.linalg.norm(P3-centro, axis=1).max()
    ppu = 11.0; lato = int(2*ray*ppu)+4
    solidi = np.nonzero(~trasparente)[0]; veli = np.nonzero(trasparente)[0]
    for el in (-12, 4, 22, 45, 70, 89):
        for az in range(0, 360, 20 if el < 60 else 45):
            a, e = math.radians(az+el*.3), math.radians(el)
            r, up, d = base((math.sin(a)*math.cos(e), math.sin(e), math.cos(a)*math.cos(e)))
            q = m.V - centro
            P = np.stack([q @ r*ppu + lato/2, -(q @ up)*ppu + lato/2], -1)
            Z = q @ d
            col, zb, tid = tela(lato, lato)
            for gruppo, scrivi in ((solidi, True), (veli, False)):
                if not len(gruppo): continue
                t2 = np.full(tid.shape, -1, np.int32)
                _raster(P[gruppo], Z[gruppo], m.uv[gruppo], np.ones((len(gruppo), 3)), m.mat[gruppo], TEX,
                        90 if scrivi else 1, col, zb, t2, scrivi)
                v = t2[t2 >= 0]; visto[gruppo[v]] = True
    # i triangolini piu' piccoli di un pixel ma attaccati a quelli visibili
    vid = m.vertici()
    toccati = np.zeros(vid.max()+1, bool); toccati[vid[visto]] = True
    return visto | (toccati[vid].any(1) & (m.area < .25))


# ------------------------------------------------------------------ pannelli
def raggruppa(m, indici, angolo, scarto, raggio, quota=60):
    """gruppi di triangoli quasi complanari -> [(indici, normale, punto)]."""
    V, n, A = m.V[indici], m.n[indici], m.area[indici]
    C = V.mean(1)
    liberi = np.ones(len(indici), bool)
    cosA = math.cos(math.radians(angolo))
    out = []
    for s in np.argsort(-A):
        if not liberi[s]: continue
        nn, p0 = n[s], C[s]
        for giro in range(2):
            c = np.nonzero(liberi & (n @ nn > cosA) & (((C-C[s])**2).sum(1) < raggio**2))[0]
            c = c[(np.abs((V[c]-p0) @ nn) < scarto).all(1)]
            if not len(c) or giro: break
            w = A[c] + 1e-9
            nn2 = (n[c]*w[:, None]).sum(0); nn2 /= np.linalg.norm(nn2)
            p2 = (C[c]*w[:, None]).sum(0)/w.sum()
            if (np.abs((V[s]-p2) @ nn2) < scarto).all() and n[s] @ nn2 > cosA: nn, p0 = nn2, p2
            else: break
        c = np.union1d(c, [s]).astype(int)
        liberi[c] = False
        d = ((V[c].reshape(-1, 3)-p0) @ nn)
        p0 = p0 + nn*float(np.percentile(d, quota))
        out.append((indici[c], nn, p0))
    return out


def assi(n, pts):
    """due assi nel piano che danno il rettangolo piu' piccolo."""
    t0 = np.cross([0, 1, 0], n) if abs(n[1]) < .95 else np.cross(n, [0, 0, 1])
    t0 /= np.linalg.norm(t0); b0 = np.cross(n, t0)
    migliore = None
    for g in range(0, 90, 6):
        a = math.radians(g)
        t = t0*math.cos(a) + b0*math.sin(a); b = np.cross(n, t)
        x, y = pts @ t, pts @ b
        area = (np.ptp(x)+.2)*(np.ptp(y)+.2) * (1 + (g > 0)*.03)
        if migliore is None or area < migliore[0]: migliore = (area, t, b)
    return migliore[1], migliore[2]


def fughe(m, nomi, vernice=None):
    """bordi dei pezzi di carrozzeria (porte, cofano, portellone): diventano le linee scure."""
    out = {}
    vid = m.vertici(.04)
    for k, nome in enumerate(nomi):
        if vernice is None:
            if not any(x in nome for x in ("DOOR_L", "DOOR_R", "HOOD", "BOOT")) or "_ext" not in nome or "int:" in nome:
                continue
            T = np.nonzero(m.pezzo == k)[0]
        else:                                          # solo i pannelli grandi di carrozzeria
            T = np.nonzero((m.pezzo == k) & np.isin(m.mat, vernice))[0]
            if len(T) < 300: continue
        if not len(T): continue
        lati = np.sort(np.stack([vid[T][:, [0, 1]], vid[T][:, [1, 2]], vid[T][:, [2, 0]]], 1).reshape(-1, 2), 1)
        _, inv, conta = np.unique(lati, axis=0, return_inverse=True, return_counts=True)
        for j in np.nonzero(conta[inv.ravel()] == 1)[0]:
            t, e = T[j//3], j % 3
            out.setdefault(int(t), []).append((m.V[t, e], m.V[t, (e+1) % 3]))
    return out


def stemmi(m, materiali, carrozzeria):
    """scritte e stemmi: gruppetti staccati, piccoli, appoggiati sulla vernice davanti o dietro."""
    T = np.nonzero(np.isin(m.mat, materiali))[0]
    vid = m.vertici(.02)[T]
    capo = np.arange(vid.max()+1)

    def radice(i):
        while capo[i] != i:
            capo[i] = capo[capo[i]]; i = capo[i]
        return i
    for a, b, c in vid:
        ra = radice(a); capo[radice(b)] = ra; capo[radice(c)] = ra
    comp = {}
    for i, tri in zip(T, vid): comp.setdefault(radice(tri[0]), []).append(i)
    vern = m.V[m.mat == carrozzeria].mean(1)
    out = []
    for idx in comp.values():
        idx = np.array(idx); P = m.V[idx].reshape(-1, 3)
        lo, hi = P.min(0), P.max(0); c = (lo+hi)/2
        if (hi-lo).max() > 5 or (hi-lo).max() < .25 or abs(c[2]) < 30 or abs(c[0]) > 12: continue
        if np.linalg.norm(vern - c, axis=1).min() > 2.2: continue
        verso = np.array([0., 0, 1 if c[2] > 0 else -1])
        davanti = idx[m.n[idx] @ verso > .5]
        if not len(davanti): continue
        nn = (m.n[davanti]*m.area[davanti][:, None]).sum(0); nn /= np.linalg.norm(nn)
        p0 = c + nn*float(((m.V[davanti].reshape(-1, 3)-c) @ nn).max())
        out.append((davanti, nn, p0))
    return out


def e_vernice(mm, col, vernice):
    """texel di carrozzeria: materiale della vernice (per la RS3 solo dove la texture e' rossa)."""
    indici, solo_rossa = vernice
    s = np.isin(mm, indici)
    if solo_rossa:
        r, g, b = col[..., 0], col[..., 1], col[..., 2]
        s = s & (r > 45) & (r > 2.1*g) & (r > 2.1*b)
    return s


def cuoci(m, mats, TEX, gruppi, vernice_mat, linee, alfa, gruppo="Body"):
    """-> (atlante vernice-originale, maschera carrozzeria, parti nel formato di motore.save_item)."""
    vid = m.vertici()
    di_vertice = [[] for _ in range(vid.max()+1)]
    for i, tri in enumerate(vid):
        for v in tri: di_vertice[v].append(i)
    pezzi = []
    for idx, n, p0, tipo in gruppi:
        stemma = tipo == "d"
        faro = tipo == "f"
        ris = RES*2.5 if stemma else RES*2 if faro else RES
        if not stemma and m.area[idx].sum() < .12: continue
        vic = set()
        for v in np.unique(vid[idx]): vic.update(di_vertice[v])
        vic = np.array(sorted(vic - set(idx.tolist())), int)
        if len(vic): vic = vic[(m.n[vic] @ n > .25) & (alfa[m.mat[vic]] == alfa[m.mat[idx[0]]])]
        P = m.V[idx].reshape(-1, 3) - p0
        t, b = assi(n, P)
        x, y = P @ t, P @ b
        marg = .1 if stemma or faro else .45
        x0, x1, y0, y1 = x.min()-marg, x.max()+marg, y.min()-marg, y.max()+marg
        w, h = int(math.ceil((x1-x0)*ris)), int(math.ceil((y1-y0)*ris))
        x1, y0 = x0 + w/ris, y1 - h/ris

        def piano(T):
            q = m.V[T] - p0
            return np.stack([(q @ t - x0)*ris, (y1 - q @ b)*ris], -1), q @ n

        col, zb, tid = tela(h, w)
        Pm, Zm = piano(idx)
        _raster(Pm, Zm, m.uv[idx], ombra(m.N[idx]), m.mat[idx], TEX, 100, col, zb, tid, True)
        pieno = col[..., 3] > 0
        if not pieno.any(): continue
        if len(vic) and not stemma and not faro:                     # gonna: i vicini chiudono le fessure
            col2, zb2, tid2 = tela(h, w)
            Pv, Zv = piano(vic)
            _raster(Pv, Zv, m.uv[vic], ombra(m.N[vic]), m.mat[vic], TEX, 100, col2, zb2, tid2, True)
            anello = ndimage.binary_dilation(pieno, iterations=3) & ~pieno & (col2[..., 3] > 0) & (np.abs(zb2) < .22)
            col[anello] = col2[anello]
            tid[anello] = -2 - tid2[anello]
        pieno = col[..., 3] > 0
        # scritte, stemmi e dettagli appoggiati appena sopra finiscono anche in questa texture
        sopra = np.nonzero((alfa[m.mat] == alfa[m.mat[idx[0]]]) & (np.abs(m.V.mean(1) - (p0 + t*(x0+x1)/2 + b*(y0+y1)/2)).max(1) < max(x1-x0, y1-y0)) & (m.n @ n > .3))[0]
        if stemma or faro: sopra = sopra[:0]
        if len(sopra):
            Pd, Zd = piano(sopra)
            su = (Zd.max(1) < .4) & (Zd.min(1) > -.08)
            sopra, Pd, Zd = sopra[su], Pd[su], Zd[su]
        if len(sopra):
            col3, zb3, tid3 = tela(h, w)
            _raster(Pd, Zd, m.uv[sopra], ombra(m.N[sopra]), m.mat[sopra], TEX, 100, col3, zb3, tid3, True)
            davanti = (col[..., 3] > 0) & (col3[..., 3] > 0) & (zb3 > zb + .004)
            col[davanti] = col3[davanti]
            sopra_mat = np.where(davanti, m.mat[sopra][np.maximum(tid3, 0)], -1)
        else:
            sopra_mat = np.full((h, w), -1)
        # chiusura dei forellini
        chiuso = ndimage.binary_closing(pieno, iterations=1) & ~pieno
        if chiuso.any():
            _, (iy, ix) = ndimage.distance_transform_edt(~pieno, return_indices=True)
            col[chiuso] = col[iy[chiuso], ix[chiuso]]; tid[chiuso] = tid[iy[chiuso], ix[chiuso]]
        # materiale di ogni texel (serve per riconoscere la vernice)
        mm = np.full((h, w), -1)
        mm[tid >= 0] = m.mat[idx][tid[tid >= 0]]
        if len(vic): mm[tid <= -2] = m.mat[vic][-2 - tid[tid <= -2]]
        mm[sopra_mat >= 0] = sopra_mat[sopra_mat >= 0]
        vern = e_vernice(mm, col, vernice_mat) & (col[..., 3] > 0)
        # fughe delle portiere
        segni = np.zeros((h, w), bool)
        for ti in np.concatenate([idx, vic]) if len(vic) else idx:
            for A, B in linee.get(int(ti), ()):
                a = A-p0; c = B-p0
                if abs(a @ n) > .5 or abs(c @ n) > .5: continue
                pa = np.array([(a @ t - x0)*RES, (y1 - a @ b)*RES]); pb = np.array([(c @ t - x0)*RES, (y1 - c @ b)*RES])
                passi = int(np.abs(pb-pa).max()*2)+2
                for s in np.linspace(0, 1, passi):
                    qx, qy = (pa + (pb-pa)*s).astype(int)
                    if 0 <= qx < w and 0 <= qy < h: segni[qy, qx] = True
        segni &= col[..., 3] > 0
        col[segni, :3] *= .45
        a = alfa[m.mat[idx[0]]]
        if faro:
            vicino = np.nonzero(np.abs(m.V.mean(1) - (p0 + t*(x0+x1)/2 + b*(y0+y1)/2)).max(1) < max(x1-x0, y1-y0))[0]
            Pu, Zu = piano(vicino)
            ok = (Zu.max(1) < .5) & (Zu.min(1) > -3)
            vicino, Pu, Zu = vicino[ok], Pu[ok], Zu[ok]
            foto = []
            for sel in (alfa[m.mat[vicino]] == 255, alfa[m.mat[vicino]] == LENTE_ROSSA):
                c_, z_, i_ = tela(h, w)
                _raster(Pu[sel], Zu[sel], m.uv[vicino[sel]], ombra(m.N[vicino[sel]]), m.mat[vicino[sel]], TEX, 100, c_, z_, i_, True)
                foto.append(c_)
            sotto, lente = foto
            dentro = col[..., 3] > 0
            col[dentro] = sotto[dentro]
            dl = dentro & (lente[..., 3] > 0)
            col[dl, :3] = lente[dl, :3]*.68 + sotto[dl, :3]*.32; col[dl, 3] = 255
            vern[:] &= ~dl
            a = 255
        if a == LENTE_ROSSA:
            T = np.nonzero((alfa[m.mat] == 255) & (np.abs(m.V.mean(1) - (p0 + t*(x0+x1)/2 + b*(y0+y1)/2)).max(1) < max(x1-x0, y1-y0)))[0]
            Pu, Zu = piano(T)
            ok = (Zu.max(1) < .1) & (Zu.min(1) > -1.4)
            colu, zbu, tidu = tela(h, w)
            _raster(Pu[ok], Zu[ok], m.uv[T][ok], ombra(m.N[T][ok]), m.mat[T][ok], TEX, 100, colu, zbu, tidu, True)
            sotto = (col[..., 3] > 0) & (colu[..., 3] > 0)
            col[sotto, :3] = col[sotto, :3]*.8 + colu[sotto, :3]*.2
            a = 255
        if a < 255: col[col[..., 3] > 0, 3] = a
        else: col[col[..., 3] > 0, 3] = 255
        tx = np.clip(col, 0, 255).astype(np.uint8)
        centro = p0 + t*(x0+x1)/2 + b*(y0+y1)/2
        if a < 255 or alfa[m.mat[idx[0]]] == LENTE_ROSSA: centro = centro + n*.18
        elif stemma: centro = centro + n*.09
        if faro: centro = centro + n*.1                       # le lenti stanno sempre davanti a cio' che coprono
        pezzi.append((tx, vern, centro, t, b, (x1-x0)/2, (y1-y0)/2, (tid <= -2) & (tx[..., 3] > 0), n))
    return pezzi


@njit(cache=True)
def _pannelli(O, E1, E2, Z, DIM, OFF, ALFA, zbuf, quale, texel):
    """quale pannello (e quale suo texel) si vede in ogni pixel. O angolo alto-sinistra, E1/E2 lati in pixel."""
    H, W = zbuf.shape
    for i in range(O.shape[0]):
        det = E1[i, 0]*E2[i, 1] - E1[i, 1]*E2[i, 0]
        if abs(det) < 1e-9: continue
        xs0 = O[i, 0] + min(0.0, E1[i, 0]) + min(0.0, E2[i, 0]); xs1 = O[i, 0] + max(0.0, E1[i, 0]) + max(0.0, E2[i, 0])
        ys0 = O[i, 1] + min(0.0, E1[i, 1]) + min(0.0, E2[i, 1]); ys1 = O[i, 1] + max(0.0, E1[i, 1]) + max(0.0, E2[i, 1])
        h, w = DIM[i, 0], DIM[i, 1]
        for y in range(max(int(ys0), 0), min(int(ys1)+1, H)):
            for x in range(max(int(xs0), 0), min(int(xs1)+1, W)):
                dx = x+.5-O[i, 0]; dy = y+.5-O[i, 1]
                s = (dx*E2[i, 1] - dy*E2[i, 0])/det; t = (E1[i, 0]*dy - E1[i, 1]*dx)/det
                if s < 0 or t < 0 or s >= 1 or t >= 1: continue
                z = Z[i, 0] + s*Z[i, 1] + t*Z[i, 2]
                if z <= zbuf[y, x]: continue
                k = int(t*h)*w + int(s*w)
                if not ALFA[OFF[i] + k]: continue
                zbuf[y, x] = z; quale[y, x] = i; texel[y, x] = k


def tappa(m, mats, TEX, pezzi, alfa, vernice_mat, giri=2, sbuccia=False):
    """confronta il modello vero con i pannelli da tante viste e ridipinge la carrozzeria dove resta un buco."""
    solidi = np.nonzero(alfa[m.mat] == 255)[0]
    P3 = m.V.reshape(-1, 3); centro = (P3.min(0)+P3.max(0))/2
    ray = np.linalg.norm(P3-centro, axis=1).max()
    ppu = 14.0; lato = int(2*ray*ppu)+4
    C = np.array([p[2] for p in pezzi]); T = np.array([p[3] for p in pezzi]); B = np.array([p[4] for p in pezzi])
    NN = np.array([p[8] for p in pezzi]); HX = np.array([p[5] for p in pezzi]); HY = np.array([p[6] for p in pezzi])
    DIM = np.array([p[0].shape[:2] for p in pezzi]); OFF = np.r_[0, np.cumsum(DIM[:, 0]*DIM[:, 1])]
    tot = 0
    male = np.zeros(OFF[-1], np.int32); bene = male.copy()
    for giro in ([-1] if sbuccia else []) + list(range(giri)):
        fatti = 0
        for el in (-6, 8, 26, 48, 70, 89):
            for az in range(max(giro, 0)*11 + (5 if giro < 0 else 0), 360, 30 if el < 60 else 60):
                a, e = math.radians(az), math.radians(el)
                r, up, d = base((math.sin(a)*math.cos(e), math.sin(e), math.cos(a)*math.cos(e)))
                q = m.V - centro
                P = np.stack([q @ r*ppu + lato/2, -(q @ up)*ppu + lato/2], -1)
                col, zb, tid = tela(lato, lato)
                _raster(P[solidi], (q @ d)[solidi], m.uv[solidi], ombra(m.N[solidi]), m.mat[solidi], TEX, 100, col, zb, tid, True)
                vero = np.where(tid >= 0, m.mat[solidi][np.maximum(tid, 0)], -1)
                rosso = e_vernice(vero, col, vernice_mat)
                ALFA = np.concatenate([(p[0][..., 3] == 255).ravel() for p in pezzi])
                ang = C - T*HX[:, None] + B*HY[:, None] - centro
                O = np.stack([ang @ r*ppu + lato/2, -(ang @ up)*ppu + lato/2], -1)
                lati = [2*T*HX[:, None], -2*B*HY[:, None]]
                E1, E2 = [np.stack([v @ r*ppu, -(v @ up)*ppu], -1) for v in lati]
                Z = np.stack([ang @ d, lati[0] @ d, lati[1] @ d], -1)
                zp = np.full((lato, lato), -1e18); quale = np.full((lato, lato), -1, np.int64); texel = quale.copy()
                _pannelli(O, E1, E2, Z, DIM, OFF, ALFA, zp, quale, texel)
                # colore visto nei pannelli
                visto_rosso = np.zeros((lato, lato), bool); gonna = visto_rosso.copy()
                yy, xx = np.nonzero(quale >= 0)
                ids = quale[yy, xx]; ks = texel[yy, xx]
                tutti_r = np.concatenate([p[1].ravel() for p in pezzi])[OFF[ids]+ks]
                tutti_g = np.concatenate([p[7].ravel() for p in pezzi])[OFF[ids]+ks]
                visto_rosso[yy, xx] = tutti_r; gonna[yy, xx] = tutti_g
                if giro < 0:        # conta, per ogni texel scuro, quante volte copre la vernice e quante sta al suo posto
                    dz = zp[yy, xx] - zb[yy, xx]
                    sporco = ~tutti_r & rosso[yy, xx] & (np.abs(dz) < 1.2)
                    giusto = ~tutti_r & ~rosso[yy, xx] & (np.abs(dz) < .6) & (tid[yy, xx] >= 0)
                    np.add.at(male, (OFF[ids]+ks)[sporco], 1)
                    np.add.at(bene, (OFF[ids]+ks)[giusto], 1)
                    continue
                buco = rosso & ~visto_rosso & ((zp < zb - .45) | (gonna & (zp < zb + .45)))
                by, bx = np.nonzero(buco)
                if not len(by): continue
                punti = centro + r*((bx+.5-lato/2)/ppu)[:, None] + up*(-(by+.5-lato/2)/ppu)[:, None] + d*zb[by, bx][:, None]
                norm = m.n[solidi][tid[by, bx]]
                for p, nn, colore in zip(punti, norm, col[by, bx, :3]):
                    dist = np.abs(((p-C)*NN).sum(1))
                    x = ((p-C)*T).sum(1); y = ((p-C)*B).sum(1)
                    ok = (dist < .4) & (np.abs(x) < HX-.06) & (np.abs(y) < HY-.06) & (NN @ nn > .8)
                    c = np.nonzero(ok)[0]
                    if not len(c): continue
                    i = c[np.argmin(dist[c])]
                    tx, vern, g = pezzi[i][0], pezzi[i][1], pezzi[i][7]
                    h, w = tx.shape[:2]
                    px = int((x[i]+HX[i])/(2*HX[i])*w); py = int((HY[i]-y[i])/(2*HY[i])*h)
                    for iy in range(max(py-1, 0), min(py+2, h)):
                        for ix in range(max(px-1, 0), min(px+2, w)):
                            if tx[iy, ix, 3] == 0 or g[iy, ix]:
                                tx[iy, ix, :3] = np.clip(colore, 0, 255); tx[iy, ix, 3] = 255
                                vern[iy, ix] = True; g[iy, ix] = False; fatti += 1
        if giro < 0:
            via = (male >= 2) & (male > bene)
            for i, p in enumerate(pezzi):
                h, w = p[0].shape[:2]
                s = via[OFF[i]:OFF[i+1]].reshape(h, w)
                p[0][s, 3] = 0
            print("sbavature tolte: texel", int(via.sum()))
            continue
        tot += fatti
        print("fessure chiuse: texel", fatti)
    return tot


def componi(pezzi, pivot, gruppo="Body", vernice=True):
    """un unico atlante: per ogni pannello il ritaglio fisso e, a parte, quello verniciabile (grigio)."""
    J = np.diag([.5, .5, -.5])
    fab = None
    if vernice:
        rgbv = np.concatenate([p[0][..., :3][p[1] & (p[0][..., 3] > 0)] for p in pezzi]).astype(float)
        if len(rgbv): fab = np.percentile(rgbv, 60, axis=0)
    ritagli = []
    for tx, vern, centro, t, b, hx, hy, _, _ in pezzi:
        h, w = tx.shape[:2]
        vm = vern & (tx[..., 3] > 0) if fab is not None else np.zeros((h, w), bool)
        for tinto, masc in ((False, (tx[..., 3] > 0) & ~vm), (True, vm)):
            if not masc.any(): continue
            yy, xx = np.nonzero(masc)
            y0, y1, x0, x1 = yy.min(), yy.max()+1, xx.min(), xx.max()+1
            q = np.where(masc[..., None], tx, 0)[y0:y1, x0:x1]
            if tinto:
                g = np.clip(GRIGIO*q[..., :3].max(2)/fab.max(), 0, 255).astype(np.uint8)
                q = np.dstack([g, g, g, q[..., 3]])
            sx = 2*hx/w; sy = 2*hy/h
            c = centro + t*(-hx + (x0+x1)/2*sx) + b*(hy - (y0+y1)/2*sy)
            ritagli.append((q.astype(np.uint8), c, t, b, (x1-x0)*sx/2, (y1-y0)*sy/2, tinto))
    ordine = sorted(range(len(ritagli)), key=lambda i: (-ritagli[i][0].shape[0], -ritagli[i][0].shape[1]))
    lato = 256
    while True:
        pos = {}; x = y = riga = 0; ok = True
        for i in ordine:
            h, w = ritagli[i][0].shape[:2]
            if x + w > lato: x = 0; y += riga + 1; riga = 0
            if w > lato or y + h > lato: ok = False; break
            pos[i] = (x, y); x += w+1; riga = max(riga, h)
        if ok: break
        lato *= 2
    print("  atlante riempito fino a", y+riga, "di", lato)
    img = np.zeros((lato, lato, 4), np.uint8); parti = []
    for i, (q, centro, t, b, hx, hy, tinto) in enumerate(ritagli):
        x0, y0 = pos[i]; h, w = q.shape[:2]
        img[y0:y0+h, x0:x0+w] = q
        c = J @ centro + np.array([8, 8 - pivot/2, 8])
        T = J @ t; B = J @ b; T /= np.linalg.norm(T); B /= np.linalg.norm(B)
        M = np.column_stack([T, B, np.cross(T, B)])
        mx, my = hx/2, hy/2
        a = [round(float(c[0]-mx), 4), round(float(c[1]-my), 4), round(float(c[2]), 4)]
        z = [round(float(c[0]+mx), 4), round(float(c[1]+my), 4), a[2]]
        assert min(a) >= -16 and max(z) <= 32, (a, z)
        parti.append({"from": a, "to": z, "origin": [round(float(v), 4) for v in c], "rot": motore.euler(M),
                      "px": (x0, y0, x0+w, y0+h), "group": gruppo, "tinto": tinto})
    hex_ = None if fab is None else "%02x%02x%02x" % tuple(int(round(v)) for v in fab)
    return img, parti, hex_


# ------------------------------------------------------------------ auto completa
def converti(path, grezzo=False):
    """-> dict con corpo, ruota, misure."""
    m, mats, nomi, extra = carica(path)
    titolo = extra.get("title", "")
    rs3 = titolo == RS3
    prof = PROFILI.get(titolo, {})
    nomi = list(nomi)
    cerca = lambda s: next((i for i, x in enumerate(mats) if x["nome"].endswith(s)), -1)
    ricetta = LOGHI.get(titolo)
    if ricetta:
        cancella_texture(mats, ricetta)
        logo = pezzi_logo(m, nomi, ricetta)
        print("triangoli di stemmi tolti", int(logo.sum()))
        m = m.parte(~logo)
        m = lisciare(m, mats, ricetta)
        spiana(m, mats, ricetta)
    alfa = np.full(len(mats), 255)
    if rs3:
        alfa[cerca("windows1")] = 150
        alfa[cerca("red_glass")] = LENTE_ROSSA
        da_buttare = np.zeros(len(m.V), bool)
    else:
        da_buttare = prepara(m, mats, prof)
    TEX = np.stack([x["tex"] for x in mats])
    nomi = nomi + ["piastra"]*int(max(0, m.pezzo.max()+1-len(nomi)))

    # ---- ruote
    if rs3:
        ruota_pz = np.array([("int:" not in s) and any(x in s for x in ("_TYRE", "_WHEEL_mm", "_ROTOR")) for s in nomi])
        ruota_t = ruota_pz[m.pezzo]
        gomme = [k for k in range(len(nomi)) if ruota_pz[k] and "_TYRE" in nomi[k]]
        centri = []
        for k in gomme:
            P = m.V[m.pezzo == k].reshape(-1, 3)
            centri.append((P.min(0)+P.max(0))/2)
        centri = np.array(centri)
        P = m.V[m.pezzo == gomme[0]].reshape(-1, 3)
        R = float(np.ptp(P[:, 1])/2)
        vernice = ([cerca("ext1")], True)
    else:
        coppie = {}
        for k, mt in set(zip(m.pezzo.tolist(), m.mat.tolist())):
            coppie[(k, mt)] = bool(prof["ruota"](nomi[k], mats[mt]["nome"]))
        ruota_t = np.array([coppie[(k, mt)] for k, mt in zip(m.pezzo.tolist(), m.mat.tolist())])
        c3 = m.V.mean(1)
        centri, raggi = [], []
        for su in (-1, 1):
            for sf in (-1, 1):
                s = ruota_t & (np.sign(c3[:, 0]) == su) & (np.sign(c3[:, 2]) == sf)
                P = m.V[s].reshape(-1, 3)
                centri.append((P.min(0)+P.max(0))/2); raggi.append(np.ptp(P[:, 1])/2)
        centri = np.array(centri); R = float(np.mean(raggi))
        vernice = ([i for i, x in enumerate(mats) if x["nome"].endswith(tuple(prof["vernice"]))], False)

    if rs3:
        # sovrapposizioni luminose e plexiglass dei fari: nascondevano il disegno sotto
        via = np.isin(m.mat, [cerca("Light_Glass"), cerca("Light_Em"), cerca("Emiss")])
        interno = np.array(["int:" in nomi[k] or "INTERIOR" in nomi[k] for k in range(len(nomi))])[m.pezzo]
        corpo = m.parte(~ruota_t & ~via)
        interno_c = interno[~ruota_t & ~via]
        # la carrozzeria resta tutta (un triangolo sottile scartato diventava un buco): si sfoltisce solo l'abitacolo
        vis = visibili(corpo, mats, TEX, alfa[corpo.mat] < 255) | ~interno_c
        corpo, interno_c = corpo.parte(vis), interno_c[vis]
        if grezzo:
            aperto = corpo.mat != cerca("windows1")
            vetri_mesh = corpo.parte(~aperto)
            corpo, interno_c = corpo.parte(aperto), interno_c[aperto]
    else:
        pezzo_via = np.array([any(s in n for s in prof.get("via_pezzi", ())) for n in nomi])
        via = np.isin(m.mat, [i for i, x in enumerate(mats) if x["nome"].endswith(tuple(prof["via"]))])
        if prof.get("via_regola"):
            pezzo_via |= np.array([bool(prof["via_regola"](n)) for n in nomi])
        tutto = m.parte(~ruota_t & ~via & ~da_buttare & ~pezzo_via[m.pezzo])
        vetro = np.isin(tutto.mat, [i for i, x in enumerate(mats) if x["nome"].endswith(tuple(prof["vetri"]))])
        # fuori = si vede anche a vetri chiusi; il resto che si vede dai finestrini e' abitacolo
        opaco = TEX.copy(); opaco[..., 3] = 255
        fuori_v = visibili(tutto, mats, opaco, np.zeros(len(tutto.V), bool))
        visti = visibili(tutto.parte(~vetro), mats, TEX, np.zeros(int((~vetro).sum()), bool))
        tieni = np.zeros(len(tutto.V), bool); tieni[np.nonzero(~vetro)[0][visti]] = True
        vid = tutto.vertici()
        toccati = np.zeros(vid.max()+1, bool); toccati[vid[tieni & np.isin(tutto.mat, vernice[0])]] = True
        tieni |= toccati[vid].any(1) & np.isin(tutto.mat, vernice[0]) & fuori_v
        corpo, interno_c = tutto.parte(tieni), ~fuori_v[tieni]
        vetri_mesh = tutto.parte(vetro)
    print("triangoli visibili", len(corpo.V), "di cui abitacolo", int(interno_c.sum()))

    gruppi = []
    solido = alfa[corpo.mat] == 255
    if grezzo:                              # liscio.py: servono solo le mesh ripulite
        linee = fughe(corpo, nomi) if rs3 else fughe(corpo, nomi, vernice[0])
        c = centri[max(range(len(centri)), key=lambda i: centri[i][0] + centri[i][2])]
        r = m.parte(ruota_t & (np.linalg.norm(m.V.mean(1) - c, axis=1) < R*1.3))
        r = Mesh(r.V - c, r.uv, r.N, r.mat, r.pezzo)
        fuori = r.parte(r.V.mean(1)[:, 0] > -.25)
        s = np.array([-1, 1, 1])
        ruota = Mesh.unisci(fuori, Mesh(fuori.V*s, fuori.uv, fuori.N*s, fuori.mat, fuori.pezzo))
        TEXr = TEX.copy()
        for i, x in enumerate(mats):
            for suff, (k, piu) in ({"wheel1": (1.9, 62)} if rs3 else prof["cerchi"]).items():
                if x["nome"].endswith(suff):
                    TEXr[i, ..., :3] = np.clip(TEXr[i, ..., :3].astype(float)*k + piu, 0, 255).astype(np.uint8)
        ruota = ruota.parte(visibili(ruota, mats, TEXr, np.zeros(len(ruota.V), bool)))
        P3 = m.V.reshape(-1, 3)
        return {"vetri_mesh": vetri_mesh, "corpo_mesh": corpo, "interno": interno_c, "mats": mats, "TEX": TEX, "TEXr": TEXr, "vernice": vernice,
                "linee": linee, "ruota_mesh": ruota, "R": R, "centri": centri, "misure": np.ptp(P3, axis=0), "extra": extra}
    stemma = np.zeros(len(corpo.V), bool)
    for comp, n_, p0_ in (stemmi(corpo, [cerca("badges1"), cerca("misc1")], cerca("ext1")) if rs3 else []):
        stemma[comp] = True
        gruppi.append((comp, n_, p0_, "d"))
    print("scritte e stemmi", len(gruppi))
    solido &= ~stemma
    cm = corpo.V.mean(1)
    fari = ["lights1", "red_glass"] if rs3 else prof["fari"]
    faro = np.isin(corpo.mat, [i for i, x in enumerate(mats) if x["nome"].endswith(tuple(fari))]) & (cm[:, 2] < -.38*np.ptp(corpo.V[..., 2])) \
        & (cm[:, 1] > .45*corpo.V[..., 1].max()) & (np.abs(cm[:, 0]) > 4) & ~interno_c
    for lato_ in (cm[:, 0] < 0, cm[:, 0] > 0):
        gruppi += [g + ("f",) for g in raggruppa(corpo, np.nonzero(faro & lato_)[0], 50, 2.2, 9, 92)]
    solido &= ~faro
    if rs3:
        classi = ((solido & ~interno_c, 11, .2, 9, 60, 0), (solido & interno_c, 34, .7, 8, 12, 0))
    else:           # vernice precisa, plastiche un po' meno, abitacolo (visto dai finestrini) a grandi tratti
        carr = np.isin(corpo.mat, vernice[0])
        classi = ((solido & ~interno_c & carr, 11, .2, 9, 60, 0), (solido & ~interno_c & ~carr, 22, .4, 8, 22, .35),
                  (solido & interno_c, 55, 1.5, 9, 12, 1.0))
    for sel, ang, sc, rag, quota, minimo in classi:
        nuovi = raggruppa(corpo, np.nonzero(sel)[0], ang, sc, rag, quota)
        nuovi = [g for g in nuovi if corpo.area[g[0]].sum() >= minimo]
        print("  gruppi", len(nuovi))
        gruppi += [g + ("s",) for g in nuovi]
    for a in sorted(set(alfa[alfa < 255])):
        gruppi += [g + ("v",) for g in raggruppa(corpo, np.nonzero((alfa[corpo.mat] == a) & ~faro)[0], 14, .45, 12)]
    global RES
    RES = 6.5 if rs3 else prof.get("res", 5.5)
    linee = fughe(corpo, nomi) if rs3 else fughe(corpo, nomi, vernice[0])
    pezzi = cuoci(corpo, mats, TEX, gruppi, vernice, linee, alfa)
    tappa(corpo, mats, TEX, pezzi, alfa, vernice, sbuccia=not rs3)
    pivot = R + 2
    img, parti, hex_ = componi(pezzi, pivot)
    print("pannelli carrozzeria", len(pezzi), "elementi", len(parti), "atlante", img.shape[0])

    # ---- una ruota (anteriore), con la faccia esterna anche all'interno
    davanti_destra = max(range(len(centri)), key=lambda i: centri[i][0] + centri[i][2])
    c = centri[davanti_destra]
    dentro = ruota_t & (np.linalg.norm(m.V.mean(1) - c, axis=1) < R*1.3)
    r = m.parte(dentro); r.V = r.V - c
    r = Mesh(r.V, r.uv, r.N, r.mat, r.pezzo)
    fuori = r.parte(r.V.mean(1)[:, 0] > -.25)
    specchio = np.array([-1, 1, 1])
    altro = Mesh(fuori.V*specchio, fuori.uv, fuori.N*specchio, fuori.mat, fuori.pezzo)
    ruota = Mesh.unisci(fuori, altro)
    # cerchio metallico: nel file e' quasi nero, il riflesso del metallo lo rende grigio
    TEXr = TEX.copy()
    chiari = {"wheel1": (1.9, 62)} if rs3 else prof["cerchi"]
    for i, x in enumerate(mats):
        for suff, (k, piu) in chiari.items():
            if x["nome"].endswith(suff):
                TEXr[i, ..., :3] = np.clip(TEXr[i, ..., :3].astype(float)*k + piu, 0, 255).astype(np.uint8)
    vis = visibili(ruota, mats, TEXr, np.zeros(len(ruota.V), bool))
    ruota = ruota.parte(vis)
    gr = [g + ("s",) for g in raggruppa(ruota, np.arange(len(ruota.V)), *((19, .38, 7) if rs3 else (24, .5, 7)))]
    pr = cuoci(ruota, mats, TEXr, gr, ([], False), {}, alfa)
    rimg, rparti, _ = componi(pr, 0.0, "Wheel", vernice=False)
    print("pannelli ruota", len(rparti), "atlante", rimg.shape[0])

    P3 = m.V.reshape(-1, 3)
    return {"corpo": (img, parti, hex_), "ruota": (rimg, rparti), "R": R, "pivot": pivot,
            "centri": centri, "misure": np.ptp(P3, axis=0), "extra": extra, "mesh": m, "mats": mats}


def scrivi(nome, img, parti, colore=None):
    """texture, modello e definizione dell'item; le parti "tinto" prendono il colore scelto dal meccanico."""
    root = os.path.join(motore.PACK, "assets", motore.NS)
    for sub in ("textures/item", "models/item", "items"):
        os.makedirs(os.path.join(root, sub), exist_ok=True)
    s = 16/img.shape[0]
    els = []
    for p in parti:
        u0, v0, u1, v1 = [round(float(v*s), 5) for v in p["px"]]
        rx, ry, rz = p["rot"]
        facce = {"south": {"uv": [u0, v0, u1, v1], "texture": "#t"}, "north": {"uv": [u1, v0, u0, v1], "texture": "#t"}}
        if p["tinto"]:
            for f in facce.values(): f["tintindex"] = 0
        if "dentro" in p:                      # t x v guarda fuori: la faccia "south" e' quella interna
            a0, b0, a1, b1 = [round(float(v*s), 5) for v in p["dentro"]]
            facce["south"] = {"uv": [a0, b0, a1, b1], "texture": "#t"}
        els.append({"from": p["from"], "to": p["to"], "rotation": {"origin": p["origin"], "x": rx, "y": ry, "z": rz},
                    "faces": facce})
    Image.fromarray(img).save(f"{root}/textures/item/{nome}.png", optimize=True)
    tex = f"{motore.NS}:item/{nome}"
    json.dump({"textures": {"t": tex, "particle": tex}, "elements": els},
              open(f"{root}/models/item/{nome}.json", "w"), separators=(",", ":"))
    item = {"type": "minecraft:model", "model": tex}
    if colore:
        r, g, b = motore.tinta_di(colore)
        item["tints"] = [{"type": "minecraft:custom_model_data", "index": 0, "default": (r << 16) | (g << 8) | b}]
    json.dump({"model": item}, open(f"{root}/items/{nome}.json", "w"))
    old = f"{root}/textures/item/{nome}_vernice.png"
    if os.path.exists(old): os.remove(old)


def salva(vid, d):
    img, parti, hex_ = d["corpo"]
    scrivi(vid, img, parti, hex_)
    scrivi("ruota_"+vid, *d["ruota"])
    d["colore"] = hex_
    return hex_
