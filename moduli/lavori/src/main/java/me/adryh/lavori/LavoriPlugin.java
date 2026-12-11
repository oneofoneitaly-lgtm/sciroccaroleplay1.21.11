package me.adryh.lavori;

import me.adryh.base.BasePlugin;
import me.adryh.base.Listino;
import me.adryh.base.Menu;
import me.adryh.base.Occupazioni;
import me.adryh.base.Oggetti;
import me.adryh.base.Testo;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.title.Title;
import org.bukkit.Sound;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.plugin.ServicePriority;
import org.bukkit.plugin.java.JavaPlugin;

import java.io.File;
import java.io.IOException;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;

/** Lavori, gradi, servizio, stipendi, multe e annunci - @Adryh01 */
public final class LavoriPlugin extends JavaPlugin implements Listener, Occupazioni {
    private record Impiego(String lavoro, int grado) {}

    private static final Impiego NESSUNO = new Impiego("cittadino", 0);
    private static final List<String> MULTANO = List.of("polizia", "carabinieri", "finanza");

    private BasePlugin base;
    private Aziende aziende;
    private Concorsi concorsi;
    private File archivio;
    private final Map<UUID, Impiego> impieghi = new LinkedHashMap<>();
    private final Set<UUID> servizio = new HashSet<>();

    @Override
    public void onEnable() {
        saveDefaultConfig();
        aggiungiLavoriNuovi();
        passaAiConcorsi();
        // il 118 ora si chiama Ospedale anche nei config gia' creati
        if ("Soccorso 118".equals(getConfig().getString("lavori.ambulanza.nome"))) {
            getConfig().set("lavori.ambulanza.nome", "Ospedale");
            saveConfig();
        }
        base = BasePlugin.get();
        archivio = new File(getDataFolder(), "impieghi.yml");
        YamlConfiguration y = YamlConfiguration.loadConfiguration(archivio);
        for (String k : y.getKeys(false)) {
            impieghi.put(UUID.fromString(k), new Impiego(y.getString(k + ".lavoro"), y.getInt(k + ".grado")));
        }
        aziende = new Aziende(this, base);
        concorsi = new Concorsi(this, base);
        getServer().getPluginManager().registerEvents(concorsi, this);
        // i lavori diventati automatici non li fa piu' nessuno
        if (impieghi.values().removeIf(i -> automatico(i.lavoro()))) salva();
        base.fatture().imprese(aziende);
        getServer().getServicesManager().register(Occupazioni.class, this, this, ServicePriority.Normal);
        getServer().getPluginManager().registerEvents(this, this);
        for (String forza : MULTANO) {
            base.registraPos(forza, p -> Listino.vendi(p, "verbale", "multa", multe()));
        }
        base.fatture().gestore("multa", new me.adryh.base.Fatture.Gestore() {
            @Override
            public List<String> pagata(me.adryh.base.Fattura f, Player cliente) {
                return List.of("Sanzione pagata allo Stato");
            }

            @Override
            public double quotaVenditore(me.adryh.base.Fattura f) {
                return 0;
            }
        });
        long ogni = Math.max(1, getConfig().getLong("stipendio-ogni-minuti", 20)) * 20 * 60;
        getServer().getScheduler().runTaskTimer(this, this::stipendi, ogni, ogni);
    }

    /** I lavori arrivati dopo il primo avvio vanno aggiunti al config che c'e' gia'. */
    private void aggiungiLavoriNuovi() {
        if (getConfig().getDefaults() == null) return;
        ConfigurationSection tutti = getConfig().getDefaults().getConfigurationSection("lavori");
        if (tutti == null) return;
        boolean cambiato = false;
        for (String id : tutti.getKeys(false)) {
            if (getConfig().isSet("lavori." + id)) continue;
            for (var v : tutti.getConfigurationSection(id).getValues(false).entrySet()) {
                getConfig().set("lavori." + id + "." + v.getKey(), v.getValue());
            }
            cambiato = true;
        }
        if (cambiato) saveConfig();
    }

    boolean automatico(String lavoro) {
        return getConfig().getBoolean("lavori." + lavoro + ".automatico");
    }

