package me.adryh.giustizia;

import me.adryh.base.Anagrafe;
import me.adryh.base.BasePlugin;
import me.adryh.base.Menu;
import me.adryh.base.Oggetti;
import me.adryh.base.Prigioni;
import me.adryh.base.Stati;
import me.adryh.base.Testo;
import me.adryh.base.Vestiti;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.Sound;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.block.Action;
import org.bukkit.event.player.PlayerInteractEntityEvent;
import org.bukkit.event.player.PlayerInteractEvent;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.ItemFlag;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.java.JavaPlugin;

import java.io.File;
import java.io.IOException;
import java.time.LocalDate;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/** Il lavoro della giustizia: sentenze del giudice, fedina penale, istanze degli avvocati - @Adryh01 */
public final class GiustiziaPlugin extends JavaPlugin implements Listener {
    private static final int[] PENE = {5, 15, 30, 60};
    private static final int[] MULTE = {100, 500, 1000, 5000};
    private static final String[] CODICE = {"furto:5-15 minuti, multa 100", "aggressione:10 minuti, multa 500",
            "rapina:30 minuti, multa 1000", "omicidio:60 minuti, multa 5000", "resistenza:10 minuti, multa 500",
            "porto d'armi abusivo:20 minuti, multa 1000", "guida pericolosa:multa 500"};

    private final Map<UUID, Long> clic = new HashMap<>();
    private BasePlugin base;
    private File archivio;
    private YamlConfiguration fedine;

    @Override
    public void onEnable() {
        base = BasePlugin.get();
        archivio = new File(getDataFolder(), "fedine.yml");
        fedine = YamlConfiguration.loadConfiguration(archivio);
        getServer().getPluginManager().registerEvents(this, this);
    }

    private boolean giudice(Player p) {
        return p.hasPermission("scirocca.admin") || base.fa(p, "giudice");
    }

    private boolean avvocato(Player p) {
        return base.fa(p, "avvocato");
    }

    private boolean forze(Player p) {
        return base.fa(p, "polizia") || base.fa(p, "carabinieri") || base.fa(p, "finanza") || base.fa(p, "militare");
    }

    private String nome(Player p) {
        if (Vestiti.coperto(p)) return "anonimo";
        Anagrafe a = getServer().getServicesManager().load(Anagrafe.class);
        String[] d = a == null ? null : a.dati(p.getUniqueId());
        return d == null ? p.getName() : d[0];
    }

    private void annota(Player su, String riga) {
        String chiave = su.getUniqueId().toString();
        List<String> righe = new ArrayList<>(fedine.getStringList(chiave));
        righe.add(LocalDate.now().format(DateTimeFormatter.ofPattern("dd/MM/yyyy")) + " " + riga);
        fedine.set(chiave, righe);
        try {
            fedine.save(archivio);
        } catch (IOException e) {
            getLogger().warning("fedine.yml non salvato: " + e.getMessage());
        }
    }

    private void aTutti(Player vicino, Component messaggio) {
        for (Player p : vicino.getWorld().getPlayers()) {
            if (p.getLocation().distanceSquared(vicino.getLocation()) < 900) p.sendMessage(messaggio);
        }
    }

    // ------------------------------------------------------------------ oggetti

    private static ItemStack attrezzo(String tipo, String nome, String... righe) {
        ItemStack item = new ItemStack(Material.PAPER);
        ItemMeta m = item.getItemMeta();
        m.setItemModel(new NamespacedKey("rp", tipo));
        m.setMaxStackSize(1);
        m.displayName(Testo.t(nome, Testo.ORO));
        m.lore(Arrays.stream(righe).<Component>map(r -> Testo.t(r, Testo.GRIGIO)).toList());
        m.addItemFlags(ItemFlag.values());
        m.getPersistentDataContainer().set(new NamespacedKey("rp", "oggetto"), PersistentDataType.STRING, tipo);
        item.setItemMeta(m);
        return item;
    }

    private boolean nuovoClic(Player p) {
        long ora = System.currentTimeMillis();
        Long u = clic.get(p.getUniqueId());
        if (u != null && ora - u < 600) return false;
        clic.put(p.getUniqueId(), ora);
        return true;
    }

