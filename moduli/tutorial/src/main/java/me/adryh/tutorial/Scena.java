package me.adryh.tutorial;

import io.papermc.paper.datacomponent.item.ResolvableProfile;
import me.adryh.base.Testo;
import net.kyori.adventure.key.Key;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.text.format.ShadowColor;
import org.bukkit.Bukkit;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.Particle;
import org.bukkit.Sound;
import org.bukkit.entity.Display;
import org.bukkit.entity.Entity;
import org.bukkit.entity.ItemDisplay;
import org.bukkit.entity.Mannequin;
import org.bukkit.entity.Player;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.util.Transformation;
import org.joml.Quaternionf;
import org.joml.Vector3f;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.function.Consumer;

/** Tutto quello che si vede nell'aeroporto: personaggi, frecce, scanner e porta scorrevole. */
final class Scena {
    /** carattere della targhetta "carabinieri" nel font rp:tag (ordine di interfaccia.yml). */
    private static final char TAG_CARABINIERI = '';

    private final TutorialPlugin plugin;
    private final Dati dati;
    private final Testi testi;
    private final NamespacedKey chiave;
    private final Map<String, Entity> vive = new HashMap<>();
    private long scannerOccupatoFino;
    private boolean portaAperta;
    private int onda;

    Scena(TutorialPlugin plugin, Dati dati, Testi testi) {
        this.plugin = plugin;
        this.dati = dati;
        this.testi = testi;
        this.chiave = new NamespacedKey(plugin, "scena");
    }

    /** Il nome del personaggio dietro questa entita', oppure null. */
    String chi(Entity e) {
        String s = e.getPersistentDataContainer().get(chiave, PersistentDataType.STRING);
        return s != null && s.startsWith("npc:") ? s.substring(4) : null;
    }

    Location posizione(String npc) {
        return dati.punto("npc." + npc);
    }

    // ------------------------------------------------------------------ creazione

    private static boolean caricata(Location l) {
        return l.getWorld().isChunkLoaded(l.getBlockX() >> 4, l.getBlockZ() >> 4);
    }

    private static ItemStack oggetto(String modello) {
        ItemStack item = new ItemStack(Material.PAPER);
        ItemMeta m = item.getItemMeta();
        m.setItemModel(new NamespacedKey("rp", modello));
        item.setItemMeta(m);
        return item;
    }

    private void garantisci(String id, Location l, java.util.function.Supplier<Entity> crea) {
        Entity e = vive.get(id);
        if (e != null && e.isValid()) return;
        if (l == null || !caricata(l)) return;
        Entity nuovo = crea.get();
        vive.put(id, nuovo);
    }

    private ItemDisplay display(String id, Location dove, String modello, float scala, Consumer<ItemDisplay> altro) {
        return dove.getWorld().spawn(dove, ItemDisplay.class, d -> {
            d.setPersistent(false);
            d.getPersistentDataContainer().set(chiave, PersistentDataType.STRING, id);
            d.setItemStack(oggetto(modello));
            d.setItemDisplayTransform(ItemDisplay.ItemDisplayTransform.NONE);
            d.setTransformation(new Transformation(new Vector3f(), new Quaternionf(), new Vector3f(scala, scala, scala), new Quaternionf()));
            d.setViewRange(2f);
            altro.accept(d);
        });
    }

    private Entity personaggio(String npc, Location l) {
        return l.getWorld().spawn(l, Mannequin.class, m -> {
            m.setPersistent(false);
            m.setImmovable(true);
            m.setInvulnerable(true);
            m.setGravity(false);
            m.setSilent(true);
            m.setDescription(null);
            m.getPersistentDataContainer().set(chiave, PersistentDataType.STRING, "npc:" + npc);
            Component nome = Component.text(testi.nome(npc), NamedTextColor.WHITE);
            boolean carabiniere = npc.startsWith("carabiniere");
            if (carabiniere) {
                Component targa = Component.text(String.valueOf(TAG_CARABINIERI), NamedTextColor.WHITE)
                        .font(Key.key("rp", "tag")).shadowColor(ShadowColor.none());
                nome = Component.text().append(targa).append(Component.space()).append(nome).build();
                m.getEquipment().setItemInMainHand(arma());
                m.setVisibleByDefault(false);
            }
            m.customName(nome);
            m.setCustomNameVisible(true);
            m.setProfile(ResolvableProfile.resolvableProfile()
                    .skinPatch(skin -> skin.body(Key.key("rp", "entity/npc/" + npc)))
                    .build());
        });
    }

