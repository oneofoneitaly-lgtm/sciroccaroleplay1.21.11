package me.adryh.forze;

import me.adryh.base.Anagrafe;
import me.adryh.base.Menu;
import me.adryh.base.Occupazioni;
import me.adryh.base.Oggetti;
import me.adryh.base.Percorso;
import me.adryh.base.Prigioni;
import me.adryh.base.Stati;
import me.adryh.base.Testo;
import me.adryh.base.Vestiti;
import me.adryh.veicoli.VeicoloClickEvent;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.text.format.TextColor;
import net.kyori.adventure.text.format.TextDecoration;
import net.kyori.adventure.title.Title;
import org.bukkit.Color;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.Particle;
import org.bukkit.Sound;
import org.bukkit.attribute.Attribute;
import org.bukkit.attribute.AttributeInstance;
import org.bukkit.attribute.AttributeModifier;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.entity.Entity;
import org.bukkit.entity.ItemDisplay;
import org.bukkit.entity.Player;
import org.bukkit.event.Cancellable;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.block.Action;
import org.bukkit.event.block.BlockBreakEvent;
import org.bukkit.event.block.BlockPlaceEvent;
import org.bukkit.event.entity.EntityDamageByEntityEvent;
import org.bukkit.event.entity.EntityPickupItemEvent;
import org.bukkit.event.entity.PlayerDeathEvent;
import org.bukkit.event.inventory.InventoryClickEvent;
import org.bukkit.event.inventory.InventoryOpenEvent;
import org.bukkit.event.player.PlayerCommandPreprocessEvent;
import org.bukkit.event.player.PlayerDropItemEvent;
import org.bukkit.event.player.PlayerInteractEntityEvent;
import org.bukkit.event.player.PlayerInteractEvent;
import org.bukkit.event.player.PlayerItemConsumeEvent;
import org.bukkit.event.player.PlayerItemHeldEvent;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.event.player.PlayerMoveEvent;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.event.player.PlayerSwapHandItemsEvent;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.EquipmentSlotGroup;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.potion.PotionEffect;
import org.bukkit.potion.PotionEffectType;
import org.bukkit.util.RayTraceResult;
import org.bukkit.util.Transformation;
import org.bukkit.util.Vector;
import org.joml.Quaternionf;
import org.joml.Vector3f;

import java.time.Duration;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.Iterator;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;

/** Forze dell'ordine: manette (che si vedono addosso), paletta, manganello, taser, scudo - @Adryh01 */
public final class ForzePlugin extends JavaPlugin implements Listener {
    private static final Set<String> FORZE = Set.of("polizia", "carabinieri", "finanza", "militare");
    private static final Set<String> PERMESSI = Set.of("urla", "sussurra", "sussura", "msg", "r", "tell", "w");
    private static final double DISTANZA = 4;

    private enum Tipo { MANETTE, CONTROLLO, SMANETTA }

    private static final class Azione {
        final Tipo tipo;
        final UUID agente, preso;
        int tick;
        Location fermo;
        ItemDisplay manette;

        Azione(Tipo tipo, Player agente, Player preso) {
            this.tipo = tipo;
            this.agente = agente.getUniqueId();
            this.preso = preso.getUniqueId();
        }
    }

    private final Map<UUID, Azione> azioni = new HashMap<>();        // per agente
    private final Map<UUID, ItemDisplay> polsi = new HashMap<>();
    private final Map<UUID, UUID> scorte = new HashMap<>();          // ammanettato -> agente
    private final Map<UUID, Long> taserati = new HashMap<>(), carica = new HashMap<>(), clic = new HashMap<>();
    private NamespacedKey chiaveManette, chiaveFermo;
    private ItemStack vista;
    private long ora;

    @Override
    public void onEnable() {
        chiaveManette = new NamespacedKey(this, "ammanettato");
        chiaveFermo = new NamespacedKey(this, "fermo");
        getServer().getPluginManager().registerEvents(this, this);
        getServer().getScheduler().runTaskTimer(this, this::tick, 1L, 1L);
        getServer().getOnlinePlayers().forEach(this::ripristina);
        bloccaArmi();
        new Armi(this);
    }

    @Override
    public void onDisable() {
        azioni.values().forEach(a -> togli(a.manette));
        polsi.values().forEach(ForzePlugin::togli);
        polsi.keySet().stream().map(getServer()::getPlayer).filter(java.util.Objects::nonNull).forEach(Player::updateInventory);
        polsi.clear();
    }

    private static void togli(Entity e) {
        if (e != null) e.remove();
    }

    // ------------------------------------------------------------------ chi e' chi

    boolean agente(Player p) {
        if (p.hasPermission("scirocca.admin")) return true;
        Occupazioni o = getServer().getServicesManager().load(Occupazioni.class);
        return o != null && FORZE.contains(o.lavoro(p.getUniqueId())) && o.inServizio(p.getUniqueId());
    }

    private String corpo(Player p) {
        Occupazioni o = getServer().getServicesManager().load(Occupazioni.class);
        String l = o == null ? "" : o.lavoro(p.getUniqueId());
        return FORZE.contains(l) ? l : "polizia";
    }

