package me.adryh.aiuto;

import me.adryh.base.BasePlugin;
import me.adryh.base.Domande;
import me.adryh.base.Menu;
import me.adryh.base.Oggetti;
import me.adryh.base.Testo;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.event.ClickEvent;
import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.OfflinePlayer;
import org.bukkit.Sound;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.plugin.java.JavaPlugin;

import java.io.File;
import java.io.IOException;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/** /aiuto: il giocatore apre un ticket, lo staff lo prende, risponde o si teletrasporta - @Adryh01 */
public final class AiutoPlugin extends JavaPlugin implements Listener {
    private static final Map<String, String> MOTIVI = Map.of("giocatore", "Segnala un giocatore", "bug", "Bug o errore",
            "soldi", "Soldi e acquisti", "bloccato", "Sono bloccato", "domanda", "Domanda", "altro", "Altro");

    private BasePlugin base;
    private File file;
    private YamlConfiguration dati;

    @Override
    public void onEnable() {
        base = BasePlugin.get();
        getDataFolder().mkdirs();
        file = new File(getDataFolder(), "ticket.yml");
        dati = YamlConfiguration.loadConfiguration(file);
        getServer().getPluginManager().registerEvents(this, this);
    }

    private void salva() {
        try {
            dati.save(file);
        } catch (IOException e) {
            getLogger().warning("ticket.yml non salvato: " + e.getMessage());
        }
    }

    private List<String> aperti() {
        ConfigurationSection s = dati.getConfigurationSection("ticket");
        if (s == null) return List.of();
        return s.getKeys(false).stream().sorted(Comparator.comparingInt(Integer::parseInt)).toList();
    }

    private ConfigurationSection ticket(String n) {
        return dati.getConfigurationSection("ticket." + n);
    }

    private String di(UUID autore) {
        for (String n : aperti()) {
            if (autore.toString().equals(ticket(n).getString("autore"))) return n;
        }
        return null;
    }

    private static Player online(Player da, String uuid) {
        return uuid == null ? null : da.getServer().getPlayer(UUID.fromString(uuid));
    }

    @Override
    public boolean onCommand(CommandSender s, Command cmd, String label, String[] a) {
        if (!(s instanceof Player p)) return true;
        if (cmd.getName().equals("ticket")) {
            if (base.staff(p)) elenco(p, 0);
            else p.sendMessage(Testo.msg("solo lo staff. per chiedere aiuto usa /aiuto", Testo.ROSSO));
            return true;
        }
        String mio = di(p.getUniqueId());
        if (mio == null) nuovo(p);
        else mio(p, mio);
        return true;
    }

    // ------------------------------------------------------------------ giocatore

    private void nuovo(Player p) {
        Menu m = new Menu("ticket", "serve aiuto?");
        for (var v : MOTIVI.entrySet()) {
            for (int c : m.zona(v.getKey())) {
                m.metti(c, Oggetti.vuoto(Testo.t(v.getValue(), Testo.ORO), Testo.t("clic: apri un ticket", Testo.GRIGIO)),
                        t -> Domande.chat(p, v.getValue() + ": cosa succede?", testo -> apri(p, v.getKey(), testo)));
            }
        }
        m.apri(p);
    }

    private void apri(Player p, String motivo, String testo) {
        if (di(p.getUniqueId()) != null) return;
        int n = dati.getInt("ultimo", 0) + 1;
        dati.set("ultimo", n);
        ConfigurationSection s = dati.createSection("ticket." + n);
        s.set("autore", p.getUniqueId().toString());
        s.set("nome", p.getName());
        s.set("motivo", motivo);
        s.set("testo", testo);
        salva();
        p.sendMessage(Testo.msg("ticket #" + n + " aperto: uno staff ti rispondera' presto", Testo.VERDE));
        p.playSound(p.getLocation(), Sound.ENTITY_EXPERIENCE_ORB_PICKUP, 1f, 1.2f);
        avvisaStaff(Testo.msg("nuovo ticket #" + n + " da " + p.getName() + ": " + MOTIVI.get(motivo) + " ", Testo.AZZURRO)
                .append(Testo.t("[apri]", Testo.VERDE).clickEvent(ClickEvent.runCommand("/ticket"))));
    }

    private void avvisaStaff(Component riga) {
        for (Player q : getServer().getOnlinePlayers()) {
            if (!base.staff(q)) continue;
            q.sendMessage(riga);
            q.playSound(q.getLocation(), Sound.BLOCK_NOTE_BLOCK_BELL, 1f, 1.4f);
        }
    }

