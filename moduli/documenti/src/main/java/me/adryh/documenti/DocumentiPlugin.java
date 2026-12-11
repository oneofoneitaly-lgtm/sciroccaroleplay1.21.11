package me.adryh.documenti;

import me.adryh.base.Anagrafe;
import me.adryh.base.BasePlugin;
import me.adryh.base.Menu;
import me.adryh.base.Oggetti;
import me.adryh.base.Percorso;
import me.adryh.base.Registro;
import me.adryh.base.Scelte;
import me.adryh.base.Testo;
import me.adryh.base.Zone;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.title.Title;
import org.bukkit.Bukkit;
import org.bukkit.Location;
import org.bukkit.NamespacedKey;
import org.bukkit.Sound;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.block.Action;
import org.bukkit.event.inventory.InventoryType;
import org.bukkit.event.player.AsyncPlayerPreLoginEvent;
import org.bukkit.event.player.PlayerInteractEvent;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.ServicePriority;
import org.bukkit.plugin.java.JavaPlugin;

import java.io.File;
import java.time.Instant;
import java.time.ZoneId;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;

/** Carta d'identita', passaporto, visto, controlli di polizia e governo - @Adryh01 */
public final class DocumentiPlugin extends JavaPlugin implements Listener, Anagrafe, Registro {
    private static final long GIORNO = 24L * 60 * 60 * 1000, MINUTO = 60_000;
    private static final DateTimeFormatter DATA = DateTimeFormatter.ofPattern("dd/MM/yyyy HH:mm")
            .withZone(ZoneId.of("Europe/Rome"));
    private static final List<String> AGENTI = List.of("polizia", "carabinieri", "finanza");

    private BasePlugin base;
    private Archivio archivio;
    private Registrazione registrazione;
    private Interazioni interazioni;
    private NamespacedKey titolare;
    private final Map<UUID, Long> entrati = new HashMap<>();
    /** fino a quando chi e' rientrato dall'espulsione non puo' essere ricacciato. */
    private final Map<UUID, Long> grazia = new HashMap<>();
    /** a chi e' gia' stato aperto il rinnovo da quando e' entrato nell'ufficio. */
    private final Set<UUID> proposto = new HashSet<>();

    @Override
    public void onEnable() {
        saveDefaultConfig();
        base = BasePlugin.get();
        titolare = new NamespacedKey(this, "titolare");
        archivio = new Archivio(new File(getDataFolder(), "documenti.yml"));
        registrazione = new Registrazione(this);
        interazioni = new Interazioni(this, base);
        getServer().getServicesManager().register(Anagrafe.class, this, this, ServicePriority.Normal);
        getServer().getServicesManager().register(Registro.class, this, this, ServicePriority.Normal);
        getServer().getPluginManager().registerEvents(this, this);
        getServer().getPluginManager().registerEvents(registrazione, this);
        getServer().getPluginManager().registerEvents(interazioni, this);
        getServer().getScheduler().runTaskTimer(this, this::giro, 40L, 40L);
    }

    @Override
    public void onDisable() {
        if (interazioni != null) interazioni.spegni();
        if (registrazione != null) registrazione.spegni();
    }

    @Override
    public String[] dati(UUID chi) {
        Persona x = archivio.di(chi);
        return x == null ? null : new String[]{x.completo(), x.sesso};
    }

    static Component riga(String cosa, String valore) {
        return Testo.t(cosa + ": ", Testo.GRIGIO).append(Testo.n(valore, NamedTextColor.WHITE));
    }

    // ------------------------------------------------------------------ documenti

    private long durata(Documento d) {
        int giorni = d == Documento.VISTO ? getConfig().getInt("visto-giorni", 5) : getConfig().getInt("documenti-giorni", 15);
        return Math.max(1, giorni) * GIORNO;
    }

    private static Component stato(long scadenza) {
        return scadenza > System.currentTimeMillis()
                ? Testo.t("valido fino al ", Testo.VERDE).append(Testo.n(DATA.format(Instant.ofEpochMilli(scadenza)), NamedTextColor.WHITE))
                : Testo.t("scaduto il " + DATA.format(Instant.ofEpochMilli(scadenza)), Testo.ROSSO);
    }