    private String nome(Player p) {
        if (Vestiti.coperto(p)) return "anonimo";
        Anagrafe a = getServer().getServicesManager().load(Anagrafe.class);
        String[] d = a == null ? null : a.dati(p.getUniqueId());
        return d == null ? p.getName() : d[0];
    }

    private boolean ammanettato(Player p) {
        return p.getPersistentDataContainer().has(chiaveManette, PersistentDataType.BYTE);
    }

    private boolean taserato(Player p) {
        return taserati.containsKey(p.getUniqueId());
    }

    private boolean bloccato(Player p) {
        return ammanettato(p) || taserato(p);
    }

    /** Messaggio "Mario Rossi ti sta ammanettando". */
    private void dice(Player a, Player chi, String cosa, TextColor colore) {
        a.sendMessage(Testo.prefisso().append(Testo.n(nome(chi), NamedTextColor.WHITE)).append(Testo.t(" " + cosa, colore)));
    }

    private static void barra(Player p, String testo, int fatto, int tutto) {
        int pieni = Math.max(0, Math.min(20, fatto * 20 / tutto));
        p.sendActionBar(Testo.t(testo + " ", NamedTextColor.WHITE)
                .append(Component.text("▌".repeat(pieni), Testo.ORO))
                .append(Component.text("▌".repeat(20 - pieni), NamedTextColor.DARK_GRAY)));
    }

    // ------------------------------------------------------------------ azioni a tempo

    private void inizia(Tipo tipo, Player agente, Player preso) {
        if (azioni.containsKey(agente.getUniqueId())) return;
        if (azioni.values().stream().anyMatch(a -> a.preso.equals(preso.getUniqueId()))) {
            agente.sendMessage(Testo.msg("se ne sta gia' occupando un collega", Testo.ROSSO));
            return;
        }
        azioni.put(agente.getUniqueId(), new Azione(tipo, agente, preso));
        String verbo = switch (tipo) {
            case MANETTE -> "sta provando ad ammanettarti";
            case CONTROLLO -> "sta provando a controllarti";
            case SMANETTA -> "ti sta togliendo le manette";
        };
        dice(preso, agente, verbo, Testo.ORO);
        preso.playSound(preso.getLocation(), Sound.BLOCK_NOTE_BLOCK_PLING, 1f, 0.8f);
    }

    private void annulla(Azione a, String perche) {
        togli(a.manette);
        Player agente = getServer().getPlayer(a.agente), preso = getServer().getPlayer(a.preso);
        if (agente != null) agente.sendMessage(Testo.msg(perche, Testo.ROSSO));
        if (preso != null) preso.sendMessage(Testo.msg("annullato: " + perche, Testo.GRIGIO));
    }

    private boolean avanza(Azione a) {
        Player agente = getServer().getPlayer(a.agente), preso = getServer().getPlayer(a.preso);
        if (agente == null || preso == null || preso.isDead() || agente.isDead()) {
            togli(a.manette);
            return false;
        }
        // a manette gia' chiuse l'azione si conclude comunque
        if (a.tipo == Tipo.MANETTE && a.tick >= 75) {
            a.tick++;
            return manettando(a, agente, preso);
        }
        if (!agente.getWorld().equals(preso.getWorld()) || agente.getLocation().distance(preso.getLocation()) > DISTANZA) {
            annulla(a, "si e' allontanato");
            return false;
        }
        String serve = a.tipo == Tipo.CONTROLLO ? "paletta" : "manette";
        if (!serve.equals(Oggetti.tipo(agente.getInventory().getItemInMainHand())) || bloccato(agente)) {
            annulla(a, "azione interrotta");
            return false;
        }
        a.tick++;
        return switch (a.tipo) {
            case MANETTE -> manettando(a, agente, preso);
            case CONTROLLO -> controllando(a, agente, preso);
            case SMANETTA -> {
                barra(agente, "togli le manette", a.tick, 30);
                if (a.tick < 30) yield true;
                libera(preso);
                dice(preso, agente, "ti ha tolto le manette", Testo.VERDE);
                dice(agente, preso, "e' libero", Testo.VERDE);
                yield false;
            }
        };
    }

    private boolean manettando(Azione a, Player agente, Player preso) {
        final int inizio = 40, chiusura = 75, fine = 100;
        barra(agente, "ammanettamento", a.tick, fine);
        barra(preso, "ti ammanettano", a.tick, fine);
        if (a.tick == inizio) {
            dice(preso, agente, "ti sta ammanettando", Testo.ORO);
            preso.getWorld().playSound(preso.getLocation(), Sound.ITEM_ARMOR_EQUIP_CHAIN, 1f, 0.8f);
            // le manette aperte arrivano ruotando dal lato dell'agente
            a.manette = display(davanti(preso, 0.8, 1.35), "manette_aperte", 0.5f);
            a.manette.setTeleportDuration(10);
            a.manette.setInterpolationDuration(10);
        }
        if (a.manette != null && a.tick > inizio && a.tick < chiusura) {
            double k = (a.tick - inizio) / (double) (chiusura - inizio);
            Location l = davanti(preso, 0.8 * (1 - k), 1.35 - 0.55 * k);
            a.manette.teleport(l);
            float scala = (float) (0.5 + 0.45 * k);
            a.manette.setInterpolationDelay(0);
            a.manette.setTransformation(new Transformation(new Vector3f(),
                    new Quaternionf().rotateY((float) ((1 - k) * Math.PI * 4)), new Vector3f(scala, scala, scala), new Quaternionf()));
        }
        if (a.tick == chiusura) {
            togli(a.manette);
            a.manette = null;
            preso.getPersistentDataContainer().set(chiaveManette, PersistentDataType.BYTE, (byte) 1);
            rallenta(preso, chiaveManette, -0.55);
            preso.leaveVehicle();
            liberaMano(preso);
            preso.closeInventory();
            preso.clearActiveItem();
            Stati.lega(preso.getUniqueId(), true);
            mettiPolsi(preso);
            visuale(preso);
            preso.getWorld().playSound(preso.getLocation(), Sound.BLOCK_IRON_TRAPDOOR_CLOSE, 1f, 1.6f);
            preso.getWorld().playSound(preso.getLocation(), Sound.BLOCK_CHAIN_PLACE, 1f, 1.2f);
        }
        if (a.tick < fine) return true;
        dice(preso, agente, "ti ha ammanettato", Testo.ROSSO);
        dice(agente, preso, "e' ammanettato", Testo.VERDE);
        return false;
    }

