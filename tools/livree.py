"""Livree: Polizia, Carabinieri, Finanza, Esercito, soccorso. Scritte con un font a pixel."""
import math
from motore import col, rgb

FONT = {   # 3x5
 "A": "010101111101101", "B": "110101110101110", "C": "011100100100011", "D": "110101101101110", "E": "111100110100111",
 "F": "111100110100100", "G": "011100101101011", "I": "111010010010111", "L": "100100100100111", "M": "101111111101101",
 "N": "10011101101110011001", "O": "010101101101010", "P": "110101110100100", "R": "110101110110101", "S": "011100010001110",
 "T": "111010010010010", "U": "101101101101111", "Z": "111001010100111", "1": "010110010010111", "8": "111101111101111",
 "2": "111001111100111", "3": "111001111001111", "7": "111001001010010",
 " ": "000000000000000", "-": "000000111000000",
}


def testo(scritta, x, y, cella, alta=None):
    """True se (x,y) cade su un pixel della scritta centrata in 0,0."""
    n = larghezza(scritta)
    cx = int(math.floor(x/cella + n/2)); cy = int(math.floor(2.5 - y/(alta or cella)))
    if not (0 <= cx < n and 0 <= cy < 5): return False
    for ch in scritta:
        w = len(FONT[ch])//5
        if cx < w: return FONT[ch][cy*w + cx] == "1"
        cx -= w + 1
        if cx < 0: return False
    return False


def larghezza(scritta):
    return sum(len(FONT[c])//5 + 1 for c in scritta) - 1


FORZE = {
    "polizia":     dict(testo="POLIZIA", scritta="ffffff", fascia="f2f2f0", filo=None),
    "carabinieri": dict(testo="CARABINIERI", scritta="ffffff", fascia="c8141a", filo=None),
    "finanza":     dict(testo="FINANZA", scritta="12141a", fascia="f2c500", filo="1e7a3c"),
    "esercito":    dict(testo="ESERCITO", scritta="e8e8e6", fascia=None, filo=None),
    "ambulanza":   dict(testo="AMBULANZA", scritta="c8141a", fascia="f07a12", filo="c8141a"),
    "automedica":  dict(testo="AUTOMEDICA", scritta="c8141a", fascia="c8141a", filo="f2c500"),
}


NUMERI = dict(carabinieri="112", polizia="113", finanza="117")


def _quote(car):
    """altezza della scritta e della fascia sul fianco."""
    s = car.s
    yl = car.yb; sy = car.hood[-1][1] - s.get("drop", 3.0)
    ty = s.get("ytesto", yl + (sy-yl)*.68)
    return yl, sy, ty


def _lato(car, p, F, cella, alta, tf, ty):
    s = car.s; u, y, f = p
    x = (f - tf) if u > 0 else (tf - f)
    if testo(F["testo"], x, y-ty, cella, alta): return rgb(F["scritta"])
    return None


def livrea_lato(car, p, side, deck):
    s = car.s; F = FORZE[s["forza"]]
    u, y, f = p; a = abs(u)
    if not side:
        return None
    yl, sy, ty = _quote(car)
    libero = car.fa - car.ra - 2*car.R - 4.4             # spazio fra i passaruota
    cella = s.get("cella", max(.55, min(.95, libero/larghezza(F["testo"]))))
    alta = max(cella, .78)
    tf = s.get("xtesto", (car.fa + car.ra)/2)
    c = _lato(car, p, F, cella, alta, tf, ty)
    if c is not None: return c
    fy = ty - alta*2.5 - 1.1
    if F["fascia"]:
        if fy-1.9 <= y < fy: return rgb(F["fascia"])
        if F["filo"] and fy-2.8 <= y < fy-1.9: return rgb(F["filo"])
        if s["forza"] == "ambulanza" and y < fy-1.9 and (int((f + y*(1 if u > 0 else -1))//3) % 2 == 0) and y > yl+1.4 and f < car.ra:
            return rgb("c8141a")
    return None


def livrea_vano(car, p):
    """fiancata alta chiusa di furgoni e ambulanze."""
    s = car.s; u, y, f = p; F = FORZE[s["forza"]]
    cut = s["solid"]; back = car.rwb
    mid = (cut + back)/2
    belt = car.hood[-1][1]
    base = col(s["color"])
    if s["forza"] == "ambulanza":
        x = (f - mid) if u > 0 else (mid - f)
        yy = y - (belt + 8.5)
        # stella della vita
        r = math.hypot(x, yy)
        if r < 4.6:
            for k in range(3):
                a = k*math.pi/3 + math.pi/2
                along = x*math.cos(a) + yy*math.sin(a); across = -x*math.sin(a) + yy*math.cos(a)
                if abs(along) < 4.4 and abs(across) < 1.25:
                    return rgb("ffffff") if abs(across) < .35 and abs(along) < 3.2 else rgb("1750b0")
        if testo("118", x - 9.5 if u > 0 else x + 9.5, yy, .9): return rgb("c8141a")
        if belt+1.6 <= y < belt+3.4: return rgb("f07a12")
        if belt+.6 <= y < belt+1.6: return rgb("c8141a")
    return base


def livrea_coda(car, p):
    s = car.s; F = FORZE[s["forza"]]
    u, y, f = p
    yl = car.low(car.end); sy = car.tail[0][1] - s.get("drop", 3.0)
    scritta = F["testo"]; cella = min(.95, 23.0/(larghezza(scritta)+1))
    if cella < .75 and s["forza"] in NUMERI: scritta, cella = NUMERI[s["forza"]], .95   # in coda: il numero di emergenza
    if not s.get("spare") and testo(scritta, u, y - s.get("ycoda", yl+(sy-yl)*.72), cella): return rgb(F["scritta"])
    if F["fascia"] and s["forza"] in ("ambulanza", "automedica") and yl+4 < y < yl+7 and int((abs(u)+y)//2.6) % 2 == 0:
        return rgb(F["fascia"])
    return None


def camo(p, colori):
    u, y, f = p
    # macchie larghe e morbide, a blocchetti di 1 px
    x, yy, z = math.floor(u), math.floor(y), math.floor(f)
    v = math.sin(z*.23 + yy*.11) + math.sin(yy*.31 - x*.17 + 2.0) + math.sin((x+z)*.19 + 4.0)
    return rgb(colori[0] if v < -.5 else colori[1] if v < .8 else colori[2])