    private List<Component> righe(Persona x, Documento d) {
        List<Component> r = new ArrayList<>();
        r.add(riga("titolare", x.completo()));
        r.add(riga("anni", String.valueOf(x.anni)));
        r.add(riga("sesso", x.sesso));
        r.add(riga("altezza", x.altezza + " cm"));
        r.add(stato(x.scadenza(d)));
        return r;
    }

    private ItemStack oggetto(UUID chi, Persona x, Documento d) {
        ItemStack item = Oggetti.attrezzo(d.modello, Testo.t(d.nome, Testo.ORO), righe(x, d));
        ItemMeta m = item.getItemMeta();
        m.getPersistentDataContainer().set(titolare, PersistentDataType.STRING, chi.toString());
        item.setItemMeta(m);
        return item;
    }

    private boolean suo(ItemStack item, Documento d, UUID chi) {
        return d.modello.equals(Oggetti.tipo(item))
                && chi.toString().equals(item.getItemMeta().getPersistentDataContainer().get(titolare, PersistentDataType.STRING));
    }

    private boolean ha(Player p, Documento d) {
        for (ItemStack item : p.getInventory().getContents()) if (suo(item, d, p.getUniqueId())) return true;
        return false;
    }

    /** Toglie la copia vecchia e consegna quella aggiornata. */
    private void consegna(Player p, Persona x, Documento d) {
        ItemStack[] cose = p.getInventory().getContents();
        for (int i = 0; i < cose.length; i++) if (suo(cose[i], d, p.getUniqueId())) p.getInventory().setItem(i, null);
        p.getInventory().addItem(oggetto(p.getUniqueId(), x, d)).values()
                .forEach(r -> p.getWorld().dropItemNaturally(p.getLocation(), r));
    }

    void registra(Player p, Persona x) {
        long ora = System.currentTimeMillis();
        for (Documento d : Documento.values()) x.scadenza(d, ora + durata(d));
        archivio.metti(p.getUniqueId(), x);
        if (Percorso.in(p.getUniqueId())) {      // nel tutorial li consegna l'addetta al controllo
            p.sendMessage(Testo.msg("dati registrati", Testo.VERDE));
            return;
        }
        for (Documento d : Documento.values()) consegna(p, x, d);
        p.showTitle(Title.title(Testo.t("documenti pronti", Testo.AZZURRO), Testo.n(x.completo(), Testo.ORO)));
        p.sendMessage(Testo.msg("hai carta d'identita' e passaporto per " + getConfig().getInt("documenti-giorni", 15)
                + " giorni e il visto per " + getConfig().getInt("visto-giorni", 5), Testo.VERDE));
        p.playSound(p.getLocation(), Sound.ENTITY_PLAYER_LEVELUP, 0.8f, 1.4f);
    }

    @Override
    public boolean registrato(UUID chi) {
        return archivio.di(chi) != null;
    }

    @Override
    public void apri(Player p) {
        registrazione.apri(p);
    }

    @Override
    public boolean aperta(Player p) {
        return registrazione.aperta(p);
    }

    @Override
    public void consegnaTutto(Player p) {
        Persona x = archivio.di(p.getUniqueId());
        if (x == null) return;
        long ora = System.currentTimeMillis();
        for (Documento d : Documento.values()) {
            if (x.scadenza(d) < ora + GIORNO) x.scadenza(d, ora + durata(d));
            consegna(p, x, d);
        }
        archivio.metti(p.getUniqueId(), x);
    }

    /** Scheda con i tre documenti di una persona. */
    void scheda(Player chi, UUID di) {
        Persona x = archivio.di(di);
        if (x == null) {
            chi.sendMessage(Testo.msg("nessun documento registrato", Testo.ROSSO));
            return;
        }
        Menu m = new Menu("scheda", "documenti di " + x.nome);
        m.metti(m.casella("persona"), Oggetti.testa(Bukkit.getOfflinePlayer(di), Testo.n(x.completo(), Testo.ORO),
                riga("anni", String.valueOf(x.anni)), riga("sesso", x.sesso), riga("altezza", x.altezza + " cm")));
        String[] zone = {"identita", "passaporto", "visto"};
        for (Documento d : Documento.values()) {
            m.metti(m.casella(zone[d.ordinal()]),
                    Oggetti.icona(d.modello, Testo.t(d.nome, Testo.ORO), righe(x, d)));
        }
        for (int s : m.zona("chiudi")) m.metti(s, Oggetti.vuoto(Testo.t("chiudi", Testo.ROSSO)), c -> chi.closeInventory());
        m.apri(chi);
    }