    /** Riepilogo del ticket con gli ultimi messaggi, da mettere nella descrizione di un oggetto. */
    private List<Component> righe(ConfigurationSection s) {
        List<Component> out = new ArrayList<>();
        out.add(Testo.t("motivo: " + MOTIVI.getOrDefault(s.getString("motivo"), "altro"), Testo.AZZURRO));
        spezza(out, s.getString("testo", ""), NamedTextColor.WHITE);
        String preso = s.getString("presoNome");
        out.add(preso == null ? Testo.t("in attesa di uno staff", Testo.ORO) : Testo.t("lo segue " + preso, Testo.VERDE));
        List<String> messaggi = s.getStringList("messaggi");
        for (String m : messaggi.subList(Math.max(0, messaggi.size() - 5), messaggi.size())) spezza(out, m, NamedTextColor.GRAY);
        return out;
    }

    private static void spezza(List<Component> out, String testo, net.kyori.adventure.text.format.TextColor colore) {
        while (testo.length() > 40) {
            int i = testo.lastIndexOf(' ', 40);
            if (i < 20) i = 40;
            out.add(Testo.n(testo.substring(0, i), colore));
            testo = testo.substring(i).trim();
        }
        out.add(Testo.n(testo, colore));
    }

    private void mio(Player p, String n) {
        ConfigurationSection s = ticket(n);
        Menu m = new Menu("ticket_mio", "il tuo ticket #" + n);
        m.metti(4, Oggetti.icona("btn_info", Testo.t("ticket #" + n, Testo.ORO), righe(s)));
        for (int c : m.zona("rispondi")) {
            m.metti(c, Oggetti.vuoto(Testo.t("scrivi allo staff", Testo.AZZURRO)),
                    t -> Domande.chat(p, "cosa vuoi aggiungere?", testo -> scrivi(p, n, testo)));
        }
        for (int c : m.zona("chiudi")) {
            m.metti(c, Oggetti.vuoto(Testo.t("chiudi il ticket", Testo.ROSSO)), t -> {
                p.closeInventory();
                chiudi(p, n);
            });
        }
        m.apri(p);
    }

    /** Un messaggio nel ticket: dall'autore va allo staff, dallo staff va all'autore. */
    private void scrivi(Player p, String n, String testo) {
        ConfigurationSection s = ticket(n);
        if (s == null) {
            p.sendMessage(Testo.msg("il ticket e' gia' stato chiuso", Testo.ROSSO));
            return;
        }
        boolean autore = p.getUniqueId().toString().equals(s.getString("autore"));
        List<String> messaggi = new ArrayList<>(s.getStringList("messaggi"));
        messaggi.add(p.getName() + ": " + testo);
        s.set("messaggi", messaggi);
        Component riga = Testo.msg("ticket #" + n + " ", Testo.ORO).append(Testo.n(p.getName() + ": ", Testo.AZZURRO))
                .append(Testo.n(testo, NamedTextColor.WHITE)).append(Component.space());
        if (autore) {
            Player preso = online(p, s.getString("preso"));
            Component link = Testo.t("[apri]", Testo.VERDE).clickEvent(ClickEvent.runCommand("/ticket"));
            if (preso != null) preso.sendMessage(riga.append(link));
            else avvisaStaff(riga.append(link));
            p.sendMessage(Testo.msg("inviato allo staff", Testo.VERDE));
        } else {
            Player a = online(p, s.getString("autore"));
            if (a != null) {
                a.sendMessage(riga.append(Testo.t("[rispondi]", Testo.VERDE).clickEvent(ClickEvent.runCommand("/aiuto"))));
                a.playSound(a.getLocation(), Sound.BLOCK_NOTE_BLOCK_BELL, 1f, 1.2f);
            } else {
                s.set("daLeggere", true);
            }
            p.sendMessage(Testo.msg(a != null ? "risposta inviata" : "e' offline: la leggera' quando rientra", Testo.VERDE));
        }
        salva();
    }

    private void chiudi(Player chi, String n) {
        ConfigurationSection s = ticket(n);
        if (s == null) return;
        Player a = online(chi, s.getString("autore"));
        dati.set("ticket." + n, null);
        salva();
        chi.sendMessage(Testo.msg("ticket #" + n + " chiuso", Testo.VERDE));
        if (a != null && !a.equals(chi)) a.sendMessage(Testo.msg("il tuo ticket #" + n + " e' stato chiuso da " + chi.getName(), Testo.ORO));
    }

    // ------------------------------------------------------------------ staff