    /** Una volta sola, sui config gia' creati: passa al sistema dei concorsi. */
    private void passaAiConcorsi() {
        if (getConfig().getDefaults() == null) return;
        if (getConfig().getInt("versione-concorsi", 0) == 1) {       // gradi nuovi
            ConfigurationSection d = getConfig().getDefaults().getConfigurationSection("lavori");
            for (String id : d.getKeys(false)) {
                if (getConfig().isSet("lavori." + id)) getConfig().set("lavori." + id + ".gradi", d.getStringList(id + ".gradi"));
            }
            getConfig().set("versione-concorsi", 2);
            saveConfig();
            return;
        }
        if (getConfig().contains("versione-concorsi", true)) return;
        ConfigurationSection tutti = getConfig().getDefaults().getConfigurationSection("lavori");
        for (String id : tutti.getKeys(false)) {
            getConfig().set("lavori." + id + ".libero", tutti.getBoolean(id + ".libero"));
            if (tutti.getBoolean(id + ".automatico")) getConfig().set("lavori." + id + ".automatico", true);
        }
        List<String> multe = new ArrayList<>(getConfig().getStringList("multe"));
        if (multe.stream().noneMatch(m -> m.startsWith("Guida senza patente"))) multe.add("Guida senza patente:2000");
        getConfig().set("multe", multe);
        getConfig().set("versione-concorsi", 2);
        saveConfig();
    }

    private List<Listino.Voce> multe() {
        List<Listino.Voce> out = new ArrayList<>();
        for (String riga : getConfig().getStringList("multe")) {
            String[] p = riga.split(":");
            out.add(new Listino.Voce("voce_multa", p[0], Double.parseDouble(p[1].trim()), Map.of()));
        }
        return out;
    }

    // ------------------------------------------------------------------ servizio per gli altri plugin

    @Override
    public String lavoro(UUID chi) {
        return impieghi.getOrDefault(chi, NESSUNO).lavoro();
    }

    @Override
    public boolean inServizio(UUID chi) {
        return servizio.contains(chi);
    }

    @Override
    public String nome(String lavoro) {
        return getConfig().getString("lavori." + lavoro + ".nome", lavoro);
    }

    boolean esiste(String lavoro) {
        return getConfig().isConfigurationSection("lavori." + lavoro);
    }

    int grado(UUID chi) {
        return Math.max(0, Math.min(impieghi.getOrDefault(chi, NESSUNO).grado(), gradi(lavoro(chi)).size() - 1));
    }

    List<UUID> dipendenti(String lavoro) {
        return impieghi.entrySet().stream().filter(e -> e.getValue().lavoro().equals(lavoro))
                .sorted((a, b) -> b.getValue().grado() - a.getValue().grado()).map(Map.Entry::getKey).toList();
    }

    List<String> gradi(String lavoro) {
        List<String> g = getConfig().getStringList("lavori." + lavoro + ".gradi");
        return g.isEmpty() ? List.of("Base") : g;
    }

    private int stipendio(String lavoro, int grado) {
        return (int) Math.round(getConfig().getDouble("lavori." + lavoro + ".stipendio") * (1 + 0.15 * grado));
    }

    private void salva() {
        YamlConfiguration y = new YamlConfiguration();
        impieghi.forEach((k, v) -> {
            y.set(k + ".lavoro", v.lavoro());
            y.set(k + ".grado", v.grado());
        });
        try {
            y.save(archivio);
        } catch (IOException e) {
            getLogger().warning("Salvataggio lavori fallito: " + e.getMessage());
        }
    }

    // ------------------------------------------------------------------ servizio e stipendi

    private void cambiaServizio(Player p) {
        String l = lavoro(p.getUniqueId());
        if (l.equals("cittadino")) {
            p.sendMessage(Testo.msg("non hai un lavoro", Testo.ROSSO));
            return;
        }
        boolean entra = !servizio.remove(p.getUniqueId());
        if (entra) servizio.add(p.getUniqueId());
        p.sendMessage(Testo.msg(entra ? "sei in servizio come " + nome(l) : "sei fuori servizio", entra ? Testo.VERDE : Testo.ORO));
        p.playSound(p.getLocation(), Sound.BLOCK_NOTE_BLOCK_CHIME, 0.8f, entra ? 1.4f : 0.8f);
    }

    private void stipendi() {
        for (Player p : getServer().getOnlinePlayers()) {
            if (!inServizio(p.getUniqueId())) continue;
            Impiego i = impieghi.getOrDefault(p.getUniqueId(), NESSUNO);
            int paga = stipendio(i.lavoro(), i.grado());
            if (paga <= 0) continue;
            base.banca().versa(p.getUniqueId(), paga);
            p.sendMessage(Testo.msg("stipendio accreditato ", Testo.VERDE).append(Testo.n(Testo.euro(paga), Testo.ORO)));
        }
    }