    // ------------------------------------------------------------------ polizia

    private boolean agente(Player p) {
        return p.hasPermission("scirocca.admin") || AGENTI.stream().anyMatch(j -> base.fa(p, j));
    }

    void controlla(Player agente, Player p) {
        if (!agente(agente)) {
            agente.sendMessage(Testo.msg("solo le forze dell'ordine in servizio possono controllare", Testo.ROSSO));
            return;
        }
        Persona x = archivio.di(p.getUniqueId());
        if (x == null) {
            agente.sendMessage(Testo.msg(p.getName() + " non si e' ancora registrato", Testo.ROSSO));
            return;
        }
        p.sendMessage(Testo.msg(agente.getName() + " sta controllando i tuoi documenti", Testo.AZZURRO));
        scheda(agente, p.getUniqueId());
        long ora = System.currentTimeMillis();
        if (x.visto > ora || p.hasPermission("scirocca.documenti.esente")) return;
        long resta = grazia.getOrDefault(p.getUniqueId(), 0L) - ora;
        if (resta > 0) {
            agente.sendMessage(Testo.msg("visto scaduto, ma sta andando al governo: ha ancora "
                    + (resta / MINUTO + 1) + " minuti", Testo.ORO));
            return;
        }
        int minuti = Math.max(1, getConfig().getInt("espulsione-minuti", 10));
        archivio.espulsi.put(p.getUniqueId(), ora + minuti * MINUTO);
        archivio.salva();
        agente.sendMessage(Testo.msg("visto scaduto: " + p.getName() + " espulso per " + minuti + " minuti", Testo.ROSSO));
        getLogger().info(agente.getName() + " ha fatto espellere " + p.getName() + " per visto scaduto");
        p.kick(Testo.t("visto scaduto! espulso per " + minuti + " minuti. quando rientri vai al governo", Testo.ROSSO));
    }

    @EventHandler
    public void onLogin(AsyncPlayerPreLoginEvent e) {
        long resta = archivio.espulsi.getOrDefault(e.getUniqueId(), 0L) - System.currentTimeMillis();
        if (resta > 0) {
            e.disallow(AsyncPlayerPreLoginEvent.Result.KICK_OTHER, Testo.t("visto scaduto: potrai rientrare tra "
                    + (resta / MINUTO + 1) + " minuti", Testo.ROSSO));
        }
    }

    // ------------------------------------------------------------------ governo

    private boolean ufficioImpostato() {
        return getConfig().isSet("governo.mondo");
    }

    private Location ufficio() {
        var mondo = getServer().getWorld(getConfig().getString("governo.mondo", ""));
        return mondo == null ? null : new Location(mondo, getConfig().getDouble("governo.x"),
                getConfig().getDouble("governo.y"), getConfig().getDouble("governo.z"));
    }

    private boolean alGoverno(Player p) {
        Location u = ufficioImpostato() ? ufficio() : null;
        double raggio = getConfig().getDouble("governo.raggio", 8);
        if (u != null && u.getWorld().equals(p.getWorld()) && u.distanceSquared(p.getLocation()) <= raggio * raggio) {
            return true;
        }
        Zone zone = getServer().getServicesManager().load(Zone.class);
        String nome = zone == null ? null : zone.nome(p.getLocation());
        return nome != null && nome.equalsIgnoreCase(getConfig().getString("governo.region", "governo"));
    }

    private String indicazione(Player p) {
        Location u = ufficioImpostato() ? ufficio() : null;
        if (u == null || !u.getWorld().equals(p.getWorld())) return "";
        return " (" + Math.round(u.distance(p.getLocation())) + " blocchi, x " + u.getBlockX() + " z " + u.getBlockZ() + ")";
    }