    private boolean controllando(Azione a, Player agente, Player preso) {
        final int inizio = 30, fine = 130;
        if (a.tick < inizio) return true;
        if (a.tick == inizio) {
            dice(preso, agente, "ti sta controllando: stai fermo 5 secondi", Testo.ORO);
            a.fermo = preso.getLocation();
            preso.playSound(preso.getLocation(), Sound.BLOCK_NOTE_BLOCK_PLING, 1f, 1.2f);
        }
        if (!preso.getWorld().equals(a.fermo.getWorld()) || preso.getLocation().distance(a.fermo) > 0.6) {
            annulla(a, "si e' mosso durante il controllo");
            return false;
        }
        int restano = (fine - a.tick + 19) / 20;
        preso.showTitle(Title.title(Component.empty(), Testo.t("stai fermo " + restano, Testo.ORO),
                Title.Times.times(Duration.ZERO, Duration.ofMillis(300), Duration.ofMillis(200))));
        barra(agente, "perquisizione", a.tick - inizio, fine - inizio);
        if (a.tick % 20 == 0) preso.getWorld().playSound(preso.getLocation(), Sound.ITEM_ARMOR_EQUIP_LEATHER, 0.7f, 1f);
        if (a.tick < fine) return true;
        dice(preso, agente, "ti ha controllato", Testo.VERDE);
        perquisizione(agente, preso);
        return false;
    }

    // ------------------------------------------------------------------ perquisizione e sequestro

    private static boolean arma(ItemStack i) {
        if (i == null || !i.hasItemMeta()) return false;
        return i.getItemMeta().getPersistentDataContainer().getKeys().stream()
                .anyMatch(k -> k.getNamespace().startsWith("weaponmechanics") || k.getNamespace().startsWith("mechanicscore"))
                || i.getType() == Material.IRON_NUGGET && i.getItemMeta().isUnbreakable();
    }

    private void perquisizione(Player agente, Player preso) {
        Menu m = new Menu("elenco28", "perquisizione");
        List<Integer> posti = m.zona("elenco");
        ItemStack[] tutto = preso.getInventory().getContents();
        int n = 0;
        for (int s = 0; s < tutto.length && n < posti.size(); s++) {
            ItemStack vero = tutto[s];
            if (vero == null || vero.getType().isAir()) continue;
            ItemStack copia = vero.clone();
            boolean illegale = arma(vero);
            if (illegale) {
                ItemMeta meta = copia.getItemMeta();
                List<Component> righe = meta.lore() == null ? new ArrayList<>() : new ArrayList<>(meta.lore());
                righe.add(Testo.t("clicca per sequestrare", Testo.ROSSO).decoration(TextDecoration.BOLD, true));
                meta.lore(righe);
                copia.setItemMeta(meta);
            }
            final int slot = s;
            m.metti(posti.get(n++), copia, illegale ? c -> {
                if (!preso.isOnline() || !vero.equals(preso.getInventory().getItem(slot))) {
                    agente.sendMessage(Testo.msg("non ce l'ha piu'", Testo.ROSSO));
                } else {
                    preso.getInventory().setItem(slot, null);
                    agente.getInventory().addItem(vero.clone()).values()
                            .forEach(r -> agente.getWorld().dropItem(agente.getLocation(), r));
                    dice(preso, agente, "ti ha sequestrato un'arma", Testo.ROSSO);
                    agente.sendMessage(Testo.msg("arma sequestrata", Testo.VERDE));
                }
                perquisizione(agente, preso);
            } : null);
        }
        if (n == 0) {
            m.metti(posti.get(10), Oggetti.icona("btn_info", Testo.t("non ha niente addosso", Testo.VERDE)));
        }
        m.metti(m.casella("chiudi"), Oggetti.icona("btn_x", Testo.t("chiudi", Testo.ROSSO)), c -> agente.closeInventory());
        m.apri(agente);
    }

    // ------------------------------------------------------------------ manette addosso