    // ------------------------------------------------------------------ menu

    private void menu(Player p) {
        Menu m = new Menu("lavori", "centro per l'impiego");
        ConfigurationSection lavori = getConfig().getConfigurationSection("lavori");
        List<Integer> posti = m.zona("elenco");
        Impiego mio = impieghi.getOrDefault(p.getUniqueId(), NESSUNO);
        int i = 0;
        for (String id : lavori.getKeys(false)) {
            if (i >= posti.size()) break;
            if (automatico(id)) continue;
            boolean attuale = id.equals(mio.lavoro()), libero = lavori.getBoolean(id + ".libero");
            List<Component> righe = new ArrayList<>();
            righe.add(Testo.t(lavori.getString(id + ".descrizione", ""), Testo.GRIGIO));
            righe.add(Testo.t("stipendio: ", Testo.GRIGIO).append(Testo.n(Testo.euro(stipendio(id, 0)), Testo.ORO)));
            if (attuale) righe.add(Testo.t("il tuo lavoro: " + gradi(id).get(Math.min(mio.grado(), gradi(id).size() - 1)), Testo.VERDE));
            else righe.add(Testo.t(libero ? "clicca per farti assumere" : concorsi.ha(id) ? "a concorso: clicca per l'annuncio" : "si entra per nomina o elezione", libero ? Testo.VERDE : Testo.ROSSO));
            m.metti(posti.get(i++), Oggetti.icona("lavoro_" + id, Testo.t(nome(id), attuale ? Testo.VERDE : NamedTextColor.WHITE), righe),
                    libero && !attuale ? c -> {
                        assumi(p.getUniqueId(), p, id, 0);
                        menu(p);
                    } : concorsi.ha(id) ? c -> {
                        p.closeInventory();
                        concorsi.annuncio(p, id);
                    } : null);
        }
        boolean in = inServizio(p.getUniqueId());
        for (int s : m.zona("servizio")) {
            m.metti(s, Oggetti.vuoto(Testo.t(in ? "esci dal servizio" : "entra in servizio", in ? Testo.ROSSO : Testo.VERDE)), c -> {
                cambiaServizio(p);
                menu(p);
            });
        }
        m.metti(m.casella("stato"), Oggetti.icona(in ? "mg_led_on" : "mg_led",
                Testo.t(in ? "in servizio" : "fuori servizio", in ? Testo.VERDE : Testo.ROSSO)));
        m.metti(m.casella("chiudi"), Oggetti.icona("btn_x", Testo.t("chiudi", Testo.ROSSO)), c -> p.closeInventory());
        m.apri(p);
    }

    void assumi(UUID chi, Player online, String lavoro, int grado) {
        servizio.remove(chi);
        if (automatico(lavoro)) return;
        if (lavoro.equals("cittadino")) impieghi.remove(chi);
        else impieghi.put(chi, new Impiego(lavoro, Math.max(0, Math.min(grado, gradi(lavoro).size() - 1))));
        salva();
        if (online != null) {
            online.sendMessage(Testo.msg("ora sei: " + nome(lavoro) + " (" + gradi(lavoro).get(lavoro(chi).equals("cittadino") ? 0
                    : impieghi.get(chi).grado()) + ")", Testo.VERDE));
        }
    }

    /** Admin e Presidente assumono ovunque; il capo (grado piu' alto) nel suo lavoro. */
    boolean puoAssumere(Player p, String lavoro) {
        if (p.hasPermission("scirocca.admin")) return true;
        Impiego i = impieghi.getOrDefault(p.getUniqueId(), NESSUNO);
        if (!inServizio(p.getUniqueId())) return false;
        if (i.lavoro().equals("presidente")) return !lavoro.equals("presidente");
        return i.lavoro().equals(lavoro) && i.grado() == gradi(lavoro).size() - 1;
    }

    // ------------------------------------------------------------------ comandi