    /** Rinnova quello che e' scaduto (o scade entro un giorno) e ridà le copie perse. */
    private void rinnovo(Player p) {
        Persona x = archivio.di(p.getUniqueId());
        if (x == null) {
            registrazione.apri(p);
            return;
        }
        long ora = System.currentTimeMillis();
        List<Component> elenco = new ArrayList<>();
        for (Documento d : Documento.values()) {
            if (x.scadenza(d) < ora + GIORNO) elenco.add(Testo.t("rinnovo " + d.nome, Testo.VERDE));
            else if (!ha(p, d)) elenco.add(Testo.t("nuova copia " + d.nome, Testo.AZZURRO));
        }
        if (elenco.isEmpty()) {
            p.sendMessage(Testo.msg("i tuoi documenti sono in regola", Testo.VERDE));
            return;
        }
        Scelte.conferma(p, "governo", "visto", Testo.t("ufficio del governo", Testo.ORO), elenco, "conferma", () -> {
            long adesso = System.currentTimeMillis();
            for (Documento d : Documento.values()) {
                if (x.scadenza(d) < adesso + GIORNO) {
                    x.scadenza(d, adesso + durata(d));
                    consegna(p, x, d);
                } else if (!ha(p, d)) {
                    consegna(p, x, d);
                }
            }
            archivio.metti(p.getUniqueId(), x);
            grazia.remove(p.getUniqueId());
            p.sendMessage(Testo.msg("documenti consegnati", Testo.VERDE));
            p.playSound(p.getLocation(), Sound.ENTITY_VILLAGER_YES, 1f, 1f);
        });
    }

    private void giro() {
        long ora = System.currentTimeMillis();
        for (Player p : getServer().getOnlinePlayers()) {
            if (p.isDead() || Percorso.in(p.getUniqueId())) continue;
            InventoryType aperto = p.getOpenInventory().getType();
            boolean libero = aperto == InventoryType.CRAFTING || aperto == InventoryType.CREATIVE;
            Persona x = archivio.di(p.getUniqueId());
            if (x == null) {
                long da = ora - entrati.getOrDefault(p.getUniqueId(), ora - MINUTO);
                // prima lascia finire la scelta del cibo preferito
                boolean pronto = da > 25_000 || da > 6_000
                        && p.getPersistentDataContainer().has(new NamespacedKey("rp", "preferiti"), PersistentDataType.BYTE);
                if (libero && pronto && registrazione.chiusaDa(p) > 15_000 && !interazioni.rapinato(p)) registrazione.apri(p);
                continue;
            }
            if (x.visto > ora) {
                proposto.remove(p.getUniqueId());
                continue;
            }
            if (alGoverno(p)) {
                if (libero && !interazioni.rapinato(p) && proposto.add(p.getUniqueId())) rinnovo(p);
            } else {
                proposto.remove(p.getUniqueId());
                p.sendActionBar(Testo.t("visto scaduto: vai al governo" + indicazione(p), Testo.ROSSO));
            }
        }
    }

    @EventHandler
    public void onEntra(PlayerJoinEvent e) {
        Player p = e.getPlayer();
        entrati.put(p.getUniqueId(), System.currentTimeMillis());
        Persona x = archivio.di(p.getUniqueId());
        if (x == null || x.visto > System.currentTimeMillis()) return;
        if (archivio.espulsi.remove(p.getUniqueId()) != null) {
            archivio.salva();
            grazia.put(p.getUniqueId(), System.currentTimeMillis()
                    + Math.max(1, getConfig().getInt("tempo-per-il-governo-minuti", 10)) * MINUTO);
        }
        getServer().getScheduler().runTaskLater(this, () -> {
            if (!p.isOnline()) return;
            p.showTitle(Title.title(Testo.t("vai al governo!", Testo.ROSSO), Testo.t("devi rifare il visto", NamedTextColor.WHITE)));
            p.sendMessage(Testo.msg("il tuo visto e' scaduto: vai al governo" + indicazione(p), Testo.ROSSO));
        }, 60L);
    }

    @EventHandler
    public void onEsce(PlayerQuitEvent e) {
        entrati.remove(e.getPlayer().getUniqueId());
        proposto.remove(e.getPlayer().getUniqueId());
    }

