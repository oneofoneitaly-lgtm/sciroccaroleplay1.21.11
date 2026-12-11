package me.adryh.benzina;

import me.adryh.base.BasePlugin;
import me.adryh.base.Oggetti;
import me.adryh.base.Testo;
import me.adryh.veicoli.VeicoliPlugin;
import me.adryh.veicoli.Veicolo;
import me.adryh.veicoli.VeicoloClickEvent;
import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.Color;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.Particle;
import org.bukkit.Sound;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.entity.Entity;
import org.bukkit.entity.Interaction;
import org.bukkit.entity.ItemDisplay;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.entity.PlayerDeathEvent;
import org.bukkit.event.inventory.InventoryClickEvent;
import org.bukkit.event.player.PlayerDropItemEvent;
import org.bukkit.event.player.PlayerInteractEntityEvent;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.event.player.PlayerSwapHandItemsEvent;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.ItemStack;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.util.Transformation;
import org.bukkit.util.Vector;
import org.joml.Quaternionf;
import org.joml.Vector3f;

import me.adryh.base.Utensili;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/** Distributori: prendi la pistola dalla pompa, fai il pieno e rimettila a posto - @Adryh01 */
public final class BenzinaPlugin extends JavaPlugin implements Listener {
    private VeicoliPlugin veicoli;
    private BasePlugin base;
    private NamespacedKey chiave;
    private final Map<UUID, Rifornimento> aperti = new HashMap<>();

    /** Chi ha una pistola in mano. */
    private static final class Rifornimento {
        final Location pompa;
        Veicolo veicolo;
        boolean eroga;
        double litri;
        String targa = "";

        Rifornimento(Location pompa) {
            this.pompa = pompa;
        }
    }

    @Override
    public void onEnable() {
        saveDefaultConfig();
        veicoli = (VeicoliPlugin) getServer().getPluginManager().getPlugin("Veicoli");
        base = BasePlugin.get();
        chiave = new NamespacedKey(this, "pompa");
        getServer().getPluginManager().registerEvents(this, this);
        getServer().getScheduler().runTaskTimer(this, this::tick, 1L, 1L);
    }

    @Override
    public void onDisable() {
        for (UUID id : List.copyOf(aperti.keySet())) {
            Player p = getServer().getPlayer(id);
            if (p != null) riponi(p);
        }
    }

    private double prezzoLitro() {
        return getConfig().getDouble("prezzo-litro", 1.85);
    }

    private double serbatoio(Veicolo v) {
        return v.tipo().moto() ? getConfig().getDouble("serbatoio-moto", 15) : getConfig().getDouble("serbatoio", 60);
    }

    // ------------------------------------------------------------------ pompe

    private void piazza(Player p) {
        Location l = p.getLocation();
        float yaw = Math.round(l.getYaw() / 90) * 90f + 180;        // il fronte guarda chi la piazza
        Location centro = new Location(l.getWorld(), l.getBlockX() + 0.5, l.getBlockY(), l.getBlockZ() + 0.5)
                .add(new Vector(-Math.sin(Math.toRadians(l.getYaw())), 0, Math.cos(Math.toRadians(l.getYaw()))).multiply(2));
        centro.setX(Math.floor(centro.getX()) + 0.5);
        centro.setZ(Math.floor(centro.getZ()) + 0.5);
        centro.setYaw(yaw);
        String id = UUID.randomUUID().toString();
        centro.getWorld().spawn(centro, ItemDisplay.class, d -> {
            d.setItemStack(Oggetti.icona("pompa", null));
            // stessa scala delle auto; il centro del modello sta 19 pixel sopra terra
            d.setTransformation(new Transformation(new Vector3f(0, 19f / 16f, 0), new Quaternionf(),
                    new Vector3f(2f, 2f, 2f), new Quaternionf()));
            d.getPersistentDataContainer().set(chiave, PersistentDataType.STRING, id);
        });
        centro.getWorld().spawn(centro, Interaction.class, i -> {
            i.setInteractionWidth(1.25f);
            i.setInteractionHeight(2.4f);
            i.setResponsive(true);
            i.getPersistentDataContainer().set(chiave, PersistentDataType.STRING, id);
        });
        p.sendMessage(Testo.msg("pompa piazzata", Testo.VERDE));
    }

