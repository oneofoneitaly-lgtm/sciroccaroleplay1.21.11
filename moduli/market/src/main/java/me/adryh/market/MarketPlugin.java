package me.adryh.market;

import me.adryh.base.BasePlugin;
import me.adryh.base.Menu;
import me.adryh.base.Oggetti;
import me.adryh.base.Punti;
import me.adryh.base.Stati;
import me.adryh.base.Testo;
import me.adryh.base.Utensili;
import me.adryh.tutorial.TutorialPlugin;
import me.adryh.veicoli.Veicolo;
import me.adryh.veicoli.VeicoloClickEvent;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.Sound;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.entity.Display;
import org.bukkit.entity.Entity;
import org.bukkit.entity.Player;
import org.bukkit.entity.TextDisplay;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerInteractEntityEvent;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.potion.PotionEffect;
import org.bukkit.potion.PotionEffectType;
import org.bukkit.scheduler.BukkitRunnable;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.function.BooleanSupplier;

/** Il market (NPC) e gli oggetti utili: corda, pinze, coltello, kit riparazione - @Adryh01 */
public final class MarketPlugin extends JavaPlugin implements Listener {
    private static final Map<String, Double> PREZZI = new LinkedHashMap<>();

    static {
        PREZZI.put("corda", 15.0);
        PREZZI.put("coltello", 30.0);
        PREZZI.put("pinze", 25.0);
        PREZZI.put("tanica_vuota", 20.0);
        PREZZI.put("annaffiatoio", 18.0);
        PREZZI.put("cassetta", 120.0);
    }

    private static final long LEGATO_MASSIMO = 5 * 60_000L;

    private BasePlugin base;
    private TutorialPlugin tutorial;
    private Punti punti;
    /** legato con la corda -> quando si scioglie da solo. */
    private final Map<UUID, Long> legati = new HashMap<>();
    private final Map<UUID, Boolean> occupati = new HashMap<>();

    @Override
    public void onEnable() {
        base = BasePlugin.get();
        tutorial = JavaPlugin.getPlugin(TutorialPlugin.class);
        punti = new Punti(this, "market.yml", this::crea);
        getServer().getPluginManager().registerEvents(this, this);
        getServer().getScheduler().runTaskTimer(this, this::scadenze, 20L, 20L);
    }

    @Override
    public void onDisable() {
        punti.spegni();
        for (UUID id : List.copyOf(legati.keySet())) sciogli(id);
    }

    private List<Entity> crea(String id, ConfigurationSection s) {
        var l = punti.dove(id);
        Entity npc = tutorial.personaggio(l, "market");
        npc.customName(Component.text("Sandro", NamedTextColor.WHITE));
        Entity scritta = l.getWorld().spawn(l.clone().add(0, 2.35, 0), TextDisplay.class, t -> {
            t.text(Testo.t("market", Testo.ORO).append(Component.newline()).append(Testo.t("attrezzi e cose utili", NamedTextColor.WHITE)));
            t.setBillboard(Display.Billboard.CENTER);
        });
        return List.of(npc, scritta);
    }

    @Override
    public boolean onCommand(CommandSender s, Command cmd, String label, String[] a) {
        if (!(s instanceof Player p)) return true;
        if (a.length == 1 && a[0].equals("piazza")) {
            var l = p.getLocation();
            l.setYaw(Math.round((l.getYaw() + 180f) / 45f) * 45f);
            punti.nuovo("market", l, Map.of());
            p.sendMessage(Testo.msg("market piazzato", Testo.VERDE));
        } else if (a.length == 1 && a[0].equals("rimuovi")) {
            String id = punti.vicino(p.getLocation(), 4, t -> true);
            if (id != null) punti.togli(id);
            p.sendMessage(Testo.msg(id == null ? "nessun market vicino" : "market rimosso", id == null ? Testo.ROSSO : Testo.VERDE));
        } else {
            p.sendMessage(Testo.msg("/market piazza | rimuovi", Testo.GRIGIO));
        }
        return true;
    }

    private void negozio(Player p) {
        Menu m = new Menu("negozio", "market");
        List<Integer> posti = m.zona("elenco");
        int n = 0;
        for (var v : PREZZI.entrySet()) {
            ItemStack mostra = Utensili.di(v.getKey(), 1);
            ItemMeta meta = mostra.getItemMeta();
            List<Component> righe = new ArrayList<>(meta.lore());
            righe.add(Testo.n(Testo.euro(v.getValue()), Testo.ORO));
            righe.add(Testo.t("clicca per comprare", Testo.VERDE));
            meta.lore(righe);
            mostra.setItemMeta(meta);
            m.metti(posti.get(n++), mostra, c -> compra(p, v.getKey(), v.getValue()));
        }
        m.metti(m.casella("chiudi"), Oggetti.icona("btn_x", Testo.t("chiudi", Testo.ROSSO)), c -> p.closeInventory());
        m.apri(p);
    }

    private void compra(Player p, String id, double prezzo) {
        if (!base.banca().preleva(p.getUniqueId(), prezzo)) {
            p.sendMessage(Testo.msg("non hai abbastanza soldi in banca", Testo.ROSSO));
            return;
        }
        p.getInventory().addItem(Utensili.di(id, 1)).values().forEach(r -> p.getWorld().dropItemNaturally(p.getLocation(), r));
        base.fatture().scontrinoDiretto(p, "market", Utensili.nome(id), prezzo, List.of());
        p.playSound(p.getLocation(), Sound.ENTITY_EXPERIENCE_ORB_PICKUP, 1f, 1.3f);
    }

