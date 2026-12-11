package me.adryh.lavori;

import me.adryh.base.BasePlugin;
import me.adryh.base.Domande;
import me.adryh.base.Esposti;
import me.adryh.base.Menu;
import me.adryh.base.Oggetti;
import me.adryh.base.Punti;
import me.adryh.base.Scelte;
import me.adryh.base.Testo;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.Location;
import org.bukkit.Sound;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.Entity;
import org.bukkit.entity.Player;
import org.bukkit.entity.TextDisplay;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerInteractEntityEvent;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.inventory.EquipmentSlot;

import java.io.File;
import java.io.IOException;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

/** Concorsi: bacheca in sede, candidatura con CV o colloquio, esito dal capo - @Adryh01 */
final class Concorsi implements Listener {
    private static final String[][] CV = {{"CV 1/3: quanti anni ha il tuo personaggio?", "eta'"},
            {"CV 2/3: che esperienze hai?", "esperienze"}, {"CV 3/3: perche' vuoi questo lavoro?", "motivo"}};
    private static final String[][] COLLOQUIO = {{"Quando puoi venire al colloquio?", "disponibilita'"}};

    private final LavoriPlugin plugin;
    private final File file;
    private final YamlConfiguration y;
    private final Punti bacheche;

    Concorsi(LavoriPlugin plugin, BasePlugin base) {
        this.plugin = plugin;
        file = new File(plugin.getDataFolder(), "concorsi.yml");
        y = YamlConfiguration.loadConfiguration(file);
        bacheche = new Punti(plugin, "bacheche.yml", this::crea);
    }

    boolean ha(String lavoro) {
        return plugin.getConfig().getString("concorsi." + lavoro + ".tipo") != null && !plugin.automatico(lavoro)
                && !plugin.getConfig().getBoolean("lavori." + lavoro + ".libero");
    }

    private String voce(String lavoro, String chiave) {
        return plugin.getConfig().getString("concorsi." + lavoro + "." + chiave, "");
    }

    private boolean cv(String lavoro) {
        return voce(lavoro, "tipo").equalsIgnoreCase("cv");
    }

    private String quando(String lavoro) {
        return y.getString("orari." + lavoro, voce(lavoro, "quando"));
    }

    private boolean chiuso(String lavoro) {
        return y.getStringList("chiusi").contains(lavoro);
    }

    private String sede(String lavoro) {
        for (String id : bacheche.tutti()) {
            if (!lavoro.equals(bacheche.dati(id).getString("lavoro"))) continue;
            Location l = bacheche.dove(id);
            if (l != null) return "x " + l.getBlockX() + ", z " + l.getBlockZ();
        }
        return "da definire";
    }

    private List<Entity> crea(String id, ConfigurationSection s) {
        Location l = bacheche.dove(id);
        String lavoro = s.getString("lavoro", "");
        List<Entity> out = new ArrayList<>();
        out.add(Esposti.modello(l, "bacheca", 1.6f));
        out.add(Esposti.zona(l, 1.4f, 1.8f));
        Component testo = Component.text("CONCORSO " + plugin.nome(lavoro).toUpperCase(), Testo.ORO).append(Component.newline())
                .append(Component.text(chiuso(lavoro) ? "chiuso" : cv(lavoro) ? "selezione con CV" : "selezione con colloquio",
                        chiuso(lavoro) ? Testo.ROSSO : NamedTextColor.WHITE)).append(Component.newline())
                .append(Component.text(quando(lavoro), Testo.AZZURRO)).append(Component.newline())
                .append(Component.text("qui in sede - clicca per candidarti", Testo.GRIGIO));
        TextDisplay t = Esposti.scritta(l.clone().add(0, 2.1, 0), testo);
        out.add(t);
        return out;
    }

    private void rinfresca(String lavoro) {
        for (String id : bacheche.tutti()) {
            if (lavoro.equals(bacheche.dati(id).getString("lavoro"))) bacheche.rinfresca(id);
        }
    }

    private void salva() {
        try {
            y.save(file);
        } catch (IOException e) {
            plugin.getLogger().warning("concorsi.yml non salvato: " + e.getMessage());
        }
    }

    void annuncio(Player p, String lavoro) {
        p.sendMessage(Testo.msg("concorso " + plugin.nome(lavoro) + (chiuso(lavoro) ? " (chiuso)" : ""), Testo.ORO));
        for (String riga : List.of(voce(lavoro, "testo"), "selezione: " + (cv(lavoro) ? "invio del CV" : "colloquio"),
                "quando: " + quando(lavoro), "sede: " + sede(lavoro), "requisiti: " + voce(lavoro, "requisiti"),
                "per candidarti clicca la bacheca in sede")) {
            p.sendMessage(Testo.t("  " + riga, NamedTextColor.WHITE));
        }
    }

