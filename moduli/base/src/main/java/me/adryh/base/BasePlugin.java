package me.adryh.base;

import net.kyori.adventure.text.event.ClickEvent;
import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.Bukkit;
import org.bukkit.Sound;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.block.Action;
import org.bukkit.event.inventory.InventoryClickEvent;
import org.bukkit.event.inventory.InventoryCloseEvent;
import org.bukkit.event.inventory.InventoryDragEvent;
import org.bukkit.event.player.PlayerInteractEvent;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.ItemStack;
import org.bukkit.plugin.java.JavaPlugin;

import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.function.Consumer;

/** Base dei plugin di Scirocca: soldi, fatture, POS e menu - @Adryh01 */
public final class BasePlugin extends JavaPlugin implements Listener {
    private static BasePlugin istanza;
    private Banca banca;
    private Fatture fatture;
    private Contanti contanti;
    private Interfaccia interfaccia;
    private Sete sete;
    private Preferiti preferiti;
    private Cassa cassa;
    /** lavoro -> cosa apre il suo POS. */
    private final Map<String, Consumer<Player>> pos = new HashMap<>();

    public static BasePlugin get() {
        return istanza;
    }

    @Override
    public void onEnable() {
        istanza = this;
        saveDefaultConfig();
        aggiornaConfig();
        Menu.carica();
        banca = new Banca(this);
        fatture = new Fatture(this);
        fatture.gestore("listino", (f, cliente) -> List.of());
        getServer().getPluginManager().registerEvents(this, this);
        // il link vero al posto del segnaposto rimasto nei config gia' creati
        if ("da impostare".equals(getConfig().getString("tab.discord"))) {
            getConfig().set("tab.discord", "https://discord.gg/ngCS62CgH");
            saveConfig();
        }
        contanti = new Contanti(this);
        getServer().getPluginManager().registerEvents(contanti, this);
        sete = new Sete(this);
        getServer().getPluginManager().registerEvents(sete, this);
        preferiti = new Preferiti(this);
        getServer().getPluginManager().registerEvents(preferiti, this);
        cassa = new Cassa(this);
        getServer().getPluginManager().registerEvents(cassa, this);
        getServer().getPluginManager().registerEvents(new Domande(this), this);
        interfaccia = new Interfaccia(this);
        getServer().getPluginManager().registerEvents(interfaccia, this);
        getServer().getPluginManager().registerEvents(new Ban(this), this);
    }

    /** Porta nel config gia' creato le novita': 500 euro di partenza, listini e pesi dei nuovi lavori. */
    private void aggiornaConfig() {
        boolean cambiato = false;
        if (!getConfig().isSet("saldo-500")) {
            getConfig().set("saldo-iniziale", 500);
            getConfig().set("saldo-500", true);
            cambiato = true;
        }
        var nuovi = getConfig().getDefaults();
        if (nuovi != null) {
            for (String sezione : new String[]{"listini", "tag.pesi"}) {
                var s = nuovi.getConfigurationSection(sezione);
                if (s == null) continue;
                for (String k : s.getKeys(false)) {
                    if (!getConfig().isSet(sezione + "." + k)) {
                        getConfig().set(sezione + "." + k, s.get(k));
                        cambiato = true;
                    }
                }
            }
        }
        if (cambiato) saveConfig();
    }

    @Override
    public void onDisable() {
        if (interfaccia != null) interfaccia.spegni();
    }

    public Banca banca() {
        return banca;
    }

    /** Vero se ha gia' scelto cibo e bevanda. */
    public boolean preferitiScelti(Player p) {
        return Preferiti.fatto(p);
    }

    public void scegliPreferiti(Player p) {
        preferiti.comando(p);
    }

    /** Ridisegna subito i riquadri di un giocatore. */
    void aggiornaHud(Player p) {
        if (interfaccia != null && p.isOnline()) interfaccia.ridisegna(p);
    }

    /** Staff: grado dato con /staff, permesso scirocca.staff oppure op. */
    public boolean staff(Player p) {
        return p.isOp() || p.hasPermission("scirocca.staff") || interfaccia != null && interfaccia.grado(p) > 0;
    }

    public Contanti contanti() {
        return contanti;
    }

    public Sete sete() {
        return sete;
    }

    public Fatture fatture() {
        return fatture;
    }

    /** Un plugin dice cosa deve aprire il POS per un certo lavoro. */
    public void registraPos(String lavoro, Consumer<Player> apri) {
        pos.put(lavoro, apri);
    }

    // ------------------------------------------------------------------ lavori

    private Occupazioni occupazioni() {
        return getServer().getServicesManager().load(Occupazioni.class);
    }

    public String lavoro(Player p) {
        Occupazioni o = occupazioni();
        return o == null ? "cittadino" : o.lavoro(p.getUniqueId());
    }

    public String nomeLavoro(String id) {
        Occupazioni o = occupazioni();
        return o == null ? id : o.nome(id);
    }