    private Location davanti(Player p, double avanti, double alto) {
        float yaw = p.getBodyYaw();
        double r = Math.toRadians(yaw);
        Location l = p.getLocation().add(-Math.sin(r) * avanti, alto, Math.cos(r) * avanti);
        l.setYaw(yaw);
        l.setPitch(0);
        return l;
    }

    private ItemDisplay display(Location l, String modello, float scala) {
        ItemStack item = new ItemStack(Material.PAPER);
        ItemMeta m = item.getItemMeta();
        m.setItemModel(new NamespacedKey("rp", modello));
        item.setItemMeta(m);
        return l.getWorld().spawn(l, ItemDisplay.class, d -> {
            d.setItemStack(item);
            d.setPersistent(false);
            d.setTransformation(new Transformation(new Vector3f(), new Quaternionf(), new Vector3f(scala, scala, scala), new Quaternionf()));
        });
    }

    private void mettiPolsi(Player p) {
        togli(polsi.get(p.getUniqueId()));
        // il giocatore e' disegnato al 93,75%: i polsi stanno a 0,76 blocchi da terra
        ItemDisplay d = display(davanti(p, 0, p.isSneaking() ? 0.64 : 0.762), "manette_polsi", 0.9375f);
        d.setTeleportDuration(2);
        polsi.put(p.getUniqueId(), d);
    }

    private void rallenta(Player p, NamespacedKey chiave, double velocita) {
        modifica(p, Attribute.MOVEMENT_SPEED, chiave, velocita);
        modifica(p, Attribute.JUMP_STRENGTH, chiave, -1);
    }

    private static void modifica(Player p, Attribute quale, NamespacedKey chiave, double quanto) {
        AttributeInstance a = p.getAttribute(quale);
        if (a == null) return;
        a.removeModifier(chiave);
        a.addTransientModifier(new AttributeModifier(chiave, quanto, AttributeModifier.Operation.MULTIPLY_SCALAR_1, EquipmentSlotGroup.ANY));
    }

    private static void scioglie(Player p, NamespacedKey chiave) {
        for (Attribute a : new Attribute[]{Attribute.MOVEMENT_SPEED, Attribute.JUMP_STRENGTH}) {
            AttributeInstance i = p.getAttribute(a);
            if (i != null) i.removeModifier(chiave);
        }
    }

    private void libera(Player p) {
        p.getPersistentDataContainer().remove(chiaveManette);
        Stati.lega(p.getUniqueId(), taserato(p));
        scioglie(p, chiaveManette);
        togli(polsi.remove(p.getUniqueId()));
        scorte.remove(p.getUniqueId());
        p.updateInventory();                     // toglie la visuale e rimette quello che aveva
        p.getWorld().playSound(p.getLocation(), Sound.BLOCK_IRON_TRAPDOOR_OPEN, 1f, 1.6f);
    }

    /**
     * Prima persona di chi e' ammanettato: vede i suoi polsi con le manette.
     * E' solo un'immagine mandata a lui, l'inventario vero non viene toccato.
     */
    private void visuale(Player p) {
        if (vista == null) {
            vista = new ItemStack(Material.PAPER);
            ItemMeta m = vista.getItemMeta();
            m.setItemModel(new NamespacedKey("rp", "manette_visuale"));
            m.displayName(Testo.t("sei ammanettato", Testo.ROSSO));
            vista.setItemMeta(m);
        }
        p.sendEquipmentChange(p, EquipmentSlot.HAND, vista);
        p.sendEquipmentChange(p, EquipmentSlot.OFF_HAND, new ItemStack(Material.AIR));
    }

    /** Toglie dalle mani quello che teneva (arma, telefono): resta in mano una casella vuota. */
    private static void liberaMano(Player p) {
        var inv = p.getInventory();
        for (int i = 8; i >= 0; i--) {
            if (vuoto(inv.getItem(i))) {
                inv.setHeldItemSlot(i);
                return;
            }
        }
        for (int i = 9; i < 36; i++) {          // barra piena: sposta l'ultimo oggetto nello zaino
            if (vuoto(inv.getItem(i))) {
                inv.setItem(i, inv.getItem(8));
                inv.setItem(8, null);
                break;
            }
        }
        inv.setHeldItemSlot(8);
    }

    private static boolean vuoto(ItemStack s) {
        return s == null || s.getType().isAir();
    }

    private void ripristina(Player p) {
        if (!ammanettato(p)) return;
        Stati.lega(p.getUniqueId(), true);
        rallenta(p, chiaveManette, -0.55);
        liberaMano(p);
        mettiPolsi(p);
    }

    // ------------------------------------------------------------------ taser

