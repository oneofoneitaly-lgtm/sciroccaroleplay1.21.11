package me.adryh.tutorial;

import org.bukkit.Bukkit;
import org.bukkit.Location;
import org.bukkit.World;
import org.bukkit.configuration.file.YamlConfiguration;

import java.io.File;
import java.io.IOException;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.Set;

/** Posizioni messe in game dallo staff, salvate in tutorial.yml. */
final class Dati {
    private final File file;
    private final YamlConfiguration y;

    Dati(File file) {
        this.file = file;
        this.y = YamlConfiguration.loadConfiguration(file);
    }

    boolean attivo() {
        return y.getBoolean("attivo");
    }

    void attivo(boolean v) {
        y.set("attivo", v);
        salva();
    }

    Location punto(String chiave) {
        return leggi(y.getString(chiave));
    }

    void punto(String chiave, Location l) {
        y.set(chiave, l == null ? null : scrivi(l));
        salva();
    }

    Set<String> npc() {
        var s = y.getConfigurationSection("npc");
        return s == null ? Set.of() : s.getKeys(false);
    }

    List<Location> frecce(Tappa t) {
        List<Location> out = new ArrayList<>();
        for (String s : y.getStringList("frecce." + t.id())) {
            Location l = leggi(s);
            if (l != null) out.add(l);
        }
        return out;
    }

    void frecce(Tappa t, List<Location> elenco) {
        y.set("frecce." + t.id(), elenco.stream().map(Dati::scrivi).toList());
        salva();
    }

    private static String scrivi(Location l) {
        return String.format(Locale.ROOT, "%s;%.2f;%.2f;%.2f;%.1f", l.getWorld().getName(), l.getX(), l.getY(), l.getZ(), l.getYaw());
    }

    private static Location leggi(String s) {
        if (s == null) return null;
        String[] p = s.split(";");
        World w = Bukkit.getWorld(p[0]);
        return w == null ? null : new Location(w, Double.parseDouble(p[1]), Double.parseDouble(p[2]),
                Double.parseDouble(p[3]), Float.parseFloat(p[4]), 0);
    }

    private void salva() {
        try {
            y.save(file);
        } catch (IOException e) {
            Bukkit.getLogger().warning("tutorial.yml non salvato: " + e.getMessage());
        }
    }
}
