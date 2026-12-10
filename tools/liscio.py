"""Auto dal GLB con superfici continue: la forma vera semplificata in pochi triangoli puliti, ognuno un
elemento con colori pieni e bordo netto (niente migliaia di scaglie sovrapposte) - @Adryh01"""
import os
import numpy as np
from scipy.cluster.vq import kmeans2
from scipy.ndimage import uniform_filter, distance_transform_edt, label
from skimage.measure import marching_cubes
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
import fast_simplification
from PIL import Image, ImageDraw

import motore
import glbauto as G

SCURO = (22, 22, 24)
LATO = 4096
ORLO = .11            # quanto ogni triangolo sborda sui vicini (unita' auto), per non lasciare fessure
N_PESO = .7           # quanto conta la normale quando si cerca il colore: niente colori presi dall'altra faccia


# ------------------------------------------------------------------ colori della superficie vera
def luce(n):
    """la luce delle entita' di Minecraft, mediata su tutte le direzioni in cui l'auto puo' essere girata."""
    L = np.array([[.2, 1, -.7], [-.2, 1, .7]]); L /= np.linalg.norm(L, axis=1, keepdims=True)
    a = np.linspace(0, 2*np.pi, 24, endpoint=False)
    giri = np.array([[[np.cos(x), 0, np.sin(x)], [0, 1, 0], [-np.sin(x), 0, np.cos(x)]] for x in a])
    d = np.einsum("lc,gcd->gld", L, giri)                       # direzioni delle luci viste dall'auto
    tab_y = np.linspace(-1, 1, 81)
    nn = np.stack([np.sqrt(1 - tab_y**2), tab_y, 0*tab_y], 1)
    s = np.maximum(0, np.einsum("kc,glc->kgl", nn, d)).sum(2)
    tab = np.minimum(1, s*.6 + .4).mean(1)
    return np.interp(np.clip(n[..., 1], -1, 1), tab_y, tab)


def campioni(m, mats, TEX, vernice, passo):
    """punti fitti sulla superficie originale: posizione, normale, colore, e se e' carrozzeria."""
    E = np.linalg.norm(m.V - np.roll(m.V, 1, axis=1), axis=2).max(1)
    n = np.clip(np.ceil(E/passo).astype(int), 1, 60)
    P, N, C, V = [], [], [], []
    for k in np.unique(n):
        T = np.nonzero(n == k)[0]
        b = []
        for i in range(k):
            for j in range(k-i):
                b.append(((i+1/3)/k, (j+1/3)/k))
                if i+j < k-1: b.append(((i+2/3)/k, (j+2/3)/k))
        b = np.array(b); B = np.column_stack([1-b.sum(1), b])
        p = np.einsum("sv,tvc->tsc", B, m.V[T]).reshape(-1, 3)
        uv = np.einsum("sv,tvc->tsc", B, m.uv[T]).reshape(-1, 2) % 1.0
        mat = np.repeat(m.mat[T], len(B))
        col = TEX[mat, (uv[:, 1]*1023.999).astype(int), (uv[:, 0]*1023.999).astype(int)].astype(float)
        rgb = col[:, :3]
        rgb[col[:, 3] < 100] = SCURO                     # griglie traforate: dietro c'e' il buio
        vern = G.e_vernice(mat, rgb, vernice)
        P.append(p); C.append(rgb); V.append(vern)
        ns = np.einsum("sv,tvc->tsc", B, m.N[T]).reshape(-1, 3)      # normali morbide del modello vero
        ns /= np.linalg.norm(ns, axis=1, keepdims=True) + 1e-12
        nf = np.repeat(m.n[T], len(B), axis=0)
        ns[(ns*nf).sum(1) < 0] *= -1
        N.append(ns)
    P, N, C, V = [np.concatenate(x) for x in (P, N, C, V)]
    return P, N, C, V


