package me.adryh.societa;

import me.adryh.base.Menu;
import me.adryh.base.Oggetti;
import me.adryh.base.Riquadri;
import me.adryh.base.Scelte;
import me.adryh.base.Testo;
import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.Location;
import org.bukkit.OfflinePlayer;
import org.bukkit.Sound;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.Player;

import java.util.List;
import java.util.UUID;

/** Elezioni: ci si candida, si vota all'urna, chi vince prende il lavoro scritto nel config. */
final class Elezioni {
    private final SocietaPlugin plugin;
    private final YamlConfiguration dati;

    Elezioni(SocietaPlugin plugin) {
        this.plugin = plugin;
        dati = plugin.leggi("elezioni.yml");
    }

    private void salva() {
        plugin.scrivi(dati, "elezioni.yml");
    }

    private boolean aperte() {
        return dati.getBoolean("aperte");
    }

    private List<String> candidati() {
        ConfigurationSection s = dati.getConfigurationSection("candidati");
        return s == null ? List.of() : List.copyOf(s.getKeys(false));
    }

    private String partitoDi(String id) {
        String x = dati.getString("partiti." + id);
        return x == null ? "indipendente" : plugin.partiti.nome(x);
    }

    private int voti() {
        ConfigurationSection s = dati.getConfigurationSection("voti");
        return s == null ? 0 : s.getKeys(false).size();
    }

    void comando(Player p, String[] a) {
        String sub = a.length > 0 ? a[0].toLowerCase() : "";
        if (!p.hasPermission("scirocca.admin") && !plugin.base.fa(p, "segretario")) {
            p.sendMessage(Testo.msg(aperte() ? "elezioni aperte: /candida, poi vota all'urna" : "nessuna elezione in corso", Testo.AZZURRO));
            return;
        }
        switch (sub) {
            case "apri" -> {
                dati.set("aperte", true);
                dati.set("candidati", null);
                dati.set("voti", null);
                salva();
                plugin.getServer().sendMessage(Testo.msg("sono aperte le elezioni! /candida per candidarti, poi si vota all'urna", Testo.ORO));
            }
            case "chiudi" -> chiudi(p);
            case "urna" -> plugin.piazza(p, "urna", java.util.Map.of());
            case "togli" -> plugin.togli(p, "urna");
            default -> p.sendMessage(Testo.msg("/elezioni apri|chiudi|urna|togli", Testo.GRIGIO));
        }
    }

    void candida(Player p) {
        double costo = plugin.getConfig().getDouble("elezioni.candidatura", 500) * plugin.partiti.sconto(p.getUniqueId());
        if (!aperte()) p.sendMessage(Testo.msg("nessuna elezione in corso", Testo.ROSSO));
        else if (dati.isSet("candidati." + p.getUniqueId())) p.sendMessage(Testo.msg("sei gia' candidato", Testo.ROSSO));
        else if (costo > 0 && !plugin.base.banca().preleva(p.getUniqueId(), costo)) p.sendMessage(Testo.msg("servono " + Testo.euro(costo), Testo.ROSSO));
        else {
            dati.set("candidati." + p.getUniqueId(), p.getName());
            dati.set("partiti." + p.getUniqueId(), plugin.partiti.di(p.getUniqueId()));
            salva();
            plugin.getServer().sendMessage(Testo.msg(p.getName() + " si e' candidato alle elezioni", Testo.ORO));
        }
    }