    /** true se fa quel lavoro (o ha il permesso scirocca.lavoro.<id>) ed e' in servizio. */
    public boolean fa(Player p, String lavoro) {
        if (p.hasPermission("scirocca.lavoro." + lavoro)) return true;
        Occupazioni o = occupazioni();
        return o != null && o.lavoro(p.getUniqueId()).equals(lavoro) && o.inServizio(p.getUniqueId());
    }

    // ------------------------------------------------------------------ POS

    Consumer<Player> appPos(Player p) {
        String lavoro = lavoro(p);
        Consumer<Player> app = pos.get(lavoro);
        if (app == null) {
            List<Listino.Voce> voci = Listino.daConfig(this, lavoro);
            if (!voci.isEmpty()) app = v -> Listino.vendi(v, "pos " + nomeLavoro(lavoro), "listino", voci);
        }
        return app != null && fa(p, lavoro) ? app : null;
    }

    /** Mette il POS in mano (se non ce l'ha gia' nell'inventario lo crea). */
    public void daiPos(Player p) {
        int slot = -1;
        ItemStack[] cose = p.getInventory().getContents();
        for (int i = 0; i < cose.length; i++) if ("pos".equals(Oggetti.tipo(cose[i]))) slot = i;
        ItemStack item = slot < 0 ? Oggetti.attrezzo("pos", Testo.t("pos", Testo.AZZURRO),
                Testo.t("click destro per incassare", Testo.GRIGIO)) : cose[slot];
        if (slot >= 0) p.getInventory().setItem(slot, null);
        ItemStack inMano = p.getInventory().getItemInMainHand();
        p.getInventory().setItemInMainHand(item);
        if (!inMano.getType().isAir()) Fatture.dai(p, inMano);
    }

    // ------------------------------------------------------------------ eventi

    @EventHandler
    public void onUsa(PlayerInteractEvent e) {
        if (me.adryh.base.Stati.legato(e.getPlayer())) return;
        if (e.getHand() != EquipmentSlot.HAND || (e.getAction() != Action.RIGHT_CLICK_AIR && e.getAction() != Action.RIGHT_CLICK_BLOCK)) {
            return;
        }
        String tipo = Oggetti.tipo(e.getItem());
        Player p = e.getPlayer();
        if ("pos".equals(tipo)) {
            e.setCancelled(true);
            Consumer<Player> app = appPos(p);
            p.playSound(p.getLocation(), Sound.BLOCK_NOTE_BLOCK_BIT, 0.8f, 1.8f);
            if (app != null) app.accept(p);
            else p.sendMessage(Testo.msg("il pos funziona solo in servizio e col lavoro giusto", Testo.ROSSO));
        } else if ("fattura".equals(tipo)) {
            e.setCancelled(true);
            Fattura f = fatture.da(e.getItem());
            if (f != null && fatture.per(f.id, p) != null) fatture.apri(p, f);
            else {
                p.getInventory().setItemInMainHand(null);
                p.sendMessage(Testo.msg("fattura scaduta", Testo.ROSSO));
            }
        }
    }

    @EventHandler
    public void onClick(InventoryClickEvent e) {
        if (!(e.getView().getTopInventory().getHolder() instanceof Menu m)) return;
        e.setCancelled(true);
        if (!(e.getWhoClicked() instanceof Player p) || e.getClickedInventory() != e.getView().getTopInventory()) return;
        int slot = e.getSlot();
        var tipo = e.getClick();
        // al tick dopo: aprire o chiudere menu dentro l'evento di click rompe l'inventario
        Bukkit.getScheduler().runTask(this, () -> {
            if (p.getOpenInventory().getTopInventory().getHolder() == m) m.clic(p, slot, tipo);
        });
    }

    @EventHandler
    public void onTrascina(InventoryDragEvent e) {
        if (e.getView().getTopInventory().getHolder() instanceof Menu) e.setCancelled(true);
    }

    @EventHandler
    public void onChiudi(InventoryCloseEvent e) {
        if (e.getInventory().getHolder() instanceof Menu m) m.chiuso();
    }

    @EventHandler
    public void onEntra(PlayerJoinEvent e) {
        getServer().getScheduler().runTaskLater(this, () -> fatture.ricorda(e.getPlayer()), 60L);
    }

    // ------------------------------------------------------------------ comandi

