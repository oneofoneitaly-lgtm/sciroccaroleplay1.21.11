package me.adryh.base;

import java.util.UUID;

/** Chi sta facendo il tutorial dell'aeroporto (lo fornisce SciroccaTutorial). */
public interface Percorso {
    boolean attivo(UUID chi);

    static boolean in(UUID chi) {
        Percorso p = BasePlugin.get().getServer().getServicesManager().load(Percorso.class);
        return p != null && p.attivo(chi);
    }
}