    void vota(Player p) {
        if (!aperte() || candidati().isEmpty()) {
            p.sendMessage(Testo.msg(aperte() ? "non c'e' ancora nessun candidato" : "le elezioni sono chiuse", Testo.ROSSO));
            return;
        }
        if (dati.isSet("voti." + p.getUniqueId())) {
            p.sendMessage(Testo.msg("hai gia' votato", Testo.ROSSO));
            return;
        }
        Menu m = new Menu("elenco28", "scheda elettorale");
        List<Integer> posti = m.zona("elenco");
        int n = 0;
        for (String id : candidati()) {
            if (n >= posti.size()) break;
            OfflinePlayer c = plugin.getServer().getOfflinePlayer(UUID.fromString(id));
            String nome = dati.getString("candidati." + id, "candidato");
            m.metti(posti.get(n++), Oggetti.testa(c, Testo.t(nome, NamedTextColor.WHITE), Testo.t(partitoDi(id), Testo.AZZURRO), Testo.t("clicca per votare", Testo.VERDE)),
                    x -> Scelte.conferma(p, "il tuo voto", "scheda_voto", Testo.t("voti " + nome + "?", Testo.ORO),
                            List.of(Testo.t("non si puo' cambiare", Testo.GRIGIO)), "voto", () -> {
                                if (!aperte() || dati.isSet("voti." + p.getUniqueId())) return;
                                dati.set("voti." + p.getUniqueId(), id);
                                salva();
                                p.playSound(p.getLocation(), Sound.ITEM_BOOK_PAGE_TURN, 1f, 1f);
                                p.sendMessage(Testo.msg("voto registrato", Testo.VERDE));
                            }));
        }
        m.metti(m.casella("chiudi"), Oggetti.icona("btn_x", Testo.t("chiudi", Testo.ROSSO)), c -> p.closeInventory());
        m.apri(p);
    }

    private void chiudi(Player p) {
        if (!aperte()) {
            p.sendMessage(Testo.msg("non ci sono elezioni aperte", Testo.ROSSO));
            return;
        }
        String vince = null;
        int meglio = 0;
        boolean pari = false;
        for (String id : candidati()) {
            int n = 0;
            ConfigurationSection v = dati.getConfigurationSection("voti");
            if (v != null) {
                for (String k : v.getKeys(false)) if (id.equals(v.getString(k))) n++;
            }
            if (n > meglio) {
                meglio = n;
                vince = id;
                pari = false;
            } else if (n == meglio && n > 0) {
                pari = true;
            }
        }
        dati.set("aperte", false);
        salva();
        if (vince == null || pari) {
            plugin.getServer().sendMessage(Testo.msg("elezioni chiuse: " + (pari ? "pareggio" : "nessun voto") + ", nessun eletto", Testo.ORO));
            return;
        }
        String nome = dati.getString("candidati." + vince, "?");
        plugin.getServer().sendMessage(Testo.msg(nome + " (" + partitoDi(vince) + ") ha vinto le elezioni con " + meglio + " voti!", Testo.ORO));
        plugin.getServer().getOnlinePlayers().forEach(o -> o.playSound(o.getLocation(), Sound.UI_TOAST_CHALLENGE_COMPLETE, 0.7f, 1f));
        String lavoro = plugin.getConfig().getString("elezioni.lavoro", "presidente");
        Player eletto = plugin.getServer().getPlayer(UUID.fromString(vince));
        if (eletto != null) {
            plugin.getServer().dispatchCommand(plugin.getServer().getConsoleSender(), "lavoro assegna " + eletto.getName() + " " + lavoro);
        } else {
            p.sendMessage(Testo.msg("l'eletto e' offline: quando entra usa /lavoro assegna " + nome + " " + lavoro, Testo.GRIGIO));
        }
    }

    void giro() {
        if (!aperte()) return;
        for (String id : plugin.punti.tutti()) {
            if (!"urna".equals(plugin.punti.dati(id).getString("tipo"))) continue;
            Location l = plugin.punti.dove(id);
            if (l == null) continue;
            for (Player p : l.getWorld().getNearbyPlayers(l, 12)) {
                Riquadri.mostra(p, Riquadri.Posto.CENTRO, 2200,
                        Riquadri.riga(Riquadri.Icona.VOTO, "ELEZIONI APERTE", Riquadri.Tinta.GIALLO),
                        Riquadri.riga(Riquadri.Icona.VOTO, "CANDIDATI " + candidati().size() + "  VOTI " + voti(), Riquadri.Tinta.BIANCO));
            }
        }
    }
}