    private void spara(Player p) {
        long attesa = carica.getOrDefault(p.getUniqueId(), 0L) - ora;
        if (attesa > 0) {
            p.sendActionBar(Testo.t("taser in ricarica: " + (attesa / 20 + 1), Testo.ROSSO));
            return;
        }
        carica.put(p.getUniqueId(), ora + 300);
        Location occhi = p.getEyeLocation();
        Vector verso = occhi.getDirection();
        RayTraceResult muro = p.getWorld().rayTraceBlocks(occhi, verso, 8, org.bukkit.FluidCollisionMode.NEVER, true);
        double fin = muro == null ? 8 : muro.getHitPosition().distance(occhi.toVector());
        RayTraceResult r = p.getWorld().rayTraceEntities(occhi, verso, fin, 0.25,
                e -> e instanceof Player q && !q.equals(p) && p.canSee(q) && !Percorso.in(q.getUniqueId()));
        double lungo = r == null ? fin : r.getHitPosition().distance(occhi.toVector());
        for (double d = 0.6; d < lungo; d += 0.3) {
            Location punto = occhi.clone().add(verso.clone().multiply(d)).add(0, -0.15, 0);
            p.getWorld().spawnParticle(Particle.DUST, punto, 1, new Particle.DustOptions(Color.fromRGB(255, 226, 60), 0.6f));
            if (((int) (d * 10)) % 3 == 0) p.getWorld().spawnParticle(Particle.ELECTRIC_SPARK, punto, 2, .05, .05, .05, 0);
        }
        p.getWorld().playSound(occhi, Sound.ENTITY_BEE_STING, 1f, 1.8f);
        p.getWorld().playSound(occhi, Sound.ENTITY_GUARDIAN_ATTACK, 0.6f, 2f);
        if (r != null && r.getHitEntity() instanceof Player preso) colpisci(p, preso);
    }

    private void colpisci(Player agente, Player preso) {
        final int durata = 120;                      // 6 secondi
        taserati.put(preso.getUniqueId(), ora + durata);
        Azione sua = azioni.remove(preso.getUniqueId());
        if (sua != null) annulla(sua, "e' stato taserato");
        preso.leaveVehicle();
        preso.closeInventory();
        preso.clearActiveItem();                                     // giu' lo scudo
        preso.setCooldown(Material.SHIELD, durata);
        preso.setSprinting(false);
        preso.setVelocity(new Vector(0, Math.min(0, preso.getVelocity().getY()), 0));
        Stati.lega(preso.getUniqueId(), true);
        rallenta(preso, chiaveFermo, -1);
        preso.addPotionEffect(new PotionEffect(PotionEffectType.BLINDNESS, durata, 0, false, false, false));
        preso.addPotionEffect(new PotionEffect(PotionEffectType.DARKNESS, durata + 20, 0, false, false, false));
        preso.addPotionEffect(new PotionEffect(PotionEffectType.NAUSEA, durata + 40, 0, false, false, false));
        preso.showTitle(Title.title(Component.text(Testo.sc("bzzzz"), NamedTextColor.YELLOW, TextDecoration.BOLD),
                Component.text(Testo.sc("sei stato taserato!"), NamedTextColor.YELLOW),
                Title.Times.times(Duration.ZERO, Duration.ofSeconds(4), Duration.ofSeconds(1))));
        dice(preso, agente, "ti ha taserato", NamedTextColor.YELLOW);
        dice(agente, preso, "e' a terra per 6 secondi", Testo.VERDE);
        if (!ammanettato(preso)) liberaMano(preso);
    }

    // ------------------------------------------------------------------ orologio

    private void tick() {
        ora++;
        for (Iterator<Azione> i = azioni.values().iterator(); i.hasNext(); ) {
            if (!avanza(i.next())) i.remove();
        }
        for (Iterator<Map.Entry<UUID, Long>> i = taserati.entrySet().iterator(); i.hasNext(); ) {
            var e = i.next();
            Player p = getServer().getPlayer(e.getKey());
            if (p == null || ora >= e.getValue()) {
                if (p != null) {
                    scioglie(p, chiaveFermo);
                    Stati.lega(p.getUniqueId(), ammanettato(p));
                }
                i.remove();
            } else if (ora % 4 == 0) {
                p.getWorld().spawnParticle(Particle.ELECTRIC_SPARK, p.getLocation().add(0, 1, 0), 6, .3, .5, .3, 0.05);
                p.sendActionBar(Component.text(Testo.sc("bzzzz"), NamedTextColor.YELLOW));
            }
        }
        for (var e : polsi.entrySet()) {
            Player p = getServer().getPlayer(e.getKey());
            if (p == null) continue;
            ItemDisplay d = e.getValue();
            if (!d.isValid() || !d.getWorld().equals(p.getWorld())) {
                getServer().getScheduler().runTask(this, () -> { if (p.isOnline() && ammanettato(p)) mettiPolsi(p); });
                continue;
            }
            d.teleport(davanti(p, 0, p.isSneaking() ? 0.64 : 0.762));
        }
        if (ora % 2 == 0) scorta();
        if (ora % 4 == 0) {
            for (UUID id : polsi.keySet()) {
                Player p = getServer().getPlayer(id);
                if (p == null || !ammanettato(p)) continue;
                visuale(p);
                if (ora % 20 == 0 && !taserato(p) && !p.isInsideVehicle()) {
                    p.sendActionBar(Testo.t("sei ammanettato", Testo.ROSSO));
                }
            }
        }
    }

    private void scorta() {
        for (Iterator<Map.Entry<UUID, UUID>> i = scorte.entrySet().iterator(); i.hasNext(); ) {
            var e = i.next();
            Player preso = getServer().getPlayer(e.getKey()), agente = getServer().getPlayer(e.getValue());
            if (preso == null || agente == null || !preso.getWorld().equals(agente.getWorld()) || !ammanettato(preso)) {
                i.remove();
                continue;
            }
            if (preso.isInsideVehicle() || taserato(preso)) continue;
            double d = preso.getLocation().distance(agente.getLocation());
            if (d > 8) preso.teleport(agente.getLocation());
            else if (d > 2) {
                Vector v = agente.getLocation().toVector().subtract(preso.getLocation().toVector()).normalize().multiply(0.28);
                v.setY(preso.getLocation().getY() < agente.getLocation().getY() - 0.4 ? 0.36 : preso.getVelocity().getY());
                preso.setVelocity(v);
            }
        }
    }

