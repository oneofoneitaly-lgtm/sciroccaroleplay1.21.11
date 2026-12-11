package me.adryh.base;

import org.bukkit.entity.Player;

import java.util.Set;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

/** Chi in questo momento non puo' usare niente (ammanettato o taserato). Lo aggiorna il plugin Forze. */
public final class Stati {
    private static final Set<UUID> LEGATI = ConcurrentHashMap.newKeySet();

    private Stati() {}

    public static boolean legato(Player p) {
        return LEGATI.contains(p.getUniqueId());
    }

    public static void lega(UUID chi, boolean si) {
        if (si) LEGATI.add(chi);
        else LEGATI.remove(chi);
    }
}
