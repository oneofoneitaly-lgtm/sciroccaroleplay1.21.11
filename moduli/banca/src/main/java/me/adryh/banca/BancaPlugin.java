package me.adryh.banca;

import me.adryh.base.BasePlugin;
import me.adryh.base.Menu;
import me.adryh.base.Oggetti;
import me.adryh.base.Scelte;
import me.adryh.base.Testo;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.title.Title;
import org.bukkit.Location;
import org.bukkit.NamespacedKey;
import org.bukkit.Sound;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.entity.Entity;
import org.bukkit.entity.Interaction;
import org.bukkit.entity.ItemDisplay;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerInteractEntityEvent;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.util.Transformation;
import org.bukkit.util.Vector;
import org.joml.Quaternionf;
import org.joml.Vector3f;

import java.time.LocalDate;
import java.time.format.DateTimeFormatter;
import java.util.List;
import java.util.UUID;

/** Banca: contratto, carta di credito con PIN e sportelli ATM - @Adryh01 */
public final class BancaPlugin extends JavaPlugin implements Listener {
    private BasePlugin base;
    private Carte carte;
    private Atm atm;
    private NamespacedKey chiaveAtm, titolare, serie;

    @Override
    public void onEnable() {
        saveDefaultConfig();
        base = BasePlugin.get();
        carte = new Carte(this);
        atm = new Atm(base, carte);
        chiaveAtm = new NamespacedKey(this, "atm");
        titolare = new NamespacedKey(this, "titolare");
        serie = new NamespacedKey(this, "serie");
        getServer().getPluginManager().registerEvents(this, this);
    }

    // ------------------------------------------------------------------ carta e contratto

    private ItemStack carta(Player p) {
        UUID id = p.getUniqueId();
        Tipo tipo = Tipo.da(carte.tipo(id));
        ItemStack item = Oggetti.attrezzo("carta", Testo.t("carta " + tipo.id, tipo.colore),
                Testo.t("intestata a ", Testo.GRIGIO).append(Testo.n(p.getName(), NamedTextColor.WHITE)),
                Testo.n(carte.numero(id), Testo.GRIGIO),
                Testo.t("click destro su un atm", Testo.VERDE));
        ItemMeta m = item.getItemMeta();
        m.setItemModel(new NamespacedKey("rp", tipo.modello));
        m.getPersistentDataContainer().set(titolare, PersistentDataType.STRING, id.toString());
        m.getPersistentDataContainer().set(serie, PersistentDataType.INTEGER, carte.serie(id));
        item.setItemMeta(m);
        return item;
    }

    private ItemStack contratto(Player p, String banchiere) {
        UUID id = p.getUniqueId();
        return Oggetti.icona("contratto", Testo.t("contratto con la banca", Testo.ORO),
                Testo.t("banca scirocca - conto " + carte.tipo(id), Tipo.da(carte.tipo(id)).colore),
                Testo.t("intestatario: ", Testo.GRIGIO).append(Testo.n(p.getName(), NamedTextColor.WHITE)),
                Testo.t("carta: ", Testo.GRIGIO).append(Testo.n(carte.numero(id), NamedTextColor.WHITE)),
                Testo.t("pin: ", Testo.GRIGIO).append(Testo.n(carte.pin(id), Testo.ORO)),
                Testo.t("firmato il " + LocalDate.now().format(DateTimeFormatter.ofPattern("dd/MM/yyyy")), Testo.GRIGIO),
                Testo.t("per la banca: ", Testo.GRIGIO).append(Testo.n(banchiere, NamedTextColor.WHITE)));
    }

    /** Apre (o rinnova) il conto: nuova carta, nuovo PIN e contratto. */
    private void consegna(Player p, String banchiere, Tipo tipo) {
        carte.nuova(p.getUniqueId(), tipo.id);
        for (ItemStack item : List.of(carta(p), contratto(p, banchiere))) {
            p.getInventory().addItem(item).values().forEach(r -> p.getWorld().dropItemNaturally(p.getLocation(), r));
        }
        String pin = carte.pin(p.getUniqueId());
        p.sendMessage(Testo.msg("il tuo pin e' ", Testo.AZZURRO).append(Testo.n(pin, Testo.ORO))
                .append(Testo.t(" (lo trovi anche sul contratto)", Testo.GRIGIO)));
        p.showTitle(Title.title(Testo.t("banca scirocca", Testo.AZZURRO),
                Testo.t("il tuo pin: ", NamedTextColor.WHITE).append(Testo.n(pin, Testo.ORO))));
        p.playSound(p.getLocation(), Sound.ENTITY_PLAYER_LEVELUP, 0.8f, 1.4f);
    }