    private static String inMano(Player p) {
        return Oggetti.tipo(p.getInventory().getItemInMainHand());
    }

    /** Barra di avanzamento: finisce solo se la condizione resta vera per tutto il tempo. */
    private void lavora(Player p, String cosa, int secondi, BooleanSupplier valido, Runnable fine) {
        if (occupati.putIfAbsent(p.getUniqueId(), true) != null) return;
        new BukkitRunnable() {
            int passo;

            @Override
            public void run() {
                if (!p.isOnline() || !valido.getAsBoolean()) {
                    p.sendActionBar(Testo.t("interrotto", Testo.ROSSO));
                } else if (passo < secondi * 4) {
                    int pieni = ++passo * 20 / (secondi * 4);
                    p.sendActionBar(Testo.t(cosa + " ", NamedTextColor.WHITE).append(Testo.n("▮".repeat(pieni), Testo.VERDE))
                            .append(Testo.n("▮".repeat(20 - pieni), NamedTextColor.DARK_GRAY)));
                    return;
                } else {
                    fine.run();
                }
                occupati.remove(p.getUniqueId());
                cancel();
            }
        }.runTaskTimer(this, 0L, 5L);
    }

    @EventHandler
    public void onClick(PlayerInteractEntityEvent e) {
        Player p = e.getPlayer();
        if (e.getHand() != EquipmentSlot.HAND || Stati.legato(p)) return;
        if (punti.di(e.getRightClicked()) != null) {
            e.setCancelled(true);
            if (tutorial.parlando(p)) return;
            tutorial.dialogo(p, "market", List.of("Ciao! Corde, pinze, taniche...", "Ti serve qualcosa?"), true, si -> {
                if (si) negozio(p);
            });
            return;
        }
        if (!(e.getRightClicked() instanceof Player altro)) return;
        String cosa = inMano(p);
        BooleanSupplier vicino = () -> altro.isOnline() && altro.getWorld().equals(p.getWorld())
                && altro.getLocation().distanceSquared(p.getLocation()) <= 9 && cosa.equals(inMano(p));
        if ("corda".equals(cosa) && !Stati.legato(altro)) {
            e.setCancelled(true);
            altro.sendMessage(Testo.msg(p.getName() + " ti sta legando: allontanati!", Testo.ORO));
            lavora(p, "stai legando", 4, vicino, () -> lega(p, altro));
        } else if (("coltello".equals(cosa) || "pinze".equals(cosa)) && legati.containsKey(altro.getUniqueId())) {
            e.setCancelled(true);
            lavora(p, "tagli la corda", 2, vicino, () -> {
                sciogli(altro.getUniqueId());
                altro.sendMessage(Testo.msg("sei libero", Testo.VERDE));
            });
        }
    }

    private void lega(Player chi, Player altro) {
        if (Stati.legato(altro)) return;
        ItemStack corda = chi.getInventory().getItemInMainHand();
        corda.setAmount(corda.getAmount() - 1);
        legati.put(altro.getUniqueId(), System.currentTimeMillis() + LEGATO_MASSIMO);
        Stati.lega(altro.getUniqueId(), true);
        altro.addPotionEffect(new PotionEffect(PotionEffectType.SLOWNESS, (int) (LEGATO_MASSIMO / 50), 3, false, false, true));
        altro.closeInventory();
        altro.sendMessage(Testo.msg("sei legato: serve qualcuno con coltello o pinze", Testo.ROSSO));
        chi.getWorld().playSound(altro.getLocation(), Sound.ENTITY_LEASH_KNOT_PLACE, 1f, 1f);
    }

    private void sciogli(UUID id) {
        if (legati.remove(id) == null) return;
        Stati.lega(id, false);
        Player p = getServer().getPlayer(id);
        if (p != null) {
            p.removePotionEffect(PotionEffectType.SLOWNESS);
            p.getWorld().playSound(p.getLocation(), Sound.ENTITY_LEASH_KNOT_BREAK, 1f, 1f);
        }
    }

    private void scadenze() {
        long ora = System.currentTimeMillis();
        for (var v : List.copyOf(legati.entrySet())) {
            if (v.getValue() < ora) sciogli(v.getKey());
        }
    }

    @EventHandler
    public void onEsce(PlayerQuitEvent e) {
        sciogli(e.getPlayer().getUniqueId());
        occupati.remove(e.getPlayer().getUniqueId());
    }

    /** Kit riparazione sul veicolo. */
    @EventHandler(priority = EventPriority.HIGH, ignoreCancelled = true)
    public void onVeicolo(VeicoloClickEvent e) {
        Player p = e.getPlayer();
        if (!"cassetta".equals(inMano(p)) || Stati.legato(p)) return;
        e.setCancelled(true);
        Veicolo v = e.veicolo();
        if (v.salute() >= 99) {
            p.sendActionBar(Testo.t("il motore e' a posto", Testo.VERDE));
            return;
        }
        lavora(p, "ripari", 5, () -> v.parcheggiato() && "cassetta".equals(inMano(p)), () -> {
            ItemStack kit = p.getInventory().getItemInMainHand();
            kit.setAmount(kit.getAmount() - 1);
            v.salute(v.salute() + 35);
            p.sendActionBar(Testo.t("motore: " + (int) v.salute() + "%", Testo.VERDE));
            p.getWorld().playSound(p.getLocation(), Sound.BLOCK_ANVIL_USE, 0.6f, 1.4f);
        });
    }
}