    @EventHandler
    public void onBacheca(PlayerInteractEntityEvent e) {
        if (e.getHand() != EquipmentSlot.HAND) return;
        String id = bacheche.di(e.getRightClicked());
        if (id == null) return;
        e.setCancelled(true);
        Player p = e.getPlayer();
        String lavoro = bacheche.dati(id).getString("lavoro", "");
        annuncio(p, lavoro);
        if (chiuso(lavoro) || !ha(lavoro)) return;
        if (plugin.lavoro(p.getUniqueId()).equals(lavoro)) {
            p.sendMessage(Testo.msg("lavori gia' qui", Testo.GRIGIO));
        } else if (y.isSet("candidature." + lavoro + "." + p.getUniqueId())) {
            p.sendMessage(Testo.msg("hai gia' una candidatura in attesa", Testo.GRIGIO));
        } else {
            Scelte.conferma(p, "candidatura", "az_scheda", Testo.t(plugin.nome(lavoro), Testo.ORO),
                    List.of(Testo.t(cv(lavoro) ? "invii il tuo CV (3 domande)" : "prenoti il colloquio", Testo.GRIGIO)),
                    "candidati", () -> domanda(p, lavoro, 0, new ArrayList<>()));
        }
    }

    private void domanda(Player p, String lavoro, int n, List<String> risposte) {
        String[][] domande = cv(lavoro) ? CV : COLLOQUIO;
        if (n < domande.length) {
            Domande.chat(p, domande[n][0], r -> {
                risposte.add(domande[n][1] + ": " + r);
                domanda(p, lavoro, n + 1, risposte);
            });
            return;
        }
        String base = "candidature." + lavoro + "." + p.getUniqueId();
        y.set(base + ".nome", p.getName());
        y.set(base + ".risposte", risposte);
        salva();
        p.playSound(p.getLocation(), Sound.ENTITY_PLAYER_LEVELUP, 0.7f, 1.4f);
        p.sendMessage(Testo.msg(cv(lavoro) ? "CV inviato, aspetta la risposta"
                : "colloquio prenotato: presentati in sede " + quando(lavoro), Testo.VERDE));
        for (Player capo : plugin.getServer().getOnlinePlayers()) {
            if (plugin.puoAssumere(capo, lavoro)) {
                capo.sendMessage(Testo.msg("nuova candidatura di " + p.getName() + ": /concorso candidati " + lavoro, Testo.AZZURRO));
            }
        }
    }

    private void candidati(Player p, String lavoro) {
        Menu m = new Menu("negozio", "candidati");
        List<Integer> posti = m.zona("elenco");
        ConfigurationSection tutti = y.getConfigurationSection("candidature." + lavoro);
        int n = 0;
        if (tutti != null) {
            for (String u : tutti.getKeys(false)) {
                if (n >= posti.size()) break;
                String nome = tutti.getString(u + ".nome", "?");
                List<Component> righe = new ArrayList<>();
                for (String r : tutti.getStringList(u + ".risposte")) {
                    // le risposte lunghe vanno a capo, senno' escono dallo schermo
                    for (int i = 0; i < r.length(); i += 40) {
                        righe.add(Testo.t(r.substring(i, Math.min(r.length(), i + 40)), Testo.GRIGIO));
                    }
                }
                righe.add(Testo.t("sinistro: assumi", Testo.VERDE));
                righe.add(Testo.t("destro: scarta", Testo.ROSSO));
                m.metti(posti.get(n++), Oggetti.icona("az_scheda", Testo.t(nome, NamedTextColor.WHITE), righe), c -> {
                    esito(p, lavoro, UUID.fromString(u), nome, !c.isRightClick());
                    candidati(p, lavoro);
                });
            }
        }
        if (n == 0) {
            m.metti(posti.get(posti.size() / 2), Oggetti.icona("btn_info", Testo.t("nessun candidato", Testo.GRIGIO)));
        }
        m.metti(m.casella("chiudi"), Oggetti.icona("btn_x", Testo.t("chiudi", Testo.ROSSO)), c -> p.closeInventory());
        m.apri(p);
    }

    private void esito(Player capo, String lavoro, UUID chi, String nome, boolean si) {
        if (!plugin.puoAssumere(capo, lavoro) || !y.isSet("candidature." + lavoro + "." + chi)) return;
        y.set("candidature." + lavoro + "." + chi, null);
        Player t = plugin.getServer().getPlayer(chi);
        if (si) plugin.assumi(chi, t, lavoro, 0);
        String testo = si ? "concorso superato: sei stato assunto come " + plugin.nome(lavoro)
                : "concorso " + plugin.nome(lavoro) + ": candidatura non accettata";
        if (t != null) t.sendMessage(Testo.msg(testo, si ? Testo.VERDE : Testo.ROSSO));
        else y.set("esiti." + chi, testo);
        salva();
        capo.sendMessage(Testo.msg(nome + (si ? " assunto" : " scartato"), si ? Testo.VERDE : Testo.ORO));
    }

