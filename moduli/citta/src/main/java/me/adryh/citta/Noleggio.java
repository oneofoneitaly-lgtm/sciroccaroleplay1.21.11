package me.adryh.citta;

import me.adryh.base.Testo;
import me.adryh.veicoli.Veicolo;
import org.bukkit.Bukkit;
import org.bukkit.Sound;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.Player;

import java.io.File;
import java.io.IOException;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

/** Noleggio scooter a tempo: il mezzo sparisce allo scadere. */
final class Noleggio {
    private final CittaPlugin plugin;
    private final File file;
    private final YamlConfiguration y;

    Noleggio(CittaPlugin plugin) {
        this.plugin = plugin;
        file = new File(plugin.getDataFolder(), "noleggi.yml");
        y = YamlConfiguration.loadConfiguration(file);
        plugin.getServer().getScheduler().runTaskTimer(plugin, this::controlla, 100L, 100L);
    }

    private void salva() {
        try {
            y.save(file);
        } catch (IOException e) {
            plugin.getLogger().warning("Salvataggio noleggi fallito: " + e.getMessage());
        }
    }

    /** Millisecondi che restano al noleggio di questa persona, 0 se non ne ha. */
    long resta(UUID chi) {
        for (String k : y.getKeys(false)) {
            if (chi.toString().equals(y.getString(k + ".chi"))) {
                return Math.max(0, y.getLong(k + ".scade") - System.currentTimeMillis());
            }
        }
        return 0;
    }

    void parla(Player p) {
        long ms = resta(p.getUniqueId());
        if (ms > 0) {
            plugin.tutorial.dialogo(p, "noleggiatore", List.of("Hai già un mezzo a noleggio!",
                    "Ti restano " + (ms / 60_000 + 1) + " minuti."), false, si -> {});
            return;
        }
        plugin.tutorial.dialogo(p, "noleggio", si -> {
            if (si) scegli(p);
            else plugin.tutorial.dialogo(p, "noleggio_no", x -> {});
        });
    }

    /** Scooter o bici, a prezzi diversi. */
    private void scegli(Player p) {
        me.adryh.base.Menu m = new me.adryh.base.Menu("negozio", "cosa noleggi?");
        List<Integer> posti = m.zona("elenco");
        String[][] mezzi = {{"scooter", "Scooter"}, {"s_bici", "Bicicletta"}};
        int n = 0;
        for (String[] x : mezzi) {
            if (plugin.veicoli.tipo(x[0]) == null) continue;
            double prezzo = prezzo(x[0]);
            m.metti(posti.get(1 + n * 2), me.adryh.base.Oggetti.icona("mini_" + x[0], Testo.n(x[1], net.kyori.adventure.text.format.NamedTextColor.WHITE),
                    Testo.n(Testo.euro(prezzo), Testo.ORO), Testo.t("clicca per noleggiare", Testo.VERDE)), c -> {
                p.closeInventory();
                noleggia(p, x[0]);
            });
            n++;
        }
        m.metti(m.casella("chiudi"), me.adryh.base.Oggetti.icona("btn_x", Testo.t("chiudi", Testo.ROSSO)), c -> p.closeInventory());
        m.apri(p);
    }

    private double prezzo(String tipo) {
        return plugin.getConfig().getDouble("noleggio.prezzo-" + tipo, tipo.equals("scooter") ? plugin.getConfig().getDouble("noleggio.prezzo", 25) : 10);
    }

    private void noleggia(Player p, String tipo) {
        if (resta(p.getUniqueId()) > 0) return;
        double prezzo = prezzo(tipo);
        long minuti = Math.max(1, plugin.getConfig().getLong("noleggio.minuti", 60));
        if (!plugin.soldi(p, prezzo)) return;
        Veicolo v = plugin.veicoli.immatricola(tipo, p.getUniqueId(), "Noleggio Scirocca", prezzo, "");
        if (v == null) {
            plugin.base.banca().versa(p.getUniqueId(), prezzo);
            p.sendMessage(Testo.msg("mezzo non disponibile: sei stato rimborsato", Testo.ROSSO));
            return;
        }
        y.set(v.id() + ".chi", p.getUniqueId().toString());
        y.set(v.id() + ".scade", System.currentTimeMillis() + minuti * 60_000);
        salva();
        plugin.base.fatture().scontrinoDiretto(p, "Noleggio Scirocca", plugin.veicoli.tipo(tipo).nome() + " per " + minuti + " minuti", prezzo,
                List.of("Targa " + v.targa()));
        boolean fuori = plugin.veicoli.piazza(v, p);
        p.sendMessage(Testo.msg(fuori ? "il tuo mezzo e' qui davanti: click destro per salire"
                : "non c'e' spazio: tiralo fuori con /garage", Testo.VERDE));
        p.playSound(p.getLocation(), Sound.ENTITY_PLAYER_LEVELUP, 0.7f, 1.5f);
    }

    private void controlla() {
        long ora = System.currentTimeMillis();
        for (String k : new ArrayList<>(y.getKeys(false))) {
            long manca = y.getLong(k + ".scade") - ora;
            Player p = Bukkit.getPlayer(UUID.fromString(y.getString(k + ".chi")));
            if (manca <= 0) {
                Veicolo v = plugin.veicoli.daId(UUID.fromString(k));
                if (v != null) plugin.veicoli.elimina(v);
                y.set(k, null);
                salva();
                if (p != null) p.sendMessage(Testo.msg("noleggio finito: il mezzo e' stato ritirato", Testo.ORO));
            } else if (manca <= 300_000 && !y.getBoolean(k + ".avvisato") && p != null) {
                y.set(k + ".avvisato", true);
                salva();
                p.sendMessage(Testo.msg("il noleggio finisce tra 5 minuti", Testo.ORO));
                p.playSound(p.getLocation(), Sound.BLOCK_NOTE_BLOCK_PLING, 1f, 0.8f);
            }
        }
    }
}