def tavolozza(C, V, k, soglia=48):
    """pochi colori pieni al posto del rumore delle fotografie."""
    rng = np.random.default_rng(1)
    base = C[~V]
    scelti = base[rng.choice(len(base), min(40000, len(base)), replace=False)]
    scelti = np.where((scelti @ [.3, .6, .1] < soglia)[:, None], SCURO, scelti)    # un nero solo, niente trama
    centri, _ = kmeans2(scelti, min(k, len(np.unique(scelti.astype(int), axis=0))), minit="++", seed=2, iter=25)
    centri = centri[np.isfinite(centri).all(1)]
    C = np.where((C @ [.3, .6, .1] < soglia)[:, None], SCURO, C)
    _, et = cKDTree(centri).query(C)
    return np.clip(centri, 0, 255).astype(np.uint8), et


# ------------------------------------------------------------------ geometria
def leviga(P, F, giri, spigolo=38):
    """liscia le superfici (Taubin, non si restringe) lasciando fermi spigoli veri e bordi."""
    n = np.cross(P[F[:, 1]]-P[F[:, 0]], P[F[:, 2]]-P[F[:, 0]])
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    lati = {}
    for t, (a, b, c) in enumerate(F):
        for e in ((a, b), (b, c), (c, a)):
            lati.setdefault((min(e), max(e)), []).append(t)
    fermi = np.zeros(len(P), bool)
    for (a, b), tt in lati.items():
        if len(tt) != 2 or abs(np.dot(n[tt[0]], n[tt[1]])) < np.cos(np.radians(spigolo)):
            fermi[a] = fermi[b] = True
    E = np.array(list(lati))
    A = coo_matrix((np.ones(len(E)*2), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), (len(P), len(P))).tocsr()
    grado = np.asarray(A.sum(1)).ravel() + 1e-9
    Q = P.copy()
    for _ in range(giri):
        for k in (.55, -.57):
            d = A @ Q / grado[:, None] - Q
            Q = Q + np.where(fermi[:, None], 0, k*d)
    return Q


def semplifica(m, quanti, saldatura=.15, minima=1.2, giri=0):
    """triangoli della forma semplificata (n,3,3), con le normali orientate come l'originale."""
    P = m.V.reshape(-1, 3)
    q = np.round(P/saldatura).astype(np.int64)
    _, primo, inv = np.unique(q, axis=0, return_index=True, return_inverse=True)
    punti = P[primo]; F = inv.ravel().reshape(-1, 3)
    F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
    F = F[np.unique(np.sort(F, 1), axis=0, return_index=True)[1]]
    if len(F) > quanti:
        punti, F = fast_simplification.simplify(punti.astype(np.float32), F.astype(np.int32),
                                                target_count=quanti, agg=7)
    punti = np.asarray(punti, float); F = np.asarray(F)
    punti = leviga(punti, F, giri) if giri else punti
    T = punti[F]
    area = np.linalg.norm(np.cross(T[:, 1]-T[:, 0], T[:, 2]-T[:, 0]), axis=1)/2
    # via i coriandoli staccati
    n = len(punti)
    a = coo_matrix((np.ones(len(F)*2), (np.r_[F[:, 0], F[:, 1]], np.r_[F[:, 1], F[:, 2]])), (n, n))
    _, comp = connected_components(a, directed=False)
    grande = np.bincount(comp[F[:, 0]], weights=area, minlength=comp.max()+1)
    T = T[(area > .02) & (grande[comp[F[:, 0]]] > minima)]
    return T