    @EventHandler
    public void onEntra(PlayerJoinEvent e) {
        String chiave = "esiti." + e.getPlayer().getUniqueId();
        String testo = y.getString(chiave);
        if (testo == null) return;
        e.getPlayer().sendMessage(Testo.msg(testo, Testo.AZZURRO));
        y.set(chiave, null);
        salva();
    }

    private void elenco(Player p) {
        Menu m = new Menu("negozio", "concorsi");
        List<Integer> posti = m.zona("elenco");
        int n = 0;
        for (String id : plugin.getConfig().getConfigurationSection("lavori").getKeys(false)) {
            if (!ha(id) || chiuso(id) || n >= posti.size()) continue;
            m.metti(posti.get(n++), Oggetti.icona("lavoro_" + id, Testo.t(plugin.nome(id), NamedTextColor.WHITE),
                    Testo.t(cv(id) ? "CV" : "colloquio", Testo.GRIGIO), Testo.t(quando(id), Testo.AZZURRO),
                    Testo.t("clicca per l'annuncio", Testo.VERDE)), c -> {
                p.closeInventory();
                annuncio(p, id);
            });
        }
        m.metti(m.casella("chiudi"), Oggetti.icona("btn_x", Testo.t("chiudi", Testo.ROSSO)), c -> p.closeInventory());
        m.apri(p);
    }

    void comando(Player p, String[] a) {
        if (a.length == 0) {
            elenco(p);
            return;
        }
        String sub = a[0].toLowerCase();
        if (sub.equals("togli")) {
            String id = bacheche.vicino(p.getLocation(), 5, "bacheca"::equals);
            if (id == null || !plugin.puoAssumere(p, bacheche.dati(id).getString("lavoro", ""))) {
                p.sendMessage(Testo.msg("nessuna tua bacheca qui vicino", Testo.ROSSO));
            } else {
                bacheche.togli(id);
                p.sendMessage(Testo.msg("bacheca tolta", Testo.VERDE));
            }
            return;
        }
        String lavoro = a.length > 1 ? a[1].toLowerCase() : plugin.lavoro(p.getUniqueId());
        if (!ha(lavoro)) {
            p.sendMessage(Testo.msg("scegli un lavoro a concorso: /concorso " + sub + " <lavoro>", Testo.GRIGIO));
        } else if (!plugin.puoAssumere(p, lavoro)) {
            p.sendMessage(Testo.msg("solo il capo in servizio o lo staff", Testo.ROSSO));
        } else if (sub.equals("sede")) {
            for (String id : bacheche.tutti()) {
                if (lavoro.equals(bacheche.dati(id).getString("lavoro"))) bacheche.togli(id);
            }
            Location l = p.getLocation();
            l.setYaw(Math.round((l.getYaw() + 180f) / 45f) * 45f);
            l.setPitch(0);
            bacheche.nuovo("bacheca", l, java.util.Map.of("lavoro", lavoro));
            p.sendMessage(Testo.msg("sede di " + plugin.nome(lavoro) + " messa qui, con l'annuncio", Testo.VERDE));
        } else if (sub.equals("candidati")) {
            candidati(p, lavoro);
        } else if (sub.equals("orario") && a.length > 2) {
            y.set("orari." + lavoro, String.join(" ", java.util.Arrays.copyOfRange(a, 2, a.length)));
            salva();
            rinfresca(lavoro);
            p.sendMessage(Testo.msg("orario aggiornato", Testo.VERDE));
        } else if (sub.equals("chiudi") || sub.equals("apri")) {
            List<String> chiusi = new ArrayList<>(y.getStringList("chiusi"));
            chiusi.remove(lavoro);
            if (sub.equals("chiudi")) chiusi.add(lavoro);
            y.set("chiusi", chiusi);
            salva();
            rinfresca(lavoro);
            p.sendMessage(Testo.msg("concorso " + (sub.equals("chiudi") ? "chiuso" : "aperto"), Testo.VERDE));
        } else {
            p.sendMessage(Testo.msg("/concorso sede|candidati|orario|apri|chiudi <lavoro> | togli", Testo.GRIGIO));
        }
    }

    List<String> tab(String[] a) {
        List<String> out = new ArrayList<>();
        if (a.length == 1) out.addAll(List.of("sede", "togli", "candidati", "orario", "apri", "chiudi"));
        else if (a.length == 2) {
            plugin.getConfig().getConfigurationSection("lavori").getKeys(false).stream().filter(this::ha).forEach(out::add);
        }
        out.removeIf(x -> !x.startsWith(a[a.length - 1].toLowerCase()));
        return out;
    }
}