    @Override
    public boolean onCommand(CommandSender s, Command cmd, String label, String[] a) {
        if (cmd.getName().equals("annuncio")) {
            if (!(s.hasPermission("scirocca.admin") || s instanceof Player p && base.fa(p, "presidente"))) {
                s.sendMessage(Testo.msg("solo il presidente in servizio", Testo.ROSSO));
            } else if (a.length > 0) {
                Component testo = Testo.n(String.join(" ", a), NamedTextColor.WHITE);
                getServer().showTitle(Title.title(Testo.t("il presidente", Testo.ORO), testo));
                getServer().sendMessage(Testo.msg("annuncio del presidente: ", Testo.ORO).append(testo));
                getServer().getOnlinePlayers().forEach(p -> p.playSound(p.getLocation(), Sound.UI_TOAST_CHALLENGE_COMPLETE, 0.7f, 1f));
            }
            return true;
        }
        if (cmd.getName().equals("concorso")) {
            if (s instanceof Player p) concorsi.comando(p, a);
            return true;
        }
        if (cmd.getName().equals("azienda")) {
            if (s instanceof Player p) {
                String l = a.length > 0 && p.hasPermission("scirocca.admin") ? a[0].toLowerCase() : lavoro(p.getUniqueId());
                aziende.apri(p, l);
            }
            return true;
        }
        if (cmd.getName().equals("servizio")) {
            if (s instanceof Player p) cambiaServizio(p);
            return true;
        }
        if (a.length == 0) {
            if (s instanceof Player p) menu(p);
            return true;
        }
        String sub = a[0].toLowerCase();
        Player t = a.length > 1 ? getServer().getPlayerExact(a[1]) : null;
        if (t != null && (sub.equals("promuovi") || sub.equals("retrocedi"))) {
            String l = lavoro(t.getUniqueId());
            int nuovo = grado(t.getUniqueId()) + (sub.equals("promuovi") ? 1 : -1);
            if (l.equals("cittadino") || automatico(l)) s.sendMessage(Testo.msg("non ha un lavoro con gradi", Testo.ROSSO));
            else if (s instanceof Player p && (!puoAssumere(p, l) || p.equals(t) && !p.hasPermission("scirocca.admin"))) {
                s.sendMessage(Testo.msg("solo il capo in servizio puo' cambiare i gradi degli altri", Testo.ROSSO));
            } else if (nuovo < 0 || nuovo >= gradi(l).size()) s.sendMessage(Testo.msg("grado limite raggiunto", Testo.ROSSO));
            else {
                boolean in = servizio.contains(t.getUniqueId());
                assumi(t.getUniqueId(), t, l, nuovo);
                if (in) servizio.add(t.getUniqueId());
                s.sendMessage(Testo.msg(t.getName() + ": " + gradi(l).get(nuovo), Testo.VERDE));
            }
            return true;
        }
        if (t == null || !(sub.equals("assegna") || sub.equals("licenzia"))) {
            s.sendMessage(Testo.msg("/lavoro assegna <giocatore> <lavoro> [grado] | licenzia | promuovi | retrocedi <giocatore>", Testo.GRIGIO));
            return true;
        }
        String lavoro = sub.equals("licenzia") ? lavoro(t.getUniqueId()) : a.length > 2 ? a[2].toLowerCase() : "";
        if (!getConfig().isConfigurationSection("lavori." + lavoro)) {
            s.sendMessage(Testo.msg("lavoro inesistente", Testo.ROSSO));
        } else if (automatico(lavoro)) {
            s.sendMessage(Testo.msg("e' un lavoro automatico: lo fa l'NPC", Testo.ROSSO));
        } else if (s instanceof Player p && !puoAssumere(p, lavoro)) {
            s.sendMessage(Testo.msg("non puoi assumere o licenziare per questo lavoro", Testo.ROSSO));
        } else {
            int grado = 0;
            if (a.length > 3 && a[3].matches("\\d")) grado = Integer.parseInt(a[3]);
            assumi(t.getUniqueId(), t, sub.equals("licenzia") ? "cittadino" : lavoro, grado);
            s.sendMessage(Testo.msg("fatto", Testo.VERDE));
        }
        return true;
    }

    @Override
    public List<String> onTabComplete(CommandSender s, Command cmd, String label, String[] a) {
        if (cmd.getName().equals("concorso")) return concorsi.tab(a);
        if (!cmd.getName().equals("lavoro")) return List.of();
        List<String> out = new ArrayList<>();
        if (a.length == 1) out.addAll(List.of("assegna", "licenzia", "promuovi", "retrocedi"));
        else if (a.length == 2) getServer().getOnlinePlayers().forEach(p -> out.add(p.getName()));
        else if (a.length == 3) out.addAll(getConfig().getConfigurationSection("lavori").getKeys(false));
        out.removeIf(x -> !x.toLowerCase().startsWith(a[a.length - 1].toLowerCase()));
        return out;
    }

    @EventHandler
    public void onEsce(PlayerQuitEvent e) {
        servizio.remove(e.getPlayer().getUniqueId());
    }
}
