package me.adryh.banca;

import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.plugin.Plugin;

import java.io.File;
import java.io.IOException;
import java.util.UUID;
import java.util.concurrent.ThreadLocalRandom;

/** Chi ha una carta: PIN, serie (le carte vecchie smettono di funzionare), numero e blocco. */
final class Carte {
    private final Plugin plugin;
    private final File file;
    private final YamlConfiguration dati;

    Carte(Plugin plugin) {
        this.plugin = plugin;
        plugin.getDataFolder().mkdirs();
        file = new File(plugin.getDataFolder(), "carte.yml");
        dati = YamlConfiguration.loadConfiguration(file);
    }

    boolean esiste(UUID chi) {
        return dati.isConfigurationSection(chi.toString());
    }

    /** Nuova carta con PIN a caso: quella di prima non vale piu'. */
    String tipo(UUID chi) {
        return dati.getString(chi + ".tipo", "base");
    }

    void nuova(UUID chi, String tipo) {
        ThreadLocalRandom caso = ThreadLocalRandom.current();
        String k = chi.toString();
        dati.set(k + ".serie", serie(chi) + 1);
        dati.set(k + ".pin", String.format("%04d", caso.nextInt(10000)));
        dati.set(k + ".numero", String.format("5200 %04d %04d %04d", caso.nextInt(10000), caso.nextInt(10000), caso.nextInt(10000)));
        dati.set(k + ".bloccata", false);
        dati.set(k + ".tipo", tipo);
        salva();
    }

    int serie(UUID chi) {
        return dati.getInt(chi + ".serie");
    }

    String pin(UUID chi) {
        return dati.getString(chi + ".pin", "");
    }

    String numero(UUID chi) {
        return dati.getString(chi + ".numero", "");
    }

    boolean bloccata(UUID chi) {
        return dati.getBoolean(chi + ".bloccata");
    }

    void pin(UUID chi, String nuovo) {
        dati.set(chi + ".pin", nuovo);
        salva();
    }

    void blocca(UUID chi) {
        dati.set(chi + ".bloccata", true);
        salva();
    }

    private void salva() {
        try {
            dati.save(file);
        } catch (IOException e) {
            plugin.getLogger().warning("Salvataggio carte fallito: " + e.getMessage());
        }
    }
}
