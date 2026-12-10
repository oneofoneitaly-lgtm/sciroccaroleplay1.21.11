package me.adryh.base;

import java.util.LinkedHashMap;
import java.util.Map;
import java.util.UUID;

/** Una richiesta di pagamento da un venditore (o dallo Stato) a un cliente. */
public final class Fattura {
    public final String id;
    /** Chi la gestisce quando viene pagata: "veicolo", "officina", "listino", "multa". */
    public final String tipo;
    public final UUID venditore, cliente;
    public final String voce;
    public final double importo;
    public final long creata;
    /** Dati in piu' per chi la gestisce (per esempio il modello del veicolo). */
    public final Map<String, String> dati;

    Fattura(String id, String tipo, UUID venditore, UUID cliente, String voce, double importo, long creata,
            Map<String, String> dati) {
        this.id = id;
        this.tipo = tipo;
        this.venditore = venditore;
        this.cliente = cliente;
        this.voce = voce;
        this.importo = importo;
        this.creata = creata;
        this.dati = new LinkedHashMap<>(dati);
    }
}