def fodera(P, N, tappi, quanti, cella=.28, gonfio=.34, giri=8):
    """una pelle unica e continua tesa sopra la superficie vera: si prende solo cio' che si raggiunge da
    fuori (a vetri chiusi), si liscia e si riduce. I tappi (vetri, fondo) alla fine si tolgono."""
    tutti = np.vstack([P, tappi])
    lo = tutti.min(0) - 5*cella; n = np.ceil((tutti.max(0) - lo)/cella).astype(int) + 6
    pieno = np.zeros(n, bool)
    i = np.round((tutti - lo)/cella).astype(int); pieno[i[:, 0], i[:, 1], i[:, 2]] = True
    vicini = np.nonzero(distance_transform_edt(~pieno)*cella < gonfio + 2.5*cella)
    albero = cKDTree(tutti)
    d = np.full(n, gonfio + 3*cella, np.float32)
    d[vicini], _ = albero.query(lo + np.stack(vicini, 1)*cella, workers=-1)
    zone, _ = label(d > gonfio)
    d[(d > gonfio) & (zone != zone[0, 0, 0])] = 0                 # le sacche chiuse dentro non contano
    punti, F, _, _ = marching_cubes(d, gonfio, spacing=(cella,)*3)
    punti = leviga(punti + lo, F, giri, 55)
    punti, F = fast_simplification.simplify(punti.astype(np.float32), F.astype(np.int32), target_count=quanti, agg=5)
    punti = np.asarray(punti, float); F = np.asarray(F)
    punti = leviga(punti, F, 2, 35)
    T = punti[F]
    # il verso: quello della maggioranza rispetto alle normali del modello
    c = T.mean(1); nf = np.cross(T[:, 1]-T[:, 0], T[:, 2]-T[:, 0])
    _, j = cKDTree(P).query(c)
    if np.median((nf*N[j]).sum(1) / (np.linalg.norm(nf, axis=1) + 1e-12)) < 0: T = T[:, ::-1]
    # via i tappi: restano i finestrini aperti
    _, k = albero.query(c)
    return T[(k < len(P)) & (np.linalg.norm(nf, axis=1) > .04)]


# ------------------------------------------------------------------ un triangolo = un elemento
def orienta(T, albero, N, orientati=False):
    """per ogni triangolo: origine, assi t e b, vertici nel piano; la normale guarda dalla parte dell'originale."""
    out = []
    for tri in T:
        lati = [np.linalg.norm(tri[(i+1) % 3]-tri[i]) for i in range(3)]
        i = int(np.argmax(lati))
        a, b, c = tri[i], tri[(i+1) % 3], tri[(i+2) % 3]
        t = (b-a)/(lati[i]+1e-12)
        h = c - a - t*np.dot(c-a, t)
        v = h/(np.linalg.norm(h)+1e-12)
        n = np.cross(t, v)
        _, j = albero.query((a+b+c)/3, k=6)
        guida = np.cross(tri[1]-tri[0], tri[2]-tri[0]) if orientati else N[j].sum(0)
        if np.dot(n, guida) < 0:                  # si gira il triangolo, cosi' t x v guarda fuori
            a, b = b, a; t = -t; n = -n
        q = np.array([[0, 0], [lati[i], 0], [np.dot(c-a, t), np.linalg.norm(c - a - t*np.dot(c-a, t))]])
        out.append((a, t, v, n, q))
    return out


