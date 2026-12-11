package me.adryh.base;

import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.entity.Player;
import org.bukkit.plugin.Plugin;
import org.bukkit.scheduler.BukkitRunnable;

import java.util.HashSet;
import java.util.Set;
import java.util.UUID;
import java.util.function.BooleanSupplier;

/** Un'azione che richiede qualche secondo, con la barra sopra la hotbar. */
public final class Azioni {
    private static final Set<UUID> OCCUPATI = new HashSet<>();

    private Azioni() {}

    /** Finisce solo se la condizione resta vera per tutto il tempo. */
    public static void lavora(Plugin plugin, Player p, String cosa, int secondi, BooleanSupplier valido, Runnable fine) {
        if (!OCCUPATI.add(p.getUniqueId())) return;
        new BukkitRunnable() {
            int passo;

            @Override
            public void run() {
                if (!p.isOnline() || !valido.getAsBoolean()) {
                    p.sendActionBar(Testo.t("interrotto", Testo.ROSSO));
                } else if (passo < secondi * 4) {
                    int pieni = ++passo * 20 / (secondi * 4);
                    p.sendActionBar(Testo.t(cosa + " ", NamedTextColor.WHITE).append(Testo.n("▮".repeat(pieni), Testo.VERDE))
                            .append(Testo.n("▮".repeat(20 - pieni), NamedTextColor.DARK_GRAY)));
                    return;
                } else {
                    fine.run();
                }
                OCCUPATI.remove(p.getUniqueId());
                cancel();
            }

            @Override
            public synchronized void cancel() {
                OCCUPATI.remove(p.getUniqueId());
                super.cancel();
            }
        }.runTaskTimer(plugin, 0L, 5L);
    }
}