    private void rimuovi(Player p) {
        String id = null;
        double best = 25;
        for (Entity e : p.getNearbyEntities(5, 4, 5)) {
            String s = e.getPersistentDataContainer().get(chiave, PersistentDataType.STRING);
            if (s != null && e.getLocation().distanceSquared(p.getLocation()) < best) {
                best = e.getLocation().distanceSquared(p.getLocation());
                id = s;
            }
        }
        if (id == null) {
            p.sendMessage(Testo.msg("nessuna pompa vicina", Testo.ROSSO));
            return;
        }
        for (Entity e : p.getNearbyEntities(8, 6, 8)) {
            if (id.equals(e.getPersistentDataContainer().get(chiave, PersistentDataType.STRING))) e.remove();
        }
        p.sendMessage(Testo.msg("pompa rimossa", Testo.VERDE));
    }

    /** La pompa mostra la pistola mancante mentre qualcuno la sta usando. */
    private void aspetto(Location pompa) {
        boolean presa = aperti.values().stream().anyMatch(r -> r.pompa.equals(pompa));
        for (Entity e : pompa.getWorld().getNearbyEntities(pompa, 0.4, 0.4, 0.4)) {
            if (e instanceof ItemDisplay d && d.getPersistentDataContainer().has(chiave, PersistentDataType.STRING)) {
                d.setItemStack(Oggetti.icona(presa ? "pompa_presa" : "pompa", null));
            }
        }
    }

    // ------------------------------------------------------------------ pistola

    @EventHandler
    public void onPompa(PlayerInteractEntityEvent e) {
        if (me.adryh.base.Stati.legato(e.getPlayer())) return;
        if (!(e.getRightClicked() instanceof Interaction i)
                || !i.getPersistentDataContainer().has(chiave, PersistentDataType.STRING)) return;
        e.setCancelled(true);
        if (e.getHand() != EquipmentSlot.HAND) return;
        Player p = e.getPlayer();
        Rifornimento r = aperti.get(p.getUniqueId());
        String inMano = Oggetti.tipo(p.getInventory().getItemInMainHand());
        if (r == null && ("tanica_vuota".equals(inMano) || "tanica_piena".equals(inMano))) {
            riempi(p, inMano);
        } else if (r != null) {
            riponi(p);
        } else if (!p.getInventory().getItemInMainHand().getType().isAir()) {
            p.sendActionBar(Testo.t("libera la mano per prendere la pistola", Testo.ROSSO));
        } else {
            aperti.put(p.getUniqueId(), new Rifornimento(i.getLocation()));
            p.getInventory().setItemInMainHand(Oggetti.attrezzo("pistola", Testo.t("pistola benzina", Testo.ORO),
                    Testo.t("click destro sul veicolo per erogare", Testo.GRIGIO),
                    Testo.t("click destro sulla pompa per pagare", Testo.GRIGIO)));
            p.getWorld().playSound(i.getLocation(), Sound.ITEM_ARMOR_EQUIP_IRON, 1f, 1.2f);
            aspetto(i.getLocation());
        }
    }

    @EventHandler(priority = EventPriority.HIGH, ignoreCancelled = true)
    public void onVeicolo(VeicoloClickEvent e) {
        if (me.adryh.base.Stati.legato(e.getPlayer())) return;
        Player p = e.getPlayer();
        if ("tanica_piena".equals(Oggetti.tipo(p.getInventory().getItemInMainHand()))) {
            e.setCancelled(true);
            versa(p, e.veicolo());
            return;
        }
        if (!"pistola".equals(Oggetti.tipo(p.getInventory().getItemInMainHand()))) return;
        e.setCancelled(true);
        Rifornimento r = aperti.get(p.getUniqueId());
        Veicolo v = e.veicolo();
        if (r == null) {
            p.getInventory().setItemInMainHand(null);
        } else if (r.eroga && r.veicolo == v) {
            r.eroga = false;
        } else if (!v.parcheggiato()) {
            p.sendActionBar(Testo.t("il veicolo deve essere fermo", Testo.ROSSO));
        } else if (v.benzina() >= 99.9) {
            p.sendActionBar(Testo.t("il serbatoio e' pieno", Testo.VERDE));
        } else {
            r.veicolo = v;
            r.targa = v.targa();
            r.eroga = true;
        }
    }

    private static final double LITRI_TANICA = 20;

