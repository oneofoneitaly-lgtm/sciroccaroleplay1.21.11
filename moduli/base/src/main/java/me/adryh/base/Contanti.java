package me.adryh.base;

import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.plugin.Plugin;

import java.io.File;
import java.io.IOException;
import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

/** Soldi in tasca, separati dal conto in banca (al centesimo). */
public final class Contanti {
    private final Plugin plugin;
    private final File file;
    private final Map<UUID, Long> centesimi = new HashMap<>();

    Contanti(Plugin plugin) {
        this.plugin = plugin;
        file = new File(plugin.getDataFolder(), "contanti.yml");
        YamlConfiguration y = YamlConfiguration.loadConfiguration(file);
        for (String k : y.getKeys(false)) centesimi.put(UUID.fromString(k), y.getLong(k));
    }

    public double saldo(UUID chi) {
        return centesimi.getOrDefault(chi, 0L) / 100.0;
    }

    public void aggiungi(UUID chi, double euro) {
        if (euro <= 0) return;
        centesimi.merge(chi, Math.round(euro * 100), Long::sum);
        salva();
    }

    /** false (e nessun addebito) se in tasca non ce ne sono abbastanza. */
    public boolean togli(UUID chi, double euro) {
        long serve = Math.round(euro * 100), ha = centesimi.getOrDefault(chi, 0L);
        if (serve <= 0 || ha < serve) return false;
        centesimi.put(chi, ha - serve);
        salva();
        return true;
    }

    private void salva() {
        YamlConfiguration y = new YamlConfiguration();
        centesimi.forEach((k, v) -> y.set(k.toString(), v));
        try {
            y.save(file);
        } catch (IOException e) {
            plugin.getLogger().warning("Salvataggio contanti fallito: " + e.getMessage());
        }
    }
}
