package me.adryh.base;

import java.util.UUID;

/** Chi gestisce i lavori (il plugin Lavori) si registra come servizio con questa interfaccia. */
public interface Occupazioni {
    /** id del lavoro, "cittadino" se non ne ha altri. */
    String lavoro(UUID chi);

    boolean inServizio(UUID chi);

    /** Nome da mostrare, es. "Guardia di Finanza". */
    String nome(String lavoro);
}