    /** Tanica vuota sulla pompa: si paga e diventa piena. */
    private void riempi(Player p, String inMano) {
        if (inMano.equals("tanica_piena")) {
            p.sendActionBar(Testo.t("la tanica e' gia' piena", Testo.VERDE));
            return;
        }
        double totale = Math.round(LITRI_TANICA * prezzoLitro() * 100) / 100.0;
        if (!base.banca().preleva(p.getUniqueId(), totale)) {
            p.sendMessage(Testo.msg("servono " + Testo.euro(totale) + " in banca", Testo.ROSSO));
            return;
        }
        p.getInventory().setItemInMainHand(Utensili.di("tanica_piena", 1));
        base.fatture().accredita("benzinaio", totale, "Tanica di benzina");
        base.fatture().scontrinoDiretto(p, "Distributore Scirocca", "Tanica di benzina", totale, List.of("20 L"));
        p.getWorld().playSound(p.getLocation(), Sound.ITEM_BUCKET_FILL, 1f, 0.8f);
    }

    private void versa(Player p, Veicolo v) {
        if (!v.parcheggiato()) {
            p.sendActionBar(Testo.t("il veicolo deve essere fermo", Testo.ROSSO));
        } else if (v.benzina() >= 99.9) {
            p.sendActionBar(Testo.t("il serbatoio e' pieno", Testo.VERDE));
        } else {
            v.benzina(v.benzina() + LITRI_TANICA / serbatoio(v) * 100);
            p.getInventory().setItemInMainHand(Utensili.di("tanica_vuota", 1));
            p.getWorld().playSound(p.getLocation(), Sound.ITEM_BUCKET_EMPTY, 1f, 0.8f);
            p.sendActionBar(Testo.t("benzina: " + (int) v.benzina() + "%", Testo.VERDE));
        }
    }

    /** Rimette a posto la pistola e fa pagare i litri erogati. */
    private void riponi(Player p) {
        Rifornimento r = aperti.remove(p.getUniqueId());
        ItemStack[] cose = p.getInventory().getContents();
        for (int i = 0; i < cose.length; i++) {
            if ("pistola".equals(Oggetti.tipo(cose[i]))) p.getInventory().setItem(i, null);
        }
        if (r == null) return;
        aspetto(r.pompa);
        p.getWorld().playSound(r.pompa, Sound.ITEM_ARMOR_EQUIP_CHAIN, 1f, 0.8f);
        double totale = Math.round(r.litri * prezzoLitro() * 100) / 100.0;
        if (totale <= 0) return;
        base.banca().preleva(p.getUniqueId(), totale);
        base.fatture().scontrinoDiretto(p, "Distributore Scirocca", "Benzina", totale,
                List.of(String.format("%.2f L x %.3f", r.litri, prezzoLitro()), "Targa " + r.targa));
        p.sendMessage(Testo.msg("rifornimento pagato ", Testo.VERDE).append(Testo.n(Testo.euro(totale), Testo.ORO)));
    }

    private void tick() {
        for (UUID id : List.copyOf(aperti.keySet())) {
            Player p = getServer().getPlayer(id);
            Rifornimento r = aperti.get(id);
            if (p == null) continue;
            if (!p.getWorld().equals(r.pompa.getWorld()) || p.getLocation().distanceSquared(r.pompa) > 64) {
                p.sendMessage(Testo.msg("il tubo non arriva fin li': pistola rimessa a posto", Testo.ORO));
                riponi(p);
                continue;
            }
            boolean inMano = "pistola".equals(Oggetti.tipo(p.getInventory().getItemInMainHand()));
            tubo(p, r);
            Veicolo v = r.veicolo;
            if (r.eroga && (!inMano || v == null || !v.parcheggiato() || !veicoli.vicino(p, v, 5))) r.eroga = false;
            if (r.eroga) {
                double passo = Math.min(getConfig().getDouble("percento-al-secondo", 8) / 20, 100 - v.benzina());
                double litri = passo / 100 * serbatoio(v);
                if ((r.litri + litri) * prezzoLitro() > base.banca().saldo(id)) {
                    r.eroga = false;
                    p.sendMessage(Testo.msg("soldi finiti", Testo.ROSSO));
                } else {
                    v.benzina(v.benzina() + passo);
                    r.litri += litri;
                    if (p.getTicksLived() % 8 == 0) p.getWorld().playSound(p.getLocation(), Sound.BLOCK_BREWING_STAND_BREW, 0.6f, 1.3f);
                    if (v.benzina() >= 99.9) {
                        r.eroga = false;
                        p.getWorld().playSound(p.getLocation(), Sound.BLOCK_TRIPWIRE_CLICK_OFF, 1f, 1.5f);
                    }
                }
            }
            if (inMano) display(p, r, v);
        }
    }

