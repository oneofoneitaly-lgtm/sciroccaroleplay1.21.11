"""Un solo resource pack con tutto (nostro + extra: veicoli, City Pack, armi) - @Adryh01

Il risultato contiene modelli di pacchetti di terze parti: NON va nel repository pubblico.
    python3 tools/unisci.py   -> Scirocca-ResourcePack-COMPLETO.zip e il suo sha1
"""
import hashlib
import os
import zipfile

from motore import ROOT

USCITA = os.path.join(ROOT, "Scirocca-ResourcePack-COMPLETO.zip")


def genera():
    visti = {}
    for cartella in ("resourcepack", "extra_pack"):           # il nostro vince: pack.mcmeta e' il suo
        base = os.path.join(ROOT, cartella)
        for d, _, fs in os.walk(base):
            for f in fs:
                p = os.path.join(d, f)
                nome = os.path.relpath(p, base).replace(os.sep, "/")
                if nome not in visti:
                    visti[nome] = p
                elif nome != "pack.mcmeta" and open(p, "rb").read() != open(visti[nome], "rb").read():
                    raise SystemExit("due file diversi con lo stesso nome: " + nome)
    with zipfile.ZipFile(USCITA, "w", zipfile.ZIP_DEFLATED) as z:
        for nome in sorted(visti):
            z.write(visti[nome], nome)
    return hashlib.sha1(open(USCITA, "rb").read()).hexdigest()


if __name__ == "__main__":
    print(genera())