    // ------------------------------------------------------------------ uso degli oggetti

    /** Un clic puo' arrivare due volte (entita' e aria): se ne conta uno ogni 5 tick. */
    private boolean nuovoClic(Player p) {
        Long u = clic.get(p.getUniqueId());
        if (u != null && ora - u < 5) return false;
        clic.put(p.getUniqueId(), ora);
        return true;
    }

    @EventHandler(priority = EventPriority.LOWEST)
    public void onSu(PlayerInteractEntityEvent e) {
        Player p = e.getPlayer();
        if (bloccato(p)) {
            e.setCancelled(true);
            return;
        }
        if (e.getHand() != EquipmentSlot.HAND || Percorso.in(p.getUniqueId())) return;
        String tipo = Oggetti.tipo(p.getInventory().getItemInMainHand());
        if (tipo == null || !(tipo.equals("manette") || tipo.equals("paletta") || tipo.equals("taser") || tipo.equals("verbale"))) return;
        if (!(e.getRightClicked() instanceof Player altro) || altro.hasMetadata("NPC")) return;
        e.setCancelled(true);
        if (!agente(p)) {
            p.sendMessage(Testo.msg("solo le forze dell'ordine in servizio", Testo.ROSSO));
            return;
        }
        if (!nuovoClic(p) || Percorso.in(altro.getUniqueId())) return;
        switch (tipo) {
            case "manette" -> inizia(ammanettato(altro) ? Tipo.SMANETTA : Tipo.MANETTE, p, altro);
            case "paletta" -> inizia(Tipo.CONTROLLO, p, altro);
            case "verbale" -> verbale(p, altro);
            default -> spara(p);
        }
    }

    @EventHandler(priority = EventPriority.LOWEST)
    public void onUsa(PlayerInteractEvent e) {
        Player p = e.getPlayer();
        if (bloccato(p)) {
            if (e.getAction() != Action.PHYSICAL) e.setCancelled(true);
            return;
        }
        if (e.getHand() != EquipmentSlot.HAND || (e.getAction() != Action.RIGHT_CLICK_AIR && e.getAction() != Action.RIGHT_CLICK_BLOCK)) return;
        if (!"taser".equals(Oggetti.tipo(e.getItem()))) return;
        e.setCancelled(true);
        if (!agente(p)) p.sendMessage(Testo.msg("solo le forze dell'ordine in servizio", Testo.ROSSO));
        else if (nuovoClic(p)) spara(p);
    }

    @EventHandler(priority = EventPriority.LOW)
    public void onColpo(EntityDamageByEntityEvent e) {
        if (!(e.getDamager() instanceof Player p)) return;
        if (bloccato(p)) {
            e.setCancelled(true);
            return;
        }
        if (!(e.getEntity() instanceof Player preso)) return;
        String tipo = Oggetti.tipo(p.getInventory().getItemInMainHand());
        if ("manette".equals(tipo) && agente(p) && ammanettato(preso)) {
            e.setCancelled(true);
            if (!nuovoClic(p)) return;
            if (p.getUniqueId().equals(scorte.get(preso.getUniqueId()))) {
                scorte.remove(preso.getUniqueId());
                dice(preso, p, "ha smesso di scortarti", Testo.GRIGIO);
                dice(p, preso, "non e' piu' scortato", Testo.GRIGIO);
            } else {
                scorte.put(preso.getUniqueId(), p.getUniqueId());
                dice(preso, p, "ti sta scortando", Testo.ORO);
                dice(p, preso, "ti segue: colpisci di nuovo per fermarlo", Testo.VERDE);
            }
        } else if ("manganello".equals(tipo) && agente(p)) {
            e.setDamage(3);
            preso.addPotionEffect(new PotionEffect(PotionEffectType.SLOWNESS, 40, 1, false, false, true));
            preso.getWorld().playSound(preso.getLocation(), Sound.ENTITY_PLAYER_ATTACK_STRONG, 1f, 0.7f);
        }
    }

    // ------------------------------------------------------------------ chi e' bloccato non fa niente

    private void ferma(Player p, Cancellable e) {
        if (bloccato(p)) e.setCancelled(true);
    }

    @EventHandler public void onRompe(BlockBreakEvent e) { ferma(e.getPlayer(), e); }
    @EventHandler public void onPiazza(BlockPlaceEvent e) { ferma(e.getPlayer(), e); }
    @EventHandler public void onButta(PlayerDropItemEvent e) { ferma(e.getPlayer(), e); }
    @EventHandler public void onScambia(PlayerSwapHandItemsEvent e) { ferma(e.getPlayer(), e); }
    @EventHandler public void onSlot(PlayerItemHeldEvent e) { ferma(e.getPlayer(), e); }
    @EventHandler public void onMangia(PlayerItemConsumeEvent e) { ferma(e.getPlayer(), e); }

