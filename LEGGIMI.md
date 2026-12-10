# Veicoli - plugin Paper 1.21.11 (@Adryh01)

## Compilare
Serve JDK 21 e Maven: `mvn -f plugin/pom.xml package` (il jar finisce in `plugin/target/`).
Su GitHub la Action `build` compila a ogni push: scheda **Actions** > ultima build > **Artifacts** > `Veicoli`.
Al primo ingresso il plugin manda il resource pack preso da questo repository (deve restare pubblico).

## Installare
1. Metti `Veicoli-1.0.0.jar` in `plugins/`.
2. Resource pack `Veicoli-ResourcePack.zip`: o lo metti in `resourcepacks/` sul client,
   o lo carichi su un link diretto e scrivi `resource-pack.url` in `plugins/Veicoli/config.yml`
   (`sha1` va aggiornato se rigeneri il pack). Si aggiunge al pack del server, non lo sostituisce.

## Comandi
- `/veicolo lista`
- `/veicolo spawn <tipo>` (staff)
- `/veicolo dai <player> <tipo>` (staff, da' le chiavi)
- `/veicolo rimuovi` (staff, il piu' vicino)

## Guida
Click destro per salire, W/S accelera e frena/retro, A/D sterza, SPAZIO freno a mano (sgommata;
da fermo con W fa il burnout), SHIFT scendi. Shift + click sinistro ritira il veicolo.

Se in gioco le auto risultano girate al contrario, segnalalo: e' una riga in `Veicolo.aggiornaModelli`.

## Limiti di questa versione
Solo il posto guida (niente passeggeri), niente benzina o danni.
I modelli si modificano in `tools/modelli.py` (python3 + Pillow + numpy; il catalogo è lì, la geometria in `auto.py`, `moto.py` e `musi.py`, le livree in `livree.py`), che rigenera pack e `veicoli.yml`.

## Veicoli (40)

### Sportivi

| id | nome | km/h | 0-100 (s) |
|---|---|---|---|
| `rs3` | Audi RS3 | 188 | 3.8 |
| `rs6` | Audi RS6 Avant | 195 | 3.6 |
| `m4` | BMW M4 Competition | 194 | 3.9 |
| `m2` | BMW M2 | 184 | 4.1 |
| `m5` | BMW M5 | 197 | 3.4 |
| `a45` | Mercedes A45 AMG | 185 | 3.9 |
| `mustang` | Ford Mustang GT | 182 | 4.5 |
| `skyline` | Nissan Skyline R34 | 190 | 4.9 |

### Lusso

| id | nome | km/h | 0-100 (s) |
|---|---|---|---|
| `urus` | Lamborghini Urus | 192 | 3.6 |
| `huracan` | Lamborghini Huracan | 200 | 2.9 |
| `f8` | Ferrari F8 Tributo | 200 | 2.8 |
| `pista` | Ferrari 488 Pista | 200 | 2.7 |
| `mclaren` | McLaren 720S | 200 | 2.6 |
| `bugatti` | Bugatti Chiron | 200 | 2.3 |
| `classeg` | Mercedes Classe G | 158 | 5.6 |
| `maybach` | Mercedes Maybach S | 178 | 4.8 |
| `rollsroyce` | Rolls-Royce Phantom | 168 | 5.3 |

### Comuni

| id | nome | km/h | 0-100 (s) |
|---|---|---|---|
| `classea` | Mercedes Classe A | 152 | 8.2 |
| `ford` | Ford F-150 Raptor | 148 | 6.0 |
| `ram` | Dodge RAM 1500 | 145 | 6.7 |
| `classev` | Mercedes Classe V | 165 | 8.8 |
| `panda` | Fiat Panda | 155 | 12.0 |

### Polizia

| id | nome | km/h | 0-100 (s) |
|---|---|---|---|
| `polizia_alfa` | Polizia Alfa Giulia | 198 | 4.8 |
| `polizia_panda` | Polizia Fiat Panda | 138 | 11.0 |
| `polizia_jeep` | Polizia Jeep Renegade | 165 | 8.4 |

### Carabinieri

| id | nome | km/h | 0-100 (s) |
|---|---|---|---|
| `carabinieri_alfa` | Carabinieri Alfa Giulia | 198 | 4.8 |
| `carabinieri_panda` | Carabinieri Fiat Panda | 138 | 11.0 |
| `carabinieri_jeep` | Carabinieri Jeep Renegade | 165 | 8.4 |

### Finanza

| id | nome | km/h | 0-100 (s) |
|---|---|---|---|
| `finanza_alfa` | Finanza Alfa Giulia | 198 | 4.8 |
| `finanza_panda` | Finanza Fiat Panda | 138 | 11.0 |
| `finanza_jeep` | Finanza Jeep Renegade | 165 | 8.4 |

### Lavoro

| id | nome | km/h | 0-100 (s) |
|---|---|---|---|
| `sprinter` | Mercedes Sprinter | 130 | 12.5 |

### Militari

| id | nome | km/h | 0-100 (s) |
|---|---|---|---|
| `militare_jeep` | Jeep Wrangler Esercito | 135 | 8.5 |
| `militare_defender` | Land Rover Defender Esercito | 125 | 10.5 |

### Soccorso

| id | nome | km/h | 0-100 (s) |
|---|---|---|---|
| `ambulanza` | Ambulanza Fiat Ducato | 140 | 11.5 |
| `automedica` | Auto medica Volvo V90 | 188 | 6.2 |

### Moto

| id | nome | km/h | 0-100 (s) |
|---|---|---|---|
| `ktm125` | KTM 125 | 115 | 6.0 |
| `yz125` | Yamaha YZ 125 | 122 | 5.2 |
| `crf450` | Honda CRF 450 | 142 | 3.8 |
| `ktm690` | KTM 690 SMC | 176 | 3.6 |

Velocita' (massimo 200 km/h) e scatto si cambiano in `plugins/Veicoli/config.yml`, sezione `prestazioni`.

## Sirene
Polizia, Carabinieri, Finanza, ambulanza e automedica: mentre guidi premi **CTRL** (il tasto corsa) o `/veicolo sirena`.
Il suono e i lampeggianti hanno bisogno del resource pack.

I file `.bbmodel` per Blockbench sono in `blockbench/`. Ogni auto ha circa 800 elementi: prova le prestazioni con molte auto vicine.

## Posti passeggeri

La Classe V ha 6 posti veri (guidatore + 5). Chi ha le chiavi sale al volante cliccando il van; gli altri cliccando salgono come passeggeri. SHIFT per scendere.

## Colori (meccanico)

`/veicolo colore` vicino al veicolo (o seduto sopra) apre il menu con 10 colori: quello di fabbrica più 9.
Serve il permesso `veicoli.meccanico` (di base solo op). Con LuckPerms: `/lp group meccanico permission set veicoli.meccanico true`.
La lista si cambia in `config.yml` (`colori`, o `colori-veicolo.<id>` per un singolo mezzo).
Il colore resta salvato anche quando il veicolo viene ritirato nelle chiavi.
Le livree di Polizia, Carabinieri, Finanza, Esercito e soccorso non si verniciano.

## Suoni

Ogni veicolo ha un suo motore (le auto delle forze dell'ordine condividono quello del modello): 8 livelli
di giri dal minimo al tiro pieno, che salgono e scendono gradualmente col gas, più passaggio vicino e sgommata.
Sono suoni sintetizzati sul tipo di motore reale (cilindri, turbo, diesel, due tempi), non registrazioni.
Stanno nel resource pack: dopo l'aggiornamento va ricaricato. Anteprima: `anteprime/suoni_veicoli.mp4`.

## Guida

Gas e freno sono graduali, lo sterzo si gira progressivamente, le gomme hanno un limite (in curva veloce
l'auto allarga), rilasciando il gas scorre e per la retromarcia bisogna prima fermarsi un attimo.

## HUD, marce, guasti e benzina

HUD in basso a destra nello stile di Scirocca Medievale (km/h, marcia, motore, benzina, spie). Serve il resource
pack: usa i font `veicoli:hud_0..3` e sostituisce lo shader del testo `rendertype_text` (1.21.11). Lo shader
contiene anche i rami della HUD di Scirocca Medievale: con entrambi i pack, quello dei veicoli va sopra.
`/veicolo hud` passa alla riga di testo semplice.

Le marce seguono la velocità (massimo 6; Panda e CRF 450 ne hanno 5), una alla volta e per almeno 1,5 secondi.
Gli urti danneggiano il motore (sotto il 50% perde potenza, a 0 si ferma) e la benzina si consuma.
Il meccanico usa `/veicolo ripara` e `/veicolo benzina` (permesso `veicoli.meccanico`).
In `config.yml`: `hud`, `volume-motori`, `danni`, `carburante`, `consumo`.