    @EventHandler(priority = EventPriority.LOW)
    public void onUsa(PlayerInteractEvent e) {
        Player p = e.getPlayer();
        if (Stati.legato(p) || e.getHand() != EquipmentSlot.HAND
                || (e.getAction() != Action.RIGHT_CLICK_AIR && e.getAction() != Action.RIGHT_CLICK_BLOCK)) return;
        String tipo = Oggetti.tipo(e.getItem());
        if (tipo == null) return;
        switch (tipo) {
            case "martello_giudice" -> {
                e.setCancelled(true);
                if (!giudice(p) || !nuovoClic(p)) return;
                p.getWorld().playSound(p.getLocation(), Sound.BLOCK_WOOD_BREAK, 2f, 0.6f);
                aTutti(p, Testo.prefisso().append(Testo.t("il giudice ", Testo.GRIGIO)).append(Testo.n(nome(p), NamedTextColor.WHITE))
                        .append(Testo.t(" batte il martello: silenzio in aula!", Testo.ORO)));
            }
            case "codice_penale" -> {
                e.setCancelled(true);
                codice(p);
            }
            case "fascicolo" -> {
                e.setCancelled(true);
                p.sendMessage(Testo.msg("usa il fascicolo con il tasto destro su una persona", Testo.GRIGIO));
            }
            default -> { }
        }
    }

    @EventHandler(priority = EventPriority.LOW)
    public void onSu(PlayerInteractEntityEvent e) {
        Player p = e.getPlayer();
        if (e.isCancelled() || e.getHand() != EquipmentSlot.HAND || Stati.legato(p)) return;
        String tipo = Oggetti.tipo(p.getInventory().getItemInMainHand());
        if (!("martello_giudice".equals(tipo) || "fascicolo".equals(tipo))) return;
        if (!(e.getRightClicked() instanceof Player altro) || altro.hasMetadata("NPC")) return;
        e.setCancelled(true);
        if (!nuovoClic(p)) return;
        if (tipo.equals("fascicolo")) {
            if (giudice(p) || avvocato(p) || forze(p)) fascicolo(p, altro);
            else p.sendMessage(Testo.msg("non puoi aprire fascicoli", Testo.ROSSO));
        } else if (giudice(p)) {
            sentenza(p, altro);
        } else {
            p.sendMessage(Testo.msg("solo un giudice in servizio", Testo.ROSSO));
        }
    }

    // ------------------------------------------------------------------ menu

    private static void chiudi(Menu m, Player p) {
        m.metti(m.casella("chiudi"), Oggetti.icona("btn_x", Testo.t("chiudi", Testo.ROSSO)), c -> p.closeInventory());
    }

    private static ItemStack voce(String titolo, String... righe) {
        ItemStack i = Oggetti.icona("btn_info", Testo.t(titolo, NamedTextColor.WHITE));
        ItemMeta m = i.getItemMeta();
        m.lore(Arrays.stream(righe).<Component>map(r -> Testo.t(r, Testo.GRIGIO)).toList());
        i.setItemMeta(m);
        return i;
    }

    private void codice(Player p) {
        Menu m = new Menu("elenco28", "codice penale");
        List<Integer> posti = m.zona("elenco");
        for (int i = 0; i < CODICE.length; i++) {
            String[] r = CODICE[i].split(":");
            m.metti(posti.get(7 + i), voce(r[0], r[1]));
        }
        chiudi(m, p);
        m.apri(p);
    }

    private void fascicolo(Player p, Player su) {
        Menu m = new Menu("elenco28", "fascicolo");
        List<Integer> posti = m.zona("elenco");
        List<String> righe = fedine.getStringList(su.getUniqueId().toString());
        if (righe.isEmpty()) m.metti(posti.get(10), voce("fedina pulita", "nessuna condanna"));
        for (int i = 0; i < Math.min(righe.size(), posti.size()); i++) {
            String riga = righe.get(righe.size() - 1 - i);
            m.metti(posti.get(i), voce("sentenza " + (righe.size() - i), riga));
        }
        chiudi(m, p);
        m.apri(p);
        p.sendMessage(Testo.msg("fascicolo di ", Testo.GRIGIO).append(Testo.n(nome(su), NamedTextColor.WHITE)));
    }