def visti(T, vetri):
    """tiene solo i triangoli che si vedono da fuori a vetri chiusi (via la pelle interna dell'abitacolo)."""
    def mesh(X):
        n = np.cross(X[:, 1]-X[:, 0], X[:, 2]-X[:, 0]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
        z = np.zeros(len(X), int)
        return G.Mesh(X, np.zeros((len(X), 3, 2)), np.repeat(n[:, None], 3, 1), z, z)
    tutto = mesh(np.concatenate([T, vetri]))
    bianco = np.full((1, 1024, 1024, 4), 255, np.uint8)
    v = G.visibili(tutto, [None], bianco, np.zeros(len(tutto.V), bool))
    return T[v[:len(T)]]


PPU = 15.0


def proiezioni(m, mats, TEX, vernice, alto):
    """il muso e il dietro veri fotografati in piano: fari, griglie, scarichi e prese d'aria restano fedeli."""
    out = []
    for verso in (1.0, -1.0):
        r = np.array([verso, 0, 0.]); su = np.array([0, 1., 0]); d = np.array([0, 0, verso])
        W, H = int(56*PPU), int((alto+6)*PPU)
        q = m.V
        P = np.stack([q @ r*PPU + W/2, H - (q @ su + 3)*PPU], -1)
        col, zb, tid = G.tela(H, W)
        G._raster(P, q @ d, m.uv, np.ones((len(q), 3)), m.mat, TEX, 90, col, zb, tid, True)
        mm = m.mat[np.maximum(tid, 0)]
        vern = (tid >= 0) & G.e_vernice(mm, col, vernice)
        out.append((verso, r, col[..., :3].copy(), zb, tid, vern))
    return out


def proietta(viste, p, n, colori, vern):
    """dove la superficie guarda avanti o indietro il colore si prende dalla foto piana."""
    preso = np.zeros(len(p), bool)
    for verso, r, col, zb, tid, vv in viste:
        H, W = tid.shape
        x = np.clip((p @ r*PPU + W/2).astype(int), 0, W-1); y = np.clip((H - (p[:, 1]+3)*PPU).astype(int), 0, H-1)
        ok = (n[:, 2]*verso > .28) & (tid[y, x] >= 0) & (zb[y, x] - p[:, 2]*verso < 1.4) & (zb[y, x] - p[:, 2]*verso > -7)
        colori[ok] = col[y[ok], x[ok]]; vern[ok] = vv[y[ok], x[ok]]; preso |= ok
    return preso


def cuoci(T, P, N, C, V, k, righe=None, dentro=False, viste=None, vid=None):
    centri, et = tavolozza(C, V, k)
    nero = len(centri)
    colori = np.vstack([centri, [[0, 0, 0]]]).astype(np.uint8)
    et = np.where(V, nero, et)                           # l'ultima etichetta e' la carrozzeria
    albero = cKDTree(np.hstack([P, N*N_PESO]))
    vicini = cKDTree(P)
    scuro = int(np.argmin(np.linalg.norm(centri.astype(float) - SCURO, axis=1)))
    forme = orienta(T, vicini, N, dentro)
    basi = []
    for a, t, v, n, q in forme:
        lo = q.min(0) - ORLO; hi = q.max(0) + ORLO
        basi.append((lo, hi - lo))
    area = sum(s[0]*s[1] for _, s in basi)*(1.25 if dentro else 1)
    res = min(13.0, float(np.sqrt(.78*LATO*LATO/area)))
    ln = luce(N)
    segmenti = np.array([s for l in righe.values() for s in l]) if righe else np.zeros((0, 2, 3))
    mezzi = cKDTree(segmenti.mean(1)) if len(segmenti) else None
    punti, chiavi = [], []
    for (a, t, v, n, q), (lo, s) in zip(forme, basi):
        w, h = max(2, int(np.ceil(s[0]*res))), max(2, int(np.ceil(s[1]*res)))
        X, Y = np.meshgrid(lo[0] + (np.arange(w)+.5)/res, lo[1] + (h - np.arange(h)-.5)/res)
        p = np.stack([X, Y], -1)
        mm = q.mean(0)
        dist = np.full(X.shape, -1e9)
        for i in range(3):
            e = q[(i+1) % 3]-q[i]; ne = np.array([e[1], -e[0]]); ne /= np.linalg.norm(ne)+1e-12
            if np.dot(mm-q[i], ne) > 0: ne = -ne
            dist = np.maximum(dist, (p - q[i]) @ ne)
        masc = dist <= ORLO
        if not masc.any(): masc[h//2, w//2] = True
        # il colore si legge dentro il triangolo: i punti dell'orlo si riportano verso il centro
        yy, xx = np.nonzero(masc)
        pp = p[yy, xx]
        det = (q[1, 0]-q[0, 0])*(q[2, 1]-q[0, 1]) - (q[2, 0]-q[0, 0])*(q[1, 1]-q[0, 1]) + 1e-12
        s1 = ((pp[:, 0]-q[0, 0])*(q[2, 1]-q[0, 1]) - (q[2, 0]-q[0, 0])*(pp[:, 1]-q[0, 1]))/det
        s2 = ((q[1, 0]-q[0, 0])*(pp[:, 1]-q[0, 1]) - (pp[:, 0]-q[0, 0])*(q[1, 1]-q[0, 1]))/det
        B = np.clip(np.stack([1-s1-s2, s1, s2], 1), .02, None); B /= B.sum(1, keepdims=True)
        pp = B @ q
        punti.append((masc, yy, xx, w, h, lo))
        chiavi.append(np.hstack([a + np.outer(pp[:, 0], t) + np.outer(pp[:, 1], v), np.tile(n*N_PESO, (len(pp), 1))]))
    chiavi = np.concatenate(chiavi)
    cerca = chiavi.copy()
    if dentro: cerca[:, :3] -= cerca[:, 3:]/N_PESO*.3                   # la pelle sta un filo fuori dalla superficie
    if dentro:                                          # voto fra i vicini: niente filetti neri dalle fughe
        etichette = np.zeros(len(cerca), int); j = np.zeros(len(cerca), int)
        for i0 in range(0, len(cerca), 100000):                           # a blocchi: la memoria e' poca
            _, jj = albero.query(cerca[i0:i0+100000], k=16, workers=2)
            voti = et[jj]
            conta = np.stack([(voti == c).sum(1, dtype=np.int16) for c in range(len(colori))], 1).astype(np.float32)
            conta[:, nero] *= 1.8
            etichette[i0:i0+100000] = conta.argmax(1); j[i0:i0+100000] = jj[:, 0]
    else:
        _, j = albero.query(cerca, workers=2)
        etichette = et[j]
    if viste:                                            # sopra ai colori presi vicino, la foto di muso e coda
        col = np.zeros((len(chiavi), 3)); vv = np.zeros(len(chiavi), bool)
        preso = proietta(viste, chiavi[:, :3], chiavi[:, 3:]/N_PESO, col, vv)
        extra = preso & ~vv
        col = np.where((col @ [.3, .6, .1] < 34)[:, None], SCURO, col)
        fini, ef = tavolozza(col[extra], np.zeros(int(extra.sum()), bool), 30, soglia=34)
        nero = len(colori) - 1
        etichette = etichette.copy()
        etichette[preso & vv] = nero
        etichette[extra] = len(colori) + ef
        colori = np.vstack([colori, fini]).astype(np.uint8)
    if dentro:                       # contorni netti: carrozzeria si'/no decisa con tutti i texel vicini
        albero_t = cKDTree(chiavi)
        gialli = etichette == nero
        nuovi = etichette.copy()
        for i0 in range(0, len(chiavi), 60000):
            _, jj = albero_t.query(chiavi[i0:i0+60000], k=220, workers=2)
            quota = gialli[jj].mean(1)
            qui = np.arange(i0, i0+len(jj))
            si = quota > .5
            nuovi[qui[si]] = nero
            via = ~si & gialli[qui]
            if via.any():
                altri = jj[via]
                primo = np.argmax(~gialli[altri], axis=1)
                nuovi[qui[via]] = etichette[altri[np.arange(len(altri)), primo]]
        etichette = nuovi
        i0 = 0
        for (a, t, v, n, q), (masc, yy, xx, w, h, lo) in zip(forme, punti):
            c = a + t*q[:, 0].mean() + v*q[:, 1].mean()
            if abs(c[0]) > 2 and n[0]*np.sign(c[0]) < -.45:
                etichette[i0:i0+len(yy)] = scuro
            i0 += len(yy)
    zona = np.full(len(chiavi), -1)
    if vid:                                              # finestrini, cornici e tetto: bordi dritti
        import finestre
        zona = finestre.zone(vid, chiavi[:, :3], chiavi[:, 3:]/N_PESO)
        indice = {finestre.VERNICE: nero}
        for z, c in finestre.COLORI.items():
            indice[z] = len(colori); colori = np.vstack([colori, c]).astype(np.uint8)
    chiaro = ln[j]
    ritagli, inizio = [], 0
    for (a, t, v, n, q), (masc, yy, xx, w, h, lo) in zip(forme, punti):
        e = etichette[inizio:inizio+len(yy)]
        mult = np.ones((h, w))
        mult[yy, xx] = np.clip(chiaro[inizio:inizio+len(yy)]/luce(n), .86, 1.09)    # sfumatura continua fra i triangoli
        zz = zona[inizio:inizio+len(yy)]
        inizio += len(yy)
        presenti = np.unique(e)
        img = np.zeros((h, w), int)
        img[yy, xx] = e
        if len(presenti) > 1:                            # niente puntini: in ogni intorno vince il colore piu' presente
            voti = np.stack([uniform_filter(((img == c) & masc).astype(float), 5, mode="constant") for c in presenti])
            img = presenti[voti.argmax(0)]
        else:
            img[:] = presenti[0]
        centro = a + t*(lo[0] + w/res/2) + v*(lo[1] + h/res/2)
        if mezzi is not None:                            # fughe di porte e cofano: linee sottili e continue
            vicine = mezzi.query_ball_point(centro, np.hypot(w, h)/res/2 + 1.5)
            S = segmenti[vicine] - a if vicine else np.zeros((0, 2, 3))
            S = S[(np.abs(S @ n) < .6).all(1)] if len(S) else S
            if len(S):
                foglio = Image.new("L", (w, h), 0); penna = ImageDraw.Draw(foglio)
                for s0, s1_ in S:
                    penna.line([((s0 @ t - lo[0])*res, h - (s0 @ v - lo[1])*res),
                                ((s1_ @ t - lo[0])*res, h - (s1_ @ v - lo[1])*res)], fill=255, width=2)
                img = np.where((np.array(foglio) > 0) & (img == nero), scuro, img)
        if (zz != -1).any():
            masc = masc.copy()
            for z in np.unique(zz[zz != -1]):
                s_ = zz == z
                if z == -2: masc[yy[s_], xx[s_]] = False
                else:
                    img[yy[s_], xx[s_]] = indice[z]
                    if z != 0: mult[yy[s_], xx[s_]] = 1
        for tinto in (False, True):
            qui = masc & ((img == nero) == tinto)
            if qui.sum() < (3 if len(presenti) > 1 else 1): continue
            tx = np.zeros((h, w, 4), np.uint8)
            base = np.full((h, w, 3), G.GRIGIO) if tinto else colori[np.where(img == nero, 0, img)].astype(float)
            tx[..., :3] = np.clip(base*mult[..., None], 0, 255)
            tx[..., 3] = np.where(qui, 255, 0)
            ritagli.append((tx, centro, t, v, w/res/2, h/res/2, tinto, dentro))
    print("  triangoli", len(T), "texel per unita'", round(res, 1))
    return ritagli


def componi(ritagli, pivot, gruppo):
    """atlante a scaffali + elementi nel formato di glbauto.scrivi."""
    J = np.diag([.5, .5, -.5])
    tessere = [r[0] for r in ritagli]
    fondi = {}
    for i, r in enumerate(ritagli):                      # il rovescio di un triangolo e' fodera scura, a meta' texel
        if not r[7]: continue
        al = r[0][..., 3]; al = np.pad(al, ((0, al.shape[0] % 2), (0, al.shape[1] % 2)))
        al = al.reshape(al.shape[0]//2, 2, al.shape[1]//2, 2).max((1, 3))
        d = np.zeros((*al.shape, 4), np.uint8); d[..., :3] = (30, 30, 34); d[..., 3] = al
        fondi[i] = len(tessere); tessere.append(d)
    ordine = sorted(range(len(tessere)), key=lambda i: (-tessere[i].shape[0], -tessere[i].shape[1]))
    lato = 256
    while True:
        pos = {}; x = y = riga = 0; ok = True
        for i in ordine:
            h, w = tessere[i].shape[:2]
            if x + w > lato: x = 0; y += riga + 2; riga = 0
            if w > lato or y + h > lato: ok = False; break
            pos[i] = (x, y); x += w+2; riga = max(riga, h)
        if ok: break
        lato *= 2
    assert lato <= LATO, lato
    img = np.zeros((lato, lato, 4), np.uint8); parti = []
    for i, (q, centro, t, b, hx, hy, tinto, _) in enumerate(ritagli):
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
        if i in fondi:
            xd, yd = pos[fondi[i]]; d = tessere[fondi[i]]
            img[yd:yd+d.shape[0], xd:xd+d.shape[1]] = d
            parti[-1]["dentro"] = (xd, yd, xd + w/2, yd + h/2)
    return img, parti


# ------------------------------------------------------------------ pezzi semplici disegnati a mano
def piatto(centro, t, v, hx, hy, colore):
    tx = np.zeros((4, 4, 4), np.uint8); tx[..., :3] = colore; tx[..., 3] = 255
    return (tx, np.array(centro, float), np.array(t, float), np.array(v, float), hx, hy, False, False)


def blocco(u0, u1, y0, y1, f0, f1, colore):
    c = [(u0+u1)/2, (y0+y1)/2, (f0+f1)/2]; hu, hy, hf = (u1-u0)/2, (y1-y0)/2, (f1-f0)/2
    return [piatto((u0, c[1], c[2]), (0, 0, 1), (0, 1, 0), hf, hy, colore),
            piatto((u1, c[1], c[2]), (0, 0, 1), (0, 1, 0), hf, hy, colore),
            piatto((c[0], y0, c[2]), (1, 0, 0), (0, 0, 1), hu, hf, colore),
            piatto((c[0], y1, c[2]), (1, 0, 0), (0, 0, 1), hu, hf, colore),
            piatto((c[0], c[1], f0), (1, 0, 0), (0, 1, 0), hu, hy, colore),
            piatto((c[0], c[1], f1), (1, 0, 0), (0, 1, 0), hu, hy, colore)]


def abitacolo(base, sedile_f=-3.0):
    """interni semplici: pianale, due sedili, divanetto, cruscotto e volante."""
    R = base["R"]; L, H = base["misure"][0], base["misure"][1]
    avanti = max(c[2] for c in base["centri"]); dietro = min(c[2] for c in base["centri"])
    w = L*.34
    nero, sella, cucito, plancia = (20, 20, 22), (38, 38, 42), (52, 52, 58), (28, 29, 32)
    suolo = R*.7
    out = blocco(-w, w, suolo, suolo+.5, dietro+R+1, avanti-R-1, nero)
    cima = H*.70
    for u in (-6.5, 6.5):                                              # sedili davanti
        out += blocco(u-4, u+4, suolo+.5, suolo+3, sedile_f-3, sedile_f+4, sella)
        out += blocco(u-3.6, u+3.6, suolo+3, cima, sedile_f-4.8, sedile_f-2.8, sella)
        out += blocco(u-1.6, u+1.6, cima, cima+2.2, sedile_f-4.6, sedile_f-3.2, cucito)
    fondo = max(dietro+R-1, sedile_f-17)
    out += blocco(-w+1, w-1, suolo+.5, suolo+3.5, fondo, fondo+6, sella)           # divanetto
    out += blocco(-w+1, w-1, suolo+3.5, H*.62, fondo-1.6, fondo+.4, sella)
    muso = avanti-R-3
    out += blocco(-w, w, suolo+4, H*.55, muso-2, muso+1, plancia)                  # cruscotto
    out += blocco(-2.5, 2.5, H*.55, H*.55+1.8, muso-2, muso-1.4, (40, 70, 100))    # schermo
    y, f = H*.54, muso-4                                                 # volante
    for du, dy, hu, hy in ((0, 2.4, 1.8, .45), (0, -2.4, 1.8, .45), (-2.4, 0, .45, 1.8), (2.4, 0, .45, 1.8), (0, 0, 2.2, .35)):
        out += blocco(-6.5+du-hu, -6.5+du+hu, y+dy-hy, y+dy+hy, f-.4, f+.4, nero)
    return out


def gomma(R, largo, lati=24):
    """pneumatico tondo e pulito, con il fondo scuro dietro le razze."""
    out = []
    dentro = R*.70
    passo = 2*np.pi/lati
    for i in range(lati):
        a = (i+.5)*passo
        radiale = np.array([0, np.sin(a), np.cos(a)]); tang = np.array([0, np.cos(a), -np.sin(a)])
        m = R*np.cos(passo/2)
        out.append(piatto(radiale*m, (1, 0, 0), tang, largo, R*np.sin(passo/2)+.04, (22, 22, 24)))
        for x in (-largo, largo):                                           # spalla
            centro = radiale*(dentro+m)/2 + np.array([x, 0, 0])
            out.append(piatto(centro, radiale, tang, (m-dentro)/2+.05, R*np.sin(passo/2)+.04, (31, 31, 34)))
    for x in (-.3, .3):                                                     # disco di fondo
        for i in range(8):
            a = i*np.pi/8
            radiale = np.array([0, np.sin(a), np.cos(a)]); tang = np.array([0, np.cos(a), -np.sin(a)])
            out.append(piatto((x, 0, 0), radiale, tang, dentro, dentro*np.tan(np.pi/16)+.02, (16, 16, 18)))
    return out


# ------------------------------------------------------------------ auto completa
def converti(path, esterno=4800, cerchio=900):
    base = G.converti(path, grezzo=True)
    base["vid"] = os.path.splitext(os.path.basename(path))[0]
    return monta(base, esterno, cerchio)


def monta(base, esterno=4800, cerchio=900):
    mats, TEX, R = base["mats"], base["TEX"], base["R"]
    zs = [c[2] for c in base["centri"]]
    # fari e fanali stanno dietro le loro lenti: davanti e dietro alle ruote non sono "interni" e non sono finestrini
    code = base["corpo_mesh"].V[..., 2]
    davanti, dietro = code.max() - 10, code.min() + 10

    def lampade(m):
        c = m.V.mean(1)
        return ((c[:, 2] > davanti) | (c[:, 2] < dietro)) & (c[:, 1] < base["misure"][1]*.72)
    corpo = base["corpo_mesh"].parte(~(base["interno"] & ~lampade(base["corpo_mesh"])))
    finestrini = base["vetri_mesh"].parte(~lampade(base["vetri_mesh"]))
    vernice = base["vernice"]
    P, N, C, V = campioni(corpo, mats, TEX, vernice, .16)
    vetri = campioni(finestrini, mats, TEX, vernice, .2)[0]
    w = base["misure"][0]*.34
    X, Z = np.meshgrid(np.arange(-w, w, .2), np.arange(min(zs)-R, max(zs)+R, .2))
    fondo = np.stack([X.ravel(), np.full(X.size, R*.62), Z.ravel()], 1)     # chiude sotto
    q = [np.array([x, R*.62, z]) for x, z in ((-w, min(zs)-R), (w, min(zs)-R), (w, max(zs)+R), (-w, max(zs)+R))]
    lastra = np.array([[q[0], q[1], q[2]], [q[0], q[2], q[3]]])
    # i vetri fanno parte della pelle (chiusa): li apre dopo il disegno, a bordo netto
    Pv, Nv = campioni(base["vetri_mesh"], mats, TEX, vernice, .2)[:2]
    pelle = visti(fodera(np.vstack([P, Pv]), np.vstack([N, Nv]), fondo, esterno), lastra)
    viste = proiezioni(corpo, mats, TEX, vernice, base["misure"][1])
    ritagli = cuoci(pelle, P, N, C, V, 28, None, True, viste, base["vid"])
    import finestre
    ritagli += finestre.interni(base, base["vid"])
    pivot = R + 2
    img, parti = componi(ritagli, pivot, "Body")
    hex_ = "%02x%02x%02x" % tuple(int(v) for v in np.percentile(C[V], 60, axis=0))
    print("elementi carrozzeria", len(parti), "atlante", img.shape[0])

    ruota, TEXr = base["ruota_mesh"], base["TEXr"]
    c = ruota.V.mean(1)
    largo = float(np.abs(c[np.hypot(c[:, 1], c[:, 2]) > R*.8][:, 0]).max())
    cerchione = ruota.parte(np.hypot(c[:, 1], c[:, 2]) < R*.72)
    P, N, C, V = campioni(cerchione, mats, TEXr, ([], False), .12)
    pr = cuoci(semplifica(cerchione, cerchio, .25, .8), P, N, C, V, 8) + gomma(R, largo)
    rimg, rparti = componi(pr, 0.0, "Wheel")
    print("elementi ruota", len(rparti), "atlante", rimg.shape[0])
    base.update(corpo=(img, parti, hex_), ruota=(rimg, rparti), pivot=pivot)
    return base