    private void elenco(Player p, int pagina) {
        Menu m = new Menu("elenco28", "ticket aperti");
        List<Integer> posti = m.zona("elenco");
        List<String> tutti = aperti();
        for (int i = 0; i < posti.size() && pagina * posti.size() + i < tutti.size(); i++) {
            String n = tutti.get(pagina * posti.size() + i);
            ConfigurationSection s = ticket(n);
            OfflinePlayer a = getServer().getOfflinePlayer(UUID.fromString(s.getString("autore")));
            List<Component> r = righe(s);
            r.add(Testo.t(a.isOnline() ? "online - clic per aprire" : "offline - clic per aprire", Testo.GRIGIO));
            m.metti(posti.get(i), Oggetti.testa(a, Testo.n("#" + n + " " + s.getString("nome"), Testo.ORO),
                    r.toArray(Component[]::new)), t -> scheda(p, n));
        }
        if (pagina > 0) m.metti(m.casella("indietro"), Oggetti.icona("btn_indietro", Testo.t("indietro", NamedTextColor.WHITE)), t -> elenco(p, pagina - 1));
        if ((pagina + 1) * posti.size() < tutti.size()) m.metti(m.casella("avanti"), Oggetti.icona("btn_avanti", Testo.t("avanti", NamedTextColor.WHITE)), t -> elenco(p, pagina + 1));
        m.metti(m.casella("chiudi"), Oggetti.icona("btn_x", Testo.t("chiudi", Testo.ROSSO)), t -> p.closeInventory());
        m.apri(p);
    }

    private void scheda(Player p, String n) {
        ConfigurationSection s = ticket(n);
        if (s == null) {
            elenco(p, 0);
            return;
        }
        OfflinePlayer a = getServer().getOfflinePlayer(UUID.fromString(s.getString("autore")));
        Menu m = new Menu("ticket_staff", "ticket #" + n);
        m.metti(4, Oggetti.testa(a, Testo.n(s.getString("nome"), Testo.ORO), righe(s).toArray(Component[]::new)));
        for (int c : m.zona("prendi")) {
            m.metti(c, Oggetti.vuoto(Testo.t("prendi in carico", Testo.VERDE)), t -> {
                prendi(p, n);
                scheda(p, n);
            });
        }
        for (int c : m.zona("rispondi")) {
            m.metti(c, Oggetti.vuoto(Testo.t("rispondi", Testo.AZZURRO)), t -> Domande.chat(p, "risposta per " + s.getString("nome"), testo -> {
                prendi(p, n);
                scrivi(p, n, testo);
            }));
        }
        for (int c : m.zona("tp")) {
            m.metti(c, Oggetti.vuoto(Testo.t("teletrasportati da lui", Testo.ORO)), t -> {
                Player q = a.getPlayer();
                p.closeInventory();
                if (q == null) {
                    p.sendMessage(Testo.msg("non e' online", Testo.ROSSO));
                    return;
                }
                prendi(p, n);
                p.teleport(q.getLocation());
                q.sendMessage(Testo.msg(p.getName() + " dello staff e' arrivato da te", Testo.VERDE));
            });
        }
        for (int c : m.zona("chiudi")) {
            m.metti(c, Oggetti.vuoto(Testo.t("chiudi il ticket", Testo.ROSSO)), t -> {
                chiudi(p, n);
                elenco(p, 0);
            });
        }
        m.apri(p);
    }

    private void prendi(Player p, String n) {
        ConfigurationSection s = ticket(n);
        if (s == null || p.getUniqueId().toString().equals(s.getString("preso"))) return;
        s.set("preso", p.getUniqueId().toString());
        s.set("presoNome", p.getName());
        salva();
        p.sendMessage(Testo.msg("ora segui tu il ticket #" + n, Testo.VERDE));
        Player a = online(p, s.getString("autore"));
        if (a != null) a.sendMessage(Testo.msg(p.getName() + " ha preso il tuo ticket #" + n, Testo.VERDE));
    }

    @EventHandler
    public void onEntra(PlayerJoinEvent e) {
        Player p = e.getPlayer();
        getServer().getScheduler().runTaskLater(this, () -> {
            if (!p.isOnline()) return;
            String n = di(p.getUniqueId());
            if (n != null && ticket(n).getBoolean("daLeggere")) {
                ticket(n).set("daLeggere", null);
                salva();
                p.sendMessage(Testo.msg("lo staff ha risposto al tuo ticket ", Testo.VERDE)
                        .append(Testo.t("[leggi]", Testo.ORO).clickEvent(ClickEvent.runCommand("/aiuto"))));
            }
            if (base.staff(p) && !aperti().isEmpty()) {
                p.sendMessage(Testo.msg("ticket aperti: " + aperti().size() + " ", Testo.AZZURRO)
                        .append(Testo.t("[apri]", Testo.VERDE).clickEvent(ClickEvent.runCommand("/ticket"))));
            }
        }, 60L);
    }
}