    private void display(Player p, Rifornimento r, Veicolo v) {
        var testo = Testo.n(String.format("%.2f L   %s", r.litri, Testo.euro(r.litri * prezzoLitro())),
                r.eroga ? Testo.VERDE : NamedTextColor.WHITE);
        if (v != null) {
            int pieni = (int) Math.round(v.benzina() / 5);
            testo = testo.append(Testo.n("   " + "▮".repeat(pieni), Testo.ORO)).append(Testo.n("▮".repeat(20 - pieni), NamedTextColor.DARK_GRAY))
                    .append(Testo.n(" " + (int) v.benzina() + "%", NamedTextColor.WHITE));
        }
        p.sendActionBar(testo);
        // l'HUD dei veicoli non c'entra: si e' a piedi
    }

    /** Il tubo di gomma dalla pompa alla mano, che si affloscia verso terra. */
    private void tubo(Player p, Rifornimento r) {
        if (p.getTicksLived() % 2 != 0) return;
        Location a = r.pompa.clone().add(0, 1.1, 0);
        Location b = p.getLocation().add(0, 0.9, 0);
        Vector d = b.toVector().subtract(a.toVector());
        int n = (int) (d.length() * 6) + 1;
        Particle.DustOptions nero = new Particle.DustOptions(Color.fromRGB(0x14161C), 0.55f);
        for (int i = 0; i <= n; i++) {
            double t = (double) i / n;
            Location l = a.clone().add(d.clone().multiply(t)).add(0, -Math.sin(Math.PI * t) * 0.5, 0);
            p.getWorld().spawnParticle(Particle.DUST, l, 1, 0, 0, 0, 0, nero);
        }
    }

    // ------------------------------------------------------------------ la pistola non si perde e non si sposta

    @EventHandler
    public void onLascia(PlayerDropItemEvent e) {
        if (!"pistola".equals(Oggetti.tipo(e.getItemDrop().getItemStack()))) return;
        e.getItemDrop().remove();
        riponi(e.getPlayer());
    }

    @EventHandler
    public void onScambia(PlayerSwapHandItemsEvent e) {
        if (me.adryh.base.Stati.legato(e.getPlayer())) return;
        if ("pistola".equals(Oggetti.tipo(e.getOffHandItem()))) e.setCancelled(true);
    }

    @EventHandler
    public void onSposta(InventoryClickEvent e) {
        if ("pistola".equals(Oggetti.tipo(e.getCurrentItem())) || "pistola".equals(Oggetti.tipo(e.getCursor()))
                || e.getHotbarButton() >= 0
                && "pistola".equals(Oggetti.tipo(e.getWhoClicked().getInventory().getItem(e.getHotbarButton())))) {
            e.setCancelled(true);
        }
    }

    @EventHandler
    public void onMorte(PlayerDeathEvent e) {
        e.getDrops().removeIf(i -> "pistola".equals(Oggetti.tipo(i)));
        riponi(e.getEntity());
    }

    @EventHandler
    public void onEsce(PlayerQuitEvent e) {
        riponi(e.getPlayer());
    }

    @EventHandler
    public void onEntra(PlayerJoinEvent e) {
        // pistole rimaste dopo un crash
        for (ItemStack i : e.getPlayer().getInventory().getContents()) {
            if (i != null && i.getType() == Material.PAPER && "pistola".equals(Oggetti.tipo(i))) i.setAmount(0);
        }
    }

    @Override
    public boolean onCommand(CommandSender s, Command cmd, String label, String[] a) {
        if (!(s instanceof Player p)) return true;
        if (a.length == 1 && a[0].equalsIgnoreCase("piazza")) piazza(p);
        else if (a.length == 1 && a[0].equalsIgnoreCase("rimuovi")) rimuovi(p);
        else p.sendMessage(Testo.msg("/pompa piazza | rimuovi", Testo.GRIGIO));
        return true;
    }

    @Override
    public List<String> onTabComplete(CommandSender s, Command cmd, String label, String[] a) {
        return a.length == 1 ? List.of("piazza", "rimuovi") : List.of();
    }
}
