package me.adryh.base;

import org.bukkit.entity.Player;

import java.util.EnumMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

/**
 * Riquadri della HUD usati dagli altri plugin: ognuno ha il suo angolo di schermo, cosi' non si coprono.
 * Li disegna {@code Interfaccia} dentro la boss bar principale e lo shader del pack li sposta.
 */
public final class Riquadri {
    /** Dove compare il riquadro. */
    public enum Posto { SINISTRA, ALTO_DESTRA, ALTO_SINISTRA, DESTRA, BASSO_SINISTRA, CENTRO }

    /** L'ordine segue le icone di tools/interfaccia.py, dopo quella del lavoro. */
    public enum Icona { FUOCO, PESCE, PACCO, SACCO, BANDIERA, VOTO, PATENTE, AUTOVELOX, GANCIO, ZAINO, ZAMPA, CASA, CUORE }

    public enum Tinta { BIANCO, GRIGIO, VERDE, ROSSO, ARANCIO, GIALLO, AZZURRO }

    public record Riga(Icona icona, String testo, Tinta tinta) {}

    record Voce(List<Riga> righe, long scade) {}

    private static final Map<UUID, Map<Posto, Voce>> VOCI = new ConcurrentHashMap<>();

    private Riquadri() {}

    public static Riga riga(Icona icona, String testo, Tinta tinta) {
        return new Riga(icona, testo, tinta);
    }

    /** Mostra (o aggiorna) il riquadro per un po': chi lo vuole fisso lo rimanda di continuo. */
    public static void mostra(Player p, Posto posto, long millis, Riga... righe) {
        Voce nuova = new Voce(List.of(righe), System.currentTimeMillis() + millis);
        Voce prima = VOCI.computeIfAbsent(p.getUniqueId(), k -> new ConcurrentHashMap<>()).put(posto, nuova);
        if (prima == null || !prima.righe().equals(nuova.righe())) BasePlugin.get().aggiornaHud(p);
    }

    public static void togli(Player p, Posto posto) {
        Map<Posto, Voce> m = VOCI.get(p.getUniqueId());
        if (m != null && m.remove(posto) != null) BasePlugin.get().aggiornaHud(p);
    }

    static Map<Posto, Voce> di(UUID chi) {
        Map<Posto, Voce> out = new EnumMap<>(Posto.class);
        Map<Posto, Voce> m = VOCI.get(chi);
        if (m == null) return out;
        long ora = System.currentTimeMillis();
        m.values().removeIf(v -> v.scade() < ora);
        out.putAll(m);
        return out;
    }

    static void dimentica(UUID chi) {
        VOCI.remove(chi);
    }
}