    /** Ammanettato: puo' salire (dietro). Taserato: niente. */
    @EventHandler(priority = EventPriority.LOWEST)
    public void onVeicolo(VeicoloClickEvent e) {
        if (taserato(e.getPlayer())) e.setCancelled(true);
        else if (ammanettato(e.getPlayer())) e.soloPasseggero();
    }

    /** Taserato: fermo sul posto (puo' solo cadere e guardarsi attorno). */
    @EventHandler(priority = EventPriority.LOWEST)
    public void onMuove(PlayerMoveEvent e) {
        if (!taserato(e.getPlayer()) || e.getPlayer().isInsideVehicle()) return;
        Location da = e.getFrom(), a = e.getTo();
        if (da.getX() == a.getX() && da.getZ() == a.getZ() && a.getY() <= da.getY()) return;
        Location fermo = da.clone();
        fermo.setY(Math.min(da.getY(), a.getY()));
        fermo.setYaw(a.getYaw());
        fermo.setPitch(a.getPitch());
        e.setTo(fermo);
    }

    /** Sicurezza in piu': se ha WeaponMechanics, un'arma non spara proprio. */
    @SuppressWarnings("unchecked")
    private void bloccaArmi() {
        if (getServer().getPluginManager().getPlugin("WeaponMechanics") == null) return;
        try {
            var classe = (Class<? extends org.bukkit.event.Event>) Class.forName(
                    "me.deecaad.weaponmechanics.weapon.weaponevents.WeaponPreShootEvent", true,
                    getServer().getPluginManager().getPlugin("WeaponMechanics").getClass().getClassLoader());
            var chi = classe.getMethod("getShooter");
            getServer().getPluginManager().registerEvent(classe, this, EventPriority.LOWEST, (l, ev) -> {
                try {
                    if (ev instanceof Cancellable c && chi.invoke(ev) instanceof Player p && bloccato(p)) c.setCancelled(true);
                } catch (ReflectiveOperationException ignored) {
                    // evento diverso da quello atteso: basta la mano vuota
                }
            }, this);
        } catch (ReflectiveOperationException e) {
            getLogger().info("WeaponMechanics: blocco extra non disponibile (resta la mano vuota)");
        }
    }

    @EventHandler public void onApre(InventoryOpenEvent e) { if (e.getPlayer() instanceof Player p) ferma(p, e); }
    @EventHandler public void onClic(InventoryClickEvent e) { if (e.getWhoClicked() instanceof Player p) ferma(p, e); }
    @EventHandler public void onRaccoglie(EntityPickupItemEvent e) { if (e.getEntity() instanceof Player p) ferma(p, e); }

    @EventHandler(priority = EventPriority.LOWEST)
    public void onComando(PlayerCommandPreprocessEvent e) {
        if (!bloccato(e.getPlayer()) || e.getPlayer().hasPermission("scirocca.admin")) return;
        String c = e.getMessage().substring(1).split(" ")[0].toLowerCase();
        if (PERMESSI.contains(c)) return;
        e.setCancelled(true);
        e.getPlayer().sendMessage(Testo.msg("non puoi usare comandi adesso", Testo.ROSSO));
    }

    @EventHandler
    public void onEntra(PlayerJoinEvent e) {
        getServer().getScheduler().runTaskLater(this, () -> {
            if (e.getPlayer().isOnline()) ripristina(e.getPlayer());
        }, 20L);
    }

    @EventHandler
    public void onEsce(PlayerQuitEvent e) {
        UUID chi = e.getPlayer().getUniqueId();
        togli(polsi.remove(chi));
        if (taserati.remove(chi) != null) scioglie(e.getPlayer(), chiaveFermo);
        Stati.lega(chi, false);
        scorte.remove(chi);
        scorte.values().removeIf(chi::equals);
    }

    @EventHandler
    public void onMuore(PlayerDeathEvent e) {
        Player p = e.getPlayer();
        if (ammanettato(p)) libera(p);
        if (taserati.remove(p.getUniqueId()) != null) scioglie(p, chiaveFermo);
        Stati.lega(p.getUniqueId(), false);
    }

    // ------------------------------------------------------------------ arresto

    private static final int[] PENE = {5, 10, 15};
    private static final String[] REATI = {"furto", "aggressione", "rapina", "omicidio", "resistenza a pubblico ufficiale",
            "porto d'armi abusivo", "guida pericolosa"};

    private boolean arrestabile(Player agente, Player preso) {
        String no = !ammanettato(preso) ? "prima devi ammanettarlo"
                : !agente.getWorld().equals(preso.getWorld()) || agente.getLocation().distance(preso.getLocation()) > 6 ? "e' troppo lontano"
                : null;
        if (no != null) agente.sendMessage(Testo.msg(no, Testo.ROSSO));
        return no == null;
    }

    private void verbale(Player agente, Player preso) {
        if (!arrestabile(agente, preso)) return;
        Menu m = new Menu("elenco28", "verbale: il reato");
        List<Integer> posti = m.zona("elenco");
        for (int i = 0; i < REATI.length; i++) {
            String reato = REATI[i];
            m.metti(posti.get(7 + i), Oggetti.icona("btn_info", Testo.t(reato, NamedTextColor.WHITE)), c -> pene(agente, preso, reato));
        }
        m.metti(m.casella("chiudi"), Oggetti.icona("btn_x", Testo.t("chiudi", Testo.ROSSO)), c -> agente.closeInventory());
        m.apri(agente);
    }