    /** L'arma di WeaponMechanics scelta nel config, altrimenti la pistola di scena. */
    private ItemStack arma() {
        String titolo = plugin.getConfig().getString("carabinieri-arma", "");
        if (!titolo.isBlank() && Bukkit.getPluginManager().isPluginEnabled("WeaponMechanics")) {
            try {
                Class<?> api = Class.forName("me.deecaad.weaponmechanics.WeaponMechanicsAPI");
                Object item = api.getMethod("generateWeapon", String.class).invoke(null, titolo);
                if (item instanceof ItemStack stack) return stack;
                plugin.getLogger().warning("Arma di WeaponMechanics non trovata: " + titolo);
            } catch (ReflectiveOperationException e) {
                plugin.getLogger().warning("WeaponMechanics non risponde: " + e);
            }
        }
        return oggetto("pistola_ordinanza");
    }

    /** Fa comparire quello che manca (all'avvio e quando si caricano i chunk). */
    void aggiorna() {
        for (String npc : dati.npc()) {
            Location l = posizione(npc);
            if (testi.personaggio(npc)) garantisci("npc:" + npc, l, () -> personaggio(npc, l));
        }
        for (Tappa t : Tappa.values()) {
            List<Location> elenco = dati.frecce(t);
            for (int i = 0; i < elenco.size(); i++) {
                String id = "freccia:" + t.id() + ":" + i;
                Location l = elenco.get(i).clone().add(0, 0.03, 0);
                garantisci(id, l, () -> display(id, l, "freccia", 1f, d -> {
                    d.setBrightness(new Display.Brightness(15, 15));
                    d.setVisibleByDefault(false);
                }));
            }
        }
        Location s = dati.punto("scanner");
        if (s != null) {
            Location su = s.clone().add(0, 1.0, 0);
            garantisci("scanner", su, () -> display("scanner", su, "scanner_fermo", 1f, d -> {}));
        }
        Location p = dati.punto("porta");
        if (p != null) {
            Location telaio = p.clone().add(0, 1.75, 0);
            garantisci("porta:telaio", telaio, () -> display("porta:telaio", telaio, "porta_telaio", 2f, d -> {}));
            for (String lato : List.of("sx", "dx")) {
                Location anta = p.clone().add(0, 1.5, 0);
                garantisci("porta:" + lato, anta, () -> {
                    ItemDisplay d = display("porta:" + lato, anta, "porta_" + lato, 2f, x -> {});
                    anta(d, lato, portaAperta, 0);
                    return d;
                });
            }
        }
    }

    /** Mostra a ogni giocatore solo le frecce della sua tappa e i carabinieri quando tocca a lui. */
    void visibilita(Player p, Tappa tappa, boolean illumina) {
        for (var voce : vive.entrySet()) {
            String id = voce.getKey();
            Entity e = voce.getValue();
            if (!e.isValid()) continue;
            if (id.startsWith("freccia:")) {
                if (tappa != null && id.startsWith("freccia:" + tappa.id() + ":")) p.showEntity(plugin, e);
                else p.hideEntity(plugin, e);
            } else if (id.startsWith("npc:carabiniere")) {
                if (tappa == null || tappa.ordinal() >= Tappa.CARABINIERI.ordinal()) {
                    if (!p.canSee(e)) {
                        p.showEntity(plugin, e);
                        if (illumina) {
                            p.spawnParticle(Particle.CLOUD, e.getLocation().add(0, 1, 0), 20, 0.3, 0.7, 0.3, 0.01);
                            p.playSound(e.getLocation(), Sound.ITEM_ARMOR_EQUIP_IRON, 1f, 0.8f);
                        }
                    }
                } else {
                    p.hideEntity(plugin, e);
                }
            }
        }
    }

