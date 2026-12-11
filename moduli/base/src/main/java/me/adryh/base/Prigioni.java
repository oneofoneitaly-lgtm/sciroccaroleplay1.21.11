package me.adryh.base;

import org.bukkit.entity.Player;

import java.util.UUID;

/** Il plugin Carceri si registra come servizio con questa interfaccia. */
public interface Prigioni {
    /** Mette il giocatore in una cella a caso (se e' gia' dentro cambia la pena). False se non ci sono celle. */
    boolean arresta(String chiArresta, Player preso, int minuti, String motivo);

    boolean detenuto(UUID chi);

    void scarcera(Player p);
}