    private void pene(Player agente, Player preso, String reato) {
        Menu m = new Menu("elenco28", "verbale: la pena");
        List<Integer> posti = m.zona("elenco");
        for (int i = 0; i < PENE.length; i++) {
            int minuti = PENE[i];
            m.metti(posti.get(9 + i), Oggetti.icona("btn_info", Testo.t(minuti + " minuti", Testo.ORO)), c -> {
                agente.closeInventory();
                arresta(agente, preso, minuti, reato);
            });
        }
        m.metti(m.casella("chiudi"), Oggetti.icona("btn_x", Testo.t("chiudi", Testo.ROSSO)), c -> agente.closeInventory());
        m.apri(agente);
    }

    private void arresta(Player agente, Player preso, int minuti, String motivo) {
        if (!preso.isOnline() || !agente(agente) || !arrestabile(agente, preso)) return;
        Prigioni carceri = getServer().getServicesManager().load(Prigioni.class);
        if (carceri == null) {
            agente.sendMessage(Testo.msg("il plugin delle carceri non c'e'", Testo.ROSSO));
            return;
        }
        preso.leaveVehicle();
        if (!carceri.arresta(nome(agente), preso, minuti, motivo)) {
            agente.sendMessage(Testo.msg("non ci sono celle: un admin deve usare /cella crea", Testo.ROSSO));
            return;
        }
        libera(preso);
        agente.sendMessage(Testo.msg("arrestato: ", Testo.VERDE).append(Testo.n(nome(preso), NamedTextColor.WHITE))
                .append(Testo.t(" (" + Math.min(15, minuti) + " minuti)", Testo.VERDE)));
    }

    // ------------------------------------------------------------------ comandi

    private void armeria(Player p) {
        Menu m = new Menu("elenco28", "armeria");
        List<Integer> posti = m.zona("elenco");
        String corpo = corpo(p);
        ItemStack[] roba = {Equipaggiamento.manette(), Equipaggiamento.paletta(), Equipaggiamento.manganello(),
                Equipaggiamento.taser(), Equipaggiamento.scudo(corpo),
                Equipaggiamento.scudoNero(), Vestiti.giubbotto(), Equipaggiamento.verbale(),
                Armi.colpi("pistola", 4), Armi.colpi("smg", 4), Armi.colpi("fucile", 4), Armi.colpi("pompa", 4),
                Armi.colpi("precisione", 4)};
        for (int i = 0; i < roba.length; i++) {
            ItemStack cosa = roba[i];
            m.metti(posti.get(7 + i), cosa, c -> {
                for (ItemStack s : p.getInventory().getContents()) {
                    if (Oggetti.tipo(cosa).equals(Oggetti.tipo(s))) {
                        p.sendMessage(Testo.msg("ce l'hai gia'", Testo.ROSSO));
                        return;
                    }
                }
                p.getInventory().addItem(cosa.clone()).values().forEach(r -> p.getWorld().dropItem(p.getLocation(), r));
                p.playSound(p.getLocation(), Sound.ITEM_ARMOR_EQUIP_IRON, 1f, 1f);
            });
        }
        m.metti(m.casella("chiudi"), Oggetti.icona("btn_x", Testo.t("chiudi", Testo.ROSSO)), c -> p.closeInventory());
        m.apri(p);
    }

    @Override
    public boolean onCommand(CommandSender s, Command cmd, String label, String[] a) {
        if (cmd.getName().equals("smanetta")) {
            Player t = a.length == 1 ? getServer().getPlayerExact(a[0]) : null;
            if (t == null) s.sendMessage(Testo.msg("/smanetta <giocatore>", Testo.GRIGIO));
            else {
                libera(t);
                s.sendMessage(Testo.msg(t.getName() + " non ha piu' le manette", Testo.VERDE));
            }
            return true;
        }
        if (cmd.getName().equals("arresta")) {
            if (!(s instanceof Player p)) return true;
            Player t = a.length >= 2 ? getServer().getPlayerExact(a[0]) : null;
            int minuti = 0;
            try {
                if (a.length >= 2) minuti = Integer.parseInt(a[1]);
            } catch (NumberFormatException ignored) {
                // resta 0: si mostra l'uso
            }
            if (!agente(p) || bloccato(p)) p.sendMessage(Testo.msg("solo le forze dell'ordine in servizio", Testo.ROSSO));
            else if (t == null || t == p || minuti < 1 || minuti > 15) p.sendMessage(Testo.msg("/arresta <giocatore> <minuti 1-15> [motivo]", Testo.GRIGIO));
            else arresta(p, t, minuti, a.length > 2 ? String.join(" ", java.util.Arrays.copyOfRange(a, 2, a.length)) : "reato");
            return true;
        }
        if (s instanceof Player p) {
            if (!agente(p) || bloccato(p)) p.sendMessage(Testo.msg("solo le forze dell'ordine in servizio", Testo.ROSSO));
            else armeria(p);
        }
        return true;
    }
}