    @Override
    public boolean onCommand(CommandSender s, Command cmd, String label, String[] a) {
        if (cmd.getName().equals("acqua")) return sete.comando(s, a);
        if (cmd.getName().equals("urla") || cmd.getName().equals("sussurra")) return interfaccia.comandoVoce(s, cmd.getName(), a);
        if (cmd.getName().equals("giubbotto") || cmd.getName().equals("passamontagna")) return Vestiti.comando(s, cmd.getName(), a);
        if (cmd.getName().equals("staff")) return interfaccia.comandoStaff(s, a);
        if (cmd.getName().equals("cassa")) {
            if (s instanceof Player p) cassa.comando(p, a);
            return true;
        }
        if (cmd.getName().equals("preferiti")) {
            if (s instanceof Player p) preferiti.comando(p);
            return true;
        }
        if (cmd.getName().equals("discord")) {
            String link = getConfig().getString("tab.discord", "da impostare");
            s.sendMessage(Testo.msg("discord: ", Testo.AZZURRO).append(Testo.n(link, NamedTextColor.WHITE)
                    .clickEvent(link.startsWith("http") ? ClickEvent.openUrl(link) : null)));
            return true;
        }
        if (cmd.getName().equals("soldiadmin")) {
            Player t = a.length == 3 ? getServer().getPlayerExact(a[1]) : null;
            double v = a.length == 3 ? numero(a[2]) : 0;
            if (t == null || v <= 0 || !(a[0].equals("dai") || a[0].equals("togli"))) {
                s.sendMessage(Testo.msg("uso: /soldiadmin dai|togli <giocatore> <euro>", Testo.GRIGIO));
                return true;
            }
            if (a[0].equals("dai")) banca.versa(t.getUniqueId(), v);
            else banca.preleva(t.getUniqueId(), v);
            s.sendMessage(Testo.msg("saldo di " + t.getName() + ": ", Testo.VERDE).append(Testo.n(Testo.euro(banca.saldo(t.getUniqueId())), Testo.ORO)));
            return true;
        }
        if (!(s instanceof Player p)) return true;
        switch (cmd.getName()) {
            case "soldi" -> p.sendMessage(Testo.msg("saldo in banca: ", NamedTextColor.WHITE)
                    .append(Testo.n(Testo.euro(banca.saldo(p.getUniqueId())), Testo.ORO)));
            case "paga" -> {
                Player t = a.length == 2 ? getServer().getPlayerExact(a[0]) : null;
                double v = a.length == 2 ? numero(a[1]) : 0;
                if (t == null || t.equals(p) || v < 0.01 || !Scelte.vicini(p, t)) {
                    p.sendMessage(Testo.msg("uso: /paga <giocatore vicino> <euro>", Testo.GRIGIO));
                } else if (!banca.preleva(p.getUniqueId(), v)) {
                    p.sendMessage(Testo.msg("soldi insufficienti", Testo.ROSSO));
                } else {
                    banca.versa(t.getUniqueId(), v);
                    p.sendMessage(Testo.msg("hai pagato " + t.getName() + " ", Testo.VERDE).append(Testo.n(Testo.euro(v), Testo.ORO)));
                    t.sendMessage(Testo.msg("hai ricevuto da " + p.getName() + " ", Testo.VERDE).append(Testo.n(Testo.euro(v), Testo.ORO)));
                }
            }
            case "fattura" -> {
                if (a.length == 2 && a[0].equals("paga")) {
                    Fattura f = fatture.per(a[1], p);
                    if (f != null) fatture.apri(p, f);
                    else p.sendMessage(Testo.msg("fattura inesistente o scaduta", Testo.ROSSO));
                } else if (a.length == 2 && a[0].equals("rifiuta")) {
                    fatture.rifiuta(p, a[1]);
                } else {
                    fatture.ricorda(p);
                }
            }
            case "contanti" -> {
                Player t = a.length == 2 ? getServer().getPlayerExact(a[0]) : null;
                double v = a.length == 2 ? numero(a[1]) : 0;
                if (a.length == 0) {
                    p.sendMessage(Testo.msg("contanti: ", NamedTextColor.WHITE)
                            .append(Testo.n(Testo.euro(contanti.saldo(p.getUniqueId())), Testo.ORO)));
                } else if (t == null || t.equals(p) || v < 5 || v % 5 != 0 || !Scelte.vicini(p, t)) {
                    p.sendMessage(Testo.msg("uso: /contanti <giocatore vicino> <euro a multipli di 5>", Testo.GRIGIO));
                } else if (!contanti.togli(p.getUniqueId(), v)) {
                    p.sendMessage(Testo.msg("servono banconote a sufficienza (multipli di 5)", Testo.ROSSO));
                } else {
                    contanti.aggiungi(t.getUniqueId(), v);
                    p.sendMessage(Testo.msg("hai dato a " + t.getName() + " ", Testo.VERDE).append(Testo.n(Testo.euro(v), Testo.ORO)));
                    t.sendMessage(Testo.msg("hai ricevuto da " + p.getName() + " ", Testo.VERDE).append(Testo.n(Testo.euro(v), Testo.ORO)));
                }
            }
            case "pos" -> {
                if (appPos(p) != null) daiPos(p);
                else p.sendMessage(Testo.msg("il pos e' per chi e' in servizio in un lavoro che incassa", Testo.ROSSO));
            }
            default -> {
            }
        }
        return true;
    }

    private static double numero(String s) {
        try {
            double v = Double.parseDouble(s.replace(',', '.'));
            return Double.isFinite(v) && v > 0 && v < 1e9 ? v : 0;
        } catch (NumberFormatException e) {
            return 0;
        }
    }
}
