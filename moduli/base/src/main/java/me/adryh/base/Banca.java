package me.adryh.base;

import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.plugin.Plugin;

import java.io.File;
import java.io.IOException;
import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

/** Conto in banca di ogni giocatore, in euro (al centesimo). */
public final class Banca {
    private final Plugin plugin;
    private final File file;
    private final Map<UUID, Long> centesimi = new HashMap<>();

    Banca(Plugin plugin) {
        this.plugin = plugin;
        file = new File(plugin.getDataFolder(), "conti.yml");
        YamlConfiguration y = YamlConfiguration.loadConfiguration(file);
        for (String k : y.getKeys(false)) centesimi.put(UUID.fromString(k), y.getLong(k));
    }

    public double saldo(UUID chi) {
        return centesimi.getOrDefault(chi, iniziale()) / 100.0;
    }

    private long iniziale() {
        return Math.round(plugin.getConfig().getDouble("saldo-iniziale", 5000) * 100);
    }

    public void versa(UUID chi, double euro) {
        if (euro <= 0) return;
        centesimi.put(chi, centesimi.getOrDefault(chi, iniziale()) + Math.round(euro * 100));
        salva();
    }

    /** false (e nessun addebito) se i soldi non bastano. */
    public boolean preleva(UUID chi, double euro) {
        long serve = Math.round(euro * 100), ha = centesimi.getOrDefault(chi, iniziale());
        if (serve < 0 || ha < serve) return false;
        centesimi.put(chi, ha - serve);
        salva();
        return true;
    }

    void salva() {
        YamlConfiguration y = new YamlConfiguration();
        centesimi.forEach((k, v) -> y.set(k.toString(), v));
        try {
            y.save(file);
        } catch (IOException e) {
            plugin.getLogger().warning("Salvataggio conti fallito: " + e.getMessage());
        }
    }
}