    /** La luce che corre lungo le frecce. */
    void anima() {
        onda++;
        for (var voce : vive.entrySet()) {
            if (!voce.getKey().startsWith("freccia:") || !(voce.getValue() instanceof ItemDisplay d) || !d.isValid()) continue;
            int i = Integer.parseInt(voce.getKey().substring(voce.getKey().lastIndexOf(':') + 1));
            d.setItemStack(oggetto(Math.floorMod(onda - i, 4) == 0 ? "freccia_on" : "freccia"));
        }
    }

    // ------------------------------------------------------------------ scanner

    boolean sottoScanner(Location l) {
        Location s = dati.punto("scanner");
        return s != null && s.getWorld().equals(l.getWorld()) && Math.abs(l.getY() - s.getY()) < 1.5
                && Math.hypot(l.getX() - s.getX(), l.getZ() - s.getZ()) < 0.7;
    }

    private void schermo(String stato) {
        if (vive.get("scanner") instanceof ItemDisplay d && d.isValid()) d.setItemStack(oggetto("scanner_" + stato));
    }

    boolean scannerLibero() {
        return System.currentTimeMillis() > scannerOccupatoFino;
    }

    /** Il raggio scende lungo il passaggio, poi la luce diventa verde. */
    void controlla(Player p, Runnable superato) {
        Location s = dati.punto("scanner");
        scannerOccupatoFino = System.currentTimeMillis() + 5500;
        schermo("rosso");
        Location alto = s.clone().add(0, 2.3, 0);
        ItemDisplay raggio = display("raggio", alto, "raggio", 1f, d -> d.setBrightness(new Display.Brightness(15, 15)));
        Bukkit.getScheduler().runTaskLater(plugin, () -> muovi(raggio, -2.1f), 2L);
        Bukkit.getScheduler().runTaskLater(plugin, () -> muovi(raggio, 0f), 27L);
        for (int i = 0; i < 5; i++) {
            int n = i;
            Bukkit.getScheduler().runTaskLater(plugin,
                    () -> p.playSound(s, Sound.BLOCK_NOTE_BLOCK_BIT, 0.7f, 0.8f + n * 0.1f), 5L + i * 10L);
        }
        Bukkit.getScheduler().runTaskLater(plugin, () -> {
            raggio.remove();
            schermo("verde");
            p.playSound(s, Sound.BLOCK_NOTE_BLOCK_CHIME, 1f, 1.8f);
            superato.run();
        }, 56L);
        Bukkit.getScheduler().runTaskLater(plugin, () -> schermo("fermo"), 100L);
    }

    private static void muovi(ItemDisplay d, float y) {
        if (!d.isValid()) return;
        d.setInterpolationDelay(0);
        d.setInterpolationDuration(24);
        d.setTransformation(new Transformation(new Vector3f(0, y, 0), new Quaternionf(), new Vector3f(1, 1, 1), new Quaternionf()));
    }

    // ------------------------------------------------------------------ porta

    private static void anta(ItemDisplay d, String lato, boolean aperta, int durata) {
        // a 2x: ogni anta e' larga 1,5 blocchi, il centro sta a 0,75 dal mezzo della porta
        float segno = lato.equals("sx") ? -1 : 1;
        float x = segno * (aperta ? 2.05f : 0.75f);
        d.setInterpolationDelay(0);
        d.setInterpolationDuration(durata);
        d.setTransformation(new Transformation(new Vector3f(x, 0, 0), new Quaternionf(), new Vector3f(2, 2, 2), new Quaternionf()));
    }

    void porta(boolean aperta) {
        if (aperta == portaAperta) return;
        portaAperta = aperta;
        List<ItemDisplay> ante = new ArrayList<>();
        for (String lato : List.of("sx", "dx")) {
            if (vive.get("porta:" + lato) instanceof ItemDisplay d && d.isValid()) {
                anta(d, lato, aperta, 10);
                ante.add(d);
            }
        }
        if (!ante.isEmpty()) {
            ante.get(0).getWorld().playSound(ante.get(0).getLocation(),
                    aperta ? Sound.BLOCK_PISTON_EXTEND : Sound.BLOCK_PISTON_CONTRACT, 0.5f, 1.8f);
        }
    }

    void togli() {
        vive.values().forEach(Entity::remove);
        vive.clear();
        portaAperta = false;
    }
}
