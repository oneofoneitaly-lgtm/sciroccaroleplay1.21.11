package me.adryh.documenti;

import org.bukkit.configuration.file.YamlConfiguration;

import java.io.File;
import java.io.IOException;
import java.util.HashMap;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

/** documenti.yml: anagrafiche ed espulsioni. */
final class Archivio {
    private final File file;
    private final Map<UUID, Persona> persone = new HashMap<>();
    /** Letto anche dal thread del login. */
    final Map<UUID, Long> espulsi = new ConcurrentHashMap<>();

    Archivio(File file) {
        this.file = file;
        YamlConfiguration y = YamlConfiguration.loadConfiguration(file);
        var s = y.getConfigurationSection("persone");
        if (s != null) {
            for (String k : s.getKeys(false)) {
                Persona p = new Persona();
                p.nome = s.getString(k + ".nome");
                p.cognome = s.getString(k + ".cognome");
                p.sesso = s.getString(k + ".sesso");
                p.anni = s.getInt(k + ".anni");
                p.altezza = s.getInt(k + ".altezza");
                for (Documento d : Documento.values()) p.scadenza(d, s.getLong(k + "." + d.modello));
                persone.put(UUID.fromString(k), p);
            }
        }
        var e = y.getConfigurationSection("espulsi");
        if (e != null) for (String k : e.getKeys(false)) espulsi.put(UUID.fromString(k), e.getLong(k));
    }

    Persona di(UUID chi) {
        return persone.get(chi);
    }

    void metti(UUID chi, Persona p) {
        persone.put(chi, p);
        salva();
    }

    void togli(UUID chi) {
        persone.remove(chi);
        espulsi.remove(chi);
        salva();
    }

    void salva() {
        YamlConfiguration y = new YamlConfiguration();
        persone.forEach((id, p) -> {
            String k = "persone." + id;
            y.set(k + ".nome", p.nome);
            y.set(k + ".cognome", p.cognome);
            y.set(k + ".sesso", p.sesso);
            y.set(k + ".anni", p.anni);
            y.set(k + ".altezza", p.altezza);
            for (Documento d : Documento.values()) y.set(k + "." + d.modello, p.scadenza(d));
        });
        long ora = System.currentTimeMillis();
        espulsi.values().removeIf(fino -> fino < ora);
        espulsi.forEach((id, fino) -> y.set("espulsi." + id, fino));
        try {
            y.save(file);
        } catch (IOException e) {
            throw new IllegalStateException("documenti.yml non scrivibile", e);
        }
    }
}