    @EventHandler
    public void onEntra(PlayerJoinEvent e) {
        Player p = e.getPlayer();
        if (carte.esiste(p.getUniqueId())) return;
        getServer().getScheduler().runTaskLater(this, () -> {
            if (p.isOnline() && !carte.esiste(p.getUniqueId())) consegna(p, "primo accesso", Tipo.BASE);
        }, 50L);
    }

    // ------------------------------------------------------------------ il banchiere

    private boolean banchiere(Player p) {
        return p.hasPermission("scirocca.admin") || base.fa(p, "banca");
    }

    private int prezzo(Tipo t) {
        return Math.max(0, getConfig().getInt("conti." + t.id, t.prezzo));
    }

    /** Il cliente sceglie il conto tra quattro schede, poi firma il contratto e paga. */
    private void proponi(Player banchiere, Player cliente) {
        Menu m = new Menu("conto", "");
        Tipo[] tipi = Tipo.values();
        for (int i = 0; i < tipi.length; i++) {
            Tipo t = tipi[i];
            Component nome = Testo.t("conto " + t.id, t.colore);
            Component costo = Testo.t("costo: ", Testo.GRIGIO).append(Testo.n(Testo.euro(prezzo(t)), Testo.ORO));
            List<Integer> caselle = m.zona("s" + i);
            for (int k = 0; k < caselle.size(); k++) {
                ItemStack icona = k == 4 ? Oggetti.icona("grande_" + t.modello, nome, costo) : Oggetti.vuoto(nome, costo);
                m.metti(caselle.get(k), icona, c -> firma(banchiere, cliente, t));
            }
        }
        banchiere.sendMessage(Testo.msg(cliente.getName() + " sta scegliendo il conto", Testo.VERDE));
        m.apri(cliente);
    }

    private void firma(Player banchiere, Player cliente, Tipo t) {
        int costo = prezzo(t);
        List<Component> righe = List.of(
                Testo.t("conto con carta di credito e pin", Testo.GRIGIO),
                Testo.t("costo: ", Testo.GRIGIO).append(Testo.n(Testo.euro(costo), Testo.ORO))
                        .append(Testo.t(" dal tuo conto", Testo.GRIGIO)),
                Testo.t("le carte di prima non valgono piu'", Testo.GRIGIO),
                Testo.t("banchiere: ", Testo.GRIGIO).append(Testo.n(banchiere.getName(), NamedTextColor.WHITE)));
        Scelte.conferma(cliente, "contratto", "contratto", Testo.t("contratto conto " + t.id, t.colore), righe,
                "firma e paga " + Testo.euro(costo), () -> {
                    if (costo > 0 && !base.banca().preleva(cliente.getUniqueId(), costo)) {
                        cliente.sendMessage(Testo.msg("non hai abbastanza soldi in banca", Testo.ROSSO));
                        return;
                    }
                    consegna(cliente, banchiere.getName(), t);
                    if (banchiere.isOnline()) {
                        banchiere.sendMessage(Testo.msg(cliente.getName() + " ha aperto il conto " + t.id, Testo.VERDE));
                    }
                });
    }

    // ------------------------------------------------------------------ sportelli

