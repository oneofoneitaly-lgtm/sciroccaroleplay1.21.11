package me.adryh.base;

import org.bukkit.entity.Player;

/** La registrazione dei documenti (la fornisce SciroccaDocumenti). */
public interface Registro {
    boolean registrato(java.util.UUID chi);

    /** Apre le domande nell'incudine. */
    void apri(Player p);

    /** Vero se la domanda e' aperta adesso. */
    boolean aperta(Player p);

    /** Mette in inventario carta d'identita', passaporto e visto. */
    void consegnaTutto(Player p);
}
