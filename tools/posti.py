"""Posti per i passeggeri dove il mezzo ha i sedili - @Adryh01

`python3 tools/posti.py` aggiorna veicoli.yml ed extra.yml (lo richiamano anche i generatori)."""
import os
import re

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# distanza dei sedili dietro da quelli davanti, in blocchi (auto a 4-5 posti)
DIETRO = {"alfa": .85, "panda": .8, "jeep": .95, "militare_jeep": .95, "militare_defender": 1.0}
# mezzi dei pacchetti: id -> [(verso destra, avanti)] rispetto a chi guida (in blocchi)
AGGIUNTI = {
    "scooter": [(0, -.55)], "s_chopper": [(0, -.5)], "s_moto_consegne": [(0, -.5)], "s_scooter": [(0, -.5)],
    "s_quad": [(0, -.55)], "k_motosport": [(0, -.5)], "k_quadbike": [(0, -.5)], "k_golf_cart": [(1, 0)],
    "k_police_car": [(0, -1.1), (1, -1.1)], "k_ambulance": [(0, -1.3), (1, -1.3)],
    "s_ambulanza": [(0, -1.3), (1, -1.3)],
}


def dietro(vid):
    if vid in DIETRO:
        return DIETRO[vid]
    forze = vid.split("_")[0] in ("polizia", "carabinieri", "finanza")
    return DIETRO[vid.split("_")[1]] if forze else None


def posti(vid, v):
    """-> lista [u, y, f] dei passeggeri di un veicolo (quelli che ha gia' piu' quelli mancanti)."""
    u, y, f = v["sedile"]
    gia = v.get("passeggeri") or []
    if dietro(vid):
        d = dietro(vid)
        nuovi = [[-u, y, f], [u, y, f - d], [-u, y, f - d]]
        if vid == "militare_defender":                    # due panche anche nel cassone
            nuovi += [[u, y, f - 2 * d], [-u, y, f - 2 * d]]
    else:
        # "verso destra" 1 = il sedile accanto (specchiato rispetto a chi guida)
        larghezza = abs(2 * u) or .7
        nuovi = [[u + dx * larghezza, y, f + df] for dx, df in AGGIUNTI.get(vid, [])]
    for p in nuovi:
        if all(abs(p[0] - q[0]) + abs(p[2] - q[2]) > .25 for q in gia):
            gia = gia + [[round(float(c), 4) for c in p]]
    return gia


def applica(percorso):
    """riscrive solo le righe dei passeggeri, lasciando il resto del file com'e'."""
    testo = open(percorso, encoding="utf-8").read()
    dati = yaml.safe_load(testo)["veicoli"]
    blocchi = re.split(r"(?m)^(?=  \w+:\s*$)", testo)
    for i, b in enumerate(blocchi):
        m = re.match(r"  (\w+):", b)
        if not m or m.group(1) not in dati:
            continue
        nuovi = posti(m.group(1), dati[m.group(1)])
        if not nuovi:
            continue
        senza = re.sub(r"(?m)^    passeggeri:.*\n(?:    [- ] ?.*\n|    - .*\n)*", "", b.rstrip("\n") + "\n")
        blocchi[i] = senza + "    passeggeri:\n" + "".join(f"    - [{p[0]}, {p[1]}, {p[2]}]\n" for p in nuovi)
    open(percorso, "w", encoding="utf-8").write("".join(blocchi))
    return {k: len(v.get("passeggeri") or []) for k, v in yaml.safe_load(open(percorso))["veicoli"].items()}


if __name__ == "__main__":
    for nome in ("veicoli", "extra"):
        print(applica(f"{ROOT}/plugin/src/main/resources/{nome}.yml"))