    private void piazza(Player p) {
        Location l = p.getLocation();
        float yaw = Math.round(l.getYaw() / 90) * 90f + 180;        // il fronte guarda chi lo piazza
        Location centro = l.clone().add(new Vector(-Math.sin(Math.toRadians(l.getYaw())), 0,
                Math.cos(Math.toRadians(l.getYaw()))).multiply(2));
        centro = new Location(l.getWorld(), Math.floor(centro.getX()) + 0.5, l.getBlockY(), Math.floor(centro.getZ()) + 0.5, yaw, 0);
        String id = UUID.randomUUID().toString();
        centro.getWorld().spawn(centro, ItemDisplay.class, d -> {
            d.setItemStack(Oggetti.icona("atm", null));
            d.setTransformation(new Transformation(new Vector3f(0, 0.5f, 0), new Quaternionf(),
                    new Vector3f(1f, 1f, 1f), new Quaternionf()));
            d.getPersistentDataContainer().set(chiaveAtm, PersistentDataType.STRING, id);
        });
        centro.getWorld().spawn(centro, Interaction.class, i -> {
            i.setInteractionWidth(1.05f);
            i.setInteractionHeight(2f);
            i.setResponsive(true);
            i.getPersistentDataContainer().set(chiaveAtm, PersistentDataType.STRING, id);
        });
        p.sendMessage(Testo.msg("atm piazzato", Testo.VERDE));
    }

    private void rimuovi(Player p) {
        String id = null;
        double migliore = 25;
        for (Entity e : p.getNearbyEntities(5, 4, 5)) {
            String s = e.getPersistentDataContainer().get(chiaveAtm, PersistentDataType.STRING);
            if (s != null && e.getLocation().distanceSquared(p.getLocation()) < migliore) {
                migliore = e.getLocation().distanceSquared(p.getLocation());
                id = s;
            }
        }
        if (id == null) {
            p.sendMessage(Testo.msg("nessun atm vicino", Testo.ROSSO));
            return;
        }
        for (Entity e : p.getNearbyEntities(8, 6, 8)) {
            if (id.equals(e.getPersistentDataContainer().get(chiaveAtm, PersistentDataType.STRING))) e.remove();
        }
        p.sendMessage(Testo.msg("atm rimosso", Testo.VERDE));
    }

    @EventHandler(ignoreCancelled = true)
    public void onAtm(PlayerInteractEntityEvent e) {
        if (me.adryh.base.Stati.legato(e.getPlayer())) return;
        if (!(e.getRightClicked() instanceof Interaction i)
                || !i.getPersistentDataContainer().has(chiaveAtm, PersistentDataType.STRING)) return;
        e.setCancelled(true);
        if (e.getHand() != EquipmentSlot.HAND) return;
        Player p = e.getPlayer();
        ItemStack item = p.getInventory().getItemInMainHand();
        if (!"carta".equals(Oggetti.tipo(item))) {
            p.sendMessage(Testo.msg("tieni in mano la carta di credito", Testo.ROSSO));
            return;
        }
        var dati = item.getItemMeta().getPersistentDataContainer();
        String chi = dati.get(titolare, PersistentDataType.STRING);
        if (chi == null) return;
        UUID id = UUID.fromString(chi);
        if (dati.getOrDefault(serie, PersistentDataType.INTEGER, 0) != carte.serie(id)) {
            p.sendMessage(Testo.msg("carta annullata", Testo.ROSSO));
        } else if (carte.bloccata(id)) {
            p.sendMessage(Testo.msg("carta bloccata: rivolgiti al banchiere", Testo.ROSSO));
        } else {
            p.playSound(i.getLocation(), Sound.BLOCK_IRON_TRAPDOOR_CLOSE, 0.7f, 1.8f);
            atm.apri(p, id);
        }
    }

    // ------------------------------------------------------------------ comandi

    @Override
    public boolean onCommand(CommandSender s, Command cmd, String label, String[] a) {
        if (!(s instanceof Player p)) return true;
        if (cmd.getName().equals("atm")) {
            if (a.length == 1 && a[0].equalsIgnoreCase("piazza")) piazza(p);
            else if (a.length == 1 && a[0].equalsIgnoreCase("rimuovi")) rimuovi(p);
            else p.sendMessage(Testo.msg("/atm piazza | rimuovi", Testo.GRIGIO));
        } else if (!banchiere(p)) {
            p.sendMessage(Testo.msg("solo il banchiere in servizio puo' aprire i conti", Testo.ROSSO));
        } else {
            Scelte.giocatore(p, "cliente", cliente -> {
                p.closeInventory();
                proponi(p, cliente);
            });
        }
        return true;
    }

    @Override
    public List<String> onTabComplete(CommandSender s, Command cmd, String label, String[] a) {
        return cmd.getName().equals("atm") && a.length == 1 ? List.of("piazza", "rimuovi") : List.of();
    }
}