    private void sentenza(Player giudice, Player imputato) {
        if (giudice.equals(imputato)) return;
        Menu m = new Menu("elenco28", "sentenza");
        List<Integer> posti = m.zona("elenco");
        m.metti(posti.get(3), voce("assolvi", "innocente: se e' in cella esce"), c -> {
            giudice.closeInventory();
            if (!vale(giudice, imputato)) return;
            Prigioni carceri = getServer().getServicesManager().load(Prigioni.class);
            if (carceri != null && carceri.detenuto(imputato.getUniqueId())) carceri.scarcera(imputato);
            annota(imputato, "assolto");
            aTutti(giudice, Testo.msg("sentenza: ", Testo.ORO).append(Testo.n(nome(imputato), NamedTextColor.WHITE))
                    .append(Testo.t(" e' assolto", Testo.VERDE)));
        });
        for (int i = 0; i < PENE.length; i++) {
            int minuti = PENE[i];
            m.metti(posti.get(8 + i), voce(minuti + " minuti di carcere", "va in una cella a caso"), c -> {
                giudice.closeInventory();
                if (!vale(giudice, imputato)) return;
                Prigioni carceri = getServer().getServicesManager().load(Prigioni.class);
                if (carceri == null || !carceri.arresta("giudice " + nome(giudice), imputato, minuti, "sentenza del tribunale")) {
                    giudice.sendMessage(Testo.msg("non ci sono celle impostate", Testo.ROSSO));
                    return;
                }
                annota(imputato, "condannato a " + minuti + " minuti");
                aTutti(giudice, Testo.msg("sentenza: ", Testo.ORO).append(Testo.n(nome(imputato), NamedTextColor.WHITE))
                        .append(Testo.t(" condannato a " + minuti + " minuti", Testo.ROSSO)));
            });
        }
        for (int i = 0; i < MULTE.length; i++) {
            int euro = MULTE[i];
            m.metti(posti.get(15 + i), voce("multa di " + euro + " euro", "presa dal conto in banca"), c -> {
                giudice.closeInventory();
                if (!vale(giudice, imputato)) return;
                if (!base.banca().preleva(imputato.getUniqueId(), euro)) {
                    giudice.sendMessage(Testo.msg("non ha abbastanza soldi in banca", Testo.ROSSO));
                    return;
                }
                base.fatture().accredita("giustizia", euro, "multa del tribunale");
                annota(imputato, "multato di " + euro + " euro");
                aTutti(giudice, Testo.msg("sentenza: ", Testo.ORO).append(Testo.n(nome(imputato), NamedTextColor.WHITE))
                        .append(Testo.t(" multato di " + euro + " euro", Testo.ROSSO)));
            });
        }
        chiudi(m, giudice);
        m.apri(giudice);
    }

    /** Il menu puo' restare aperto: si ricontrolla al momento del clic. */
    private boolean vale(Player giudice, Player imputato) {
        if (imputato.isOnline() && giudice(giudice) && !Stati.legato(giudice)) return true;
        giudice.sendMessage(Testo.msg("non puoi emettere la sentenza adesso", Testo.ROSSO));
        return false;
    }

    // ------------------------------------------------------------------ comandi

    @Override
    public boolean onCommand(CommandSender s, Command cmd, String label, String[] a) {
        if (!(s instanceof Player p)) return true;
        switch (cmd.getName()) {
            case "fedina" -> {
                List<String> righe = fedine.getStringList(p.getUniqueId().toString());
                if (righe.isEmpty()) p.sendMessage(Testo.msg("fedina pulita", Testo.VERDE));
                else righe.forEach(r -> p.sendMessage(Testo.msg(r, Testo.ORO)));
            }
            case "istanza" -> {
                Player t = a.length == 1 ? getServer().getPlayerExact(a[0]) : null;
                if (!avvocato(p)) p.sendMessage(Testo.msg("solo un avvocato in servizio", Testo.ROSSO));
                else if (t == null) p.sendMessage(Testo.msg("/istanza <detenuto>", Testo.GRIGIO));
                else {
                    List<Player> giudici = getServer().getOnlinePlayers().stream().map(Player.class::cast)
                            .filter(q -> base.fa(q, "giudice")).toList();
                    giudici.forEach(q -> q.sendMessage(Testo.msg("istanza dell'avvocato ", Testo.ORO).append(Testo.n(nome(p), NamedTextColor.WHITE))
                            .append(Testo.t(" per ", Testo.ORO)).append(Testo.n(nome(t), NamedTextColor.WHITE))));
                    p.sendMessage(Testo.msg(giudici.isEmpty() ? "nessun giudice in servizio" : "istanza inviata ai giudici",
                            giudici.isEmpty() ? Testo.ROSSO : Testo.VERDE));
                }
            }
            default -> {
                if (!giudice(p) && !avvocato(p)) {
                    p.sendMessage(Testo.msg("solo giudici e avvocati in servizio", Testo.ROSSO));
                    return true;
                }
                List<ItemStack> roba = new ArrayList<>();
                if (giudice(p)) roba.add(attrezzo("martello_giudice", "martelletto del giudice",
                        "tasto destro su una persona: sentenza.", "tasto destro in aria: silenzio in aula."));
                roba.add(attrezzo("fascicolo", "fascicolo", "tasto destro su una persona:", "la sua fedina penale."));
                roba.add(attrezzo("codice_penale", "codice penale", "tasto destro: reati e pene."));
                for (ItemStack cosa : roba) {
                    boolean ha = Arrays.stream(p.getInventory().getContents()).anyMatch(i -> Oggetti.tipo(cosa).equals(Oggetti.tipo(i)));
                    if (!ha) p.getInventory().addItem(cosa).values().forEach(r -> p.getWorld().dropItem(p.getLocation(), r));
                }
                p.sendMessage(Testo.msg("hai i tuoi attrezzi", Testo.VERDE));
            }
        }
        return true;
    }
}