    @EventHandler
    public void onUsa(PlayerInteractEvent e) {
        if (me.adryh.base.Stati.legato(e.getPlayer())) return;
        if (e.getHand() != EquipmentSlot.HAND || (e.getAction() != Action.RIGHT_CLICK_AIR && e.getAction() != Action.RIGHT_CLICK_BLOCK)
                || !Documento.uno(Oggetti.tipo(e.getItem())) || e.getPlayer().isSneaking()) {
            return;
        }
        String chi = e.getItem().getItemMeta().getPersistentDataContainer().get(titolare, PersistentDataType.STRING);
        if (chi == null) return;
        e.setCancelled(true);
        scheda(e.getPlayer(), UUID.fromString(chi));
    }

    // ------------------------------------------------------------------ comandi

    @Override
    public boolean onCommand(CommandSender s, Command cmd, String label, String[] a) {
        if (cmd.getName().equals("documenti") && a.length == 2 && a[0].equalsIgnoreCase("reset")) {
            Player t = getServer().getPlayerExact(a[1]);
            if (!s.hasPermission("scirocca.admin") || t == null) {
                s.sendMessage(Testo.msg("solo lo staff, su un giocatore online", Testo.ROSSO));
            } else {
                archivio.togli(t.getUniqueId());
                s.sendMessage(Testo.msg("documenti di " + t.getName() + " azzerati", Testo.VERDE));
            }
            return true;
        }
        if (!(s instanceof Player p)) return true;
        switch (cmd.getName()) {
            case "scambio" -> interazioni.risposta(p, a);
            case "governo" -> {
                if (a.length == 1 && a[0].equalsIgnoreCase("qui")) {
                    Location l = p.getLocation();
                    getConfig().set("governo.mondo", l.getWorld().getName());
                    getConfig().set("governo.x", l.getX());
                    getConfig().set("governo.y", l.getY());
                    getConfig().set("governo.z", l.getZ());
                    saveConfig();
                    p.sendMessage(Testo.msg("ufficio del governo messo qui", Testo.VERDE));
                } else {
                    p.sendMessage(Testo.msg("/governo qui", Testo.GRIGIO));
                }
            }
            case "documenti" -> {
                if (archivio.di(p.getUniqueId()) == null) registrazione.apri(p);
                else if (a.length == 1 && a[0].equalsIgnoreCase("rinnova")) visto(p);
                else scheda(p, p.getUniqueId());
            }
            case "visto" -> {
                if (a.length == 0) visto(p);
                else rilascia(p, a[0]);
            }
            default -> {
            }
        }
        return true;
    }

    private void visto(Player p) {
        if (alGoverno(p)) rinnovo(p);
        else p.sendMessage(Testo.msg("devi andare al governo" + indicazione(p), Testo.ROSSO));
    }

    /** Il segretario (o il presidente) rilascia il visto a chi ha davanti. */
    private void rilascia(Player ufficiale, String nome) {
        Player p = getServer().getPlayerExact(nome);
        Persona x = p == null ? null : archivio.di(p.getUniqueId());
        if (!ufficiale.hasPermission("scirocca.admin") && !base.fa(ufficiale, "segretario") && !base.fa(ufficiale, "presidente")) {
            ufficiale.sendMessage(Testo.msg("solo il governo rilascia i visti agli altri", Testo.ROSSO));
        } else if (x == null || !p.equals(ufficiale) && !Scelte.vicini(ufficiale, p)) {
            ufficiale.sendMessage(Testo.msg("deve essere registrato e vicino a te", Testo.ROSSO));
        } else {
            x.visto = System.currentTimeMillis() + durata(Documento.VISTO);
            consegna(p, x, Documento.VISTO);
            archivio.metti(p.getUniqueId(), x);
            grazia.remove(p.getUniqueId());
            p.sendMessage(Testo.msg("hai un nuovo visto", Testo.VERDE));
            ufficiale.sendMessage(Testo.msg("visto rilasciato a " + p.getName(), Testo.VERDE));
        }
    }

    @Override
    public List<String> onTabComplete(CommandSender s, Command cmd, String label, String[] a) {
        if (a.length != 1) return null;
        return switch (cmd.getName()) {
            case "documenti" -> List.of("rinnova", "reset");
            case "governo" -> List.of("qui");
            case "scambio" -> List.of("accetta", "rifiuta");
            default -> null;
        };
    }
}
