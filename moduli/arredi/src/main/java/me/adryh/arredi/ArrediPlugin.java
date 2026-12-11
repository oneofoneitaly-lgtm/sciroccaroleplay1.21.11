package me.adryh.arredi;

import io.papermc.paper.event.player.PrePlayerAttackEntityEvent;
import me.adryh.base.Menu;
import me.adryh.base.Testo;
import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.GameMode;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.Sound;
import org.bukkit.block.Block;
import org.bukkit.block.BlockFace;
import org.bukkit.block.data.type.Light;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.ArmorStand;
import org.bukkit.entity.Entity;
import org.bukkit.entity.Interaction;
import org.bukkit.entity.ItemDisplay;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.block.Action;
import org.bukkit.event.block.BlockBreakEvent;
import org.bukkit.event.player.PlayerInteractEntityEvent;
import org.bukkit.event.player.PlayerInteractEvent;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.util.Transformation;
import org.joml.Quaternionf;
import org.joml.Vector3f;
import org.bukkit.event.entity.EntityDismountEvent;

import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Arredi: si prendono da /arredi, si piazzano col destro su un blocco (il fronte guarda chi li mette),
 * si tolgono accovacciandosi e cliccando col sinistro. Ogni arredo e' un ItemDisplay; quelli solidi hanno
 * delle barriere, le sedute e gli oggetti sottili un'entita' Interaction.
 */
public final class ArrediPlugin extends JavaPlugin implements Listener {
    private record Arredo(String id, String nome, String categoria, int alto, List<List<Integer>> solidi,
                          List<List<Number>> sedute, boolean luce, boolean parete, boolean soffitto, float scala) {}

    private final Map<String, Arredo> arredi = new LinkedHashMap<>();
    private final Map<String, String> categorie = new LinkedHashMap<>();
    private final Map<java.util.UUID, Long> ultimoPiazzato = new java.util.HashMap<>();
    private NamespacedKey chiaveArredo, chiaveCapo, chiaveCelle, chiaveSeduta, chiaveSedia;

    @Override
    @SuppressWarnings("unchecked")
    public void onEnable() {
        chiaveArredo = new NamespacedKey(this, "arredo");
        chiaveCapo = new NamespacedKey(this, "capo");
        chiaveCelle = new NamespacedKey(this, "celle");
        chiaveSeduta = new NamespacedKey(this, "seduta");
        chiaveSedia = new NamespacedKey(this, "sedia");
        carica("arredi.yml");
        carica("arredi_citta.yml");                     // oggetti del City Pack (modelli nel pacchetto extra)
        getServer().getPluginManager().registerEvents(this, this);
        Strade strade = new Strade(this);
        getServer().getPluginManager().registerEvents(strade, this);
        getCommand("strade").setExecutor(strade);
    }

    @SuppressWarnings("unchecked")
    private void carica(String file) {
        YamlConfiguration y = YamlConfiguration.loadConfiguration(
                new InputStreamReader(getResource(file), StandardCharsets.UTF_8));
        ConfigurationSection c = y.getConfigurationSection("categorie");
        for (String k : c.getKeys(false)) categorie.put(k, c.getString(k));
        ConfigurationSection a = y.getConfigurationSection("arredi");
        for (String k : a.getKeys(false)) {
            ConfigurationSection s = a.getConfigurationSection(k);
            arredi.put(k, new Arredo(k, s.getString("nome"), s.getString("categoria"), s.getInt("alto"),
                    (List<List<Integer>>) s.getList("solidi", List.of()),
                    (List<List<Number>>) s.getList("sedute", List.of()), s.getBoolean("luce"),
                    s.getBoolean("parete"), s.getBoolean("soffitto"), (float) s.getDouble("scala", 2)));
        }
    }

    @Override
    public void onDisable() {
        for (Player p : getServer().getOnlinePlayers()) alzati(p);
    }

    // ------------------------------------------------------------------ menu

    @Override
    public boolean onCommand(CommandSender s, Command cmd, String label, String[] args) {
        if (!(s instanceof Player p)) return true;
        menu(p, categorie.keySet().iterator().next());
        return true;
    }

    private ItemStack oggetto(Arredo a, int quanti) {
        ItemStack item = new ItemStack(Material.PAPER, quanti);
        ItemMeta m = item.getItemMeta();
        m.setItemModel(new NamespacedKey("veicoli", "arr_" + a.id()));
        m.displayName(Testo.t(a.nome(), Testo.ORO));
        String dove = a.parete() ? "destro su un muro: appendi" : a.soffitto() ? "destro sul soffitto (o a terra)"
                : "destro su un blocco: piazza";
        m.lore(List.of(Testo.t(dove, Testo.GRIGIO),
                Testo.t("accovacciato + sinistro: togli", Testo.GRIGIO)));
        m.getPersistentDataContainer().set(chiaveArredo, PersistentDataType.STRING, a.id());
        item.setItemMeta(m);
        return item;
    }

    private void menu(Player p, String categoria) {
        Menu menu = new Menu("arredi", categorie.get(categoria));
        List<Integer> schede = menu.zona("schede");
        int i = 0;
        for (var voce : categorie.entrySet()) {
            Arredo primo = arredi.values().stream().filter(a -> a.categoria().equals(voce.getKey())).findFirst().orElse(null);
            if (primo == null || i >= schede.size()) continue;
            ItemStack icona = oggetto(primo, 1);
            ItemMeta m = icona.getItemMeta();
            boolean scelta = voce.getKey().equals(categoria);
            m.displayName(Testo.t(voce.getValue(), scelta ? Testo.VERDE : NamedTextColor.WHITE));
            m.lore(List.of(Testo.t(scelta ? "sei qui" : "clic per aprire", Testo.GRIGIO)));
            m.setEnchantmentGlintOverride(scelta);
            icona.setItemMeta(m);
            String id = voce.getKey();
            menu.metti(schede.get(i++), icona, t -> menu(p, id));
        }
        List<Integer> caselle = menu.zona("elenco");
        int n = 0;
        for (Arredo a : arredi.values()) {
            if (!a.categoria().equals(categoria) || n >= caselle.size()) continue;
            ItemStack icona = oggetto(a, 1);
            ItemMeta m = icona.getItemMeta();
            m.lore(List.of(Testo.t("clic: 1", Testo.GRIGIO), Testo.t("shift + clic: 16", Testo.GRIGIO)));
            icona.setItemMeta(m);
            menu.metti(caselle.get(n++), icona, t -> p.getInventory().addItem(oggetto(a, t.isShiftClick() ? 16 : 1)));
        }
        ItemStack chiudi = new ItemStack(Material.BARRIER);
        ItemMeta m = chiudi.getItemMeta();
        m.displayName(Testo.t("chiudi", Testo.ROSSO));
        chiudi.setItemMeta(m);
        menu.metti(menu.casella("chiudi"), chiudi, t -> p.closeInventory());
        menu.apri(p);
    }

    // ------------------------------------------------------------------ piazzare

    /** (x, z) locali dell'arredo girati di q quarti di giro. */
    private static int[] gira(int x, int z, int q) {
        return switch (q) {
            case 1 -> new int[]{-z, x};
            case 2 -> new int[]{-x, -z};
            case 3 -> new int[]{z, -x};
            default -> new int[]{x, z};
        };
    }

    private static double[] gira(double x, double z, int q) {
        return switch (q) {
            case 1 -> new double[]{-z, x};
            case 2 -> new double[]{-x, -z};
            case 3 -> new double[]{z, -x};
            default -> new double[]{x, z};
        };
    }

    @EventHandler
    public void onPiazza(PlayerInteractEvent e) {
        if (me.adryh.base.Stati.legato(e.getPlayer())) return;
        if (e.getHand() != EquipmentSlot.HAND || e.getAction() != Action.RIGHT_CLICK_BLOCK) return;
        ItemStack inMano = e.getItem();
        if (inMano == null || !inMano.hasItemMeta()) return;
        String id = inMano.getItemMeta().getPersistentDataContainer().get(chiaveArredo, PersistentDataType.STRING);
        Arredo a = id == null ? null : arredi.get(id);
        if (a == null) return;
        e.setCancelled(true);
        Player p = e.getPlayer();
        if (!p.hasPermission("scirocca.arredi")) return;
        // un clic = un arredo: il client puo' ripetere il destro (o tenerlo premuto) e ne metteva due
        long ora = System.currentTimeMillis();
        Long prima = ultimoPiazzato.put(p.getUniqueId(), ora);
        if (prima != null && ora - prima < 350) return;
        Block cliccato = e.getClickedBlock();
        Block base = cliccato.isReplaceable() ? cliccato : cliccato.getRelative(e.getBlockFace());
        // il fronte guarda chi piazza
        int q = Math.floorMod(Math.round((p.getLocation().getYaw() + 180f) / 90f), 4);
        // cartelli: sul muro cliccato guardano in fuori
        if (a.parete() && e.getBlockFace().getModY() == 0) {
            q = switch (e.getBlockFace()) {
                case WEST -> 1;
                case NORTH -> 2;
                case EAST -> 3;
                default -> 0;
            };
        }

        List<Block> celle = new ArrayList<>();
        for (List<Integer> s : a.solidi()) {
            int[] o = gira(-s.get(0), s.get(2), q);
            celle.add(base.getRelative(o[0], s.get(1), o[1]));
        }
        if (!base.isReplaceable() || celle.stream().anyMatch(b -> !b.isReplaceable())) {
            p.sendActionBar(Testo.t("qui non c'e' spazio", Testo.ROSSO));
            return;
        }

        // quelli appesi: sotto il soffitto cliccato, altrimenti sospesi a 3 blocchi da terra
        double fondo = !a.soffitto() ? 0 : e.getBlockFace() == BlockFace.DOWN ? 1 - a.alto() / 16.0 : 3;
        Location centro = base.getLocation().add(0.5, fondo + a.alto() / 32.0, 0.5);
        centro.setYaw(q * 90f);
        ItemDisplay d = centro.getWorld().spawn(centro, ItemDisplay.class, x -> {
            x.setItemStack(oggetto(a, 1));
            x.setTransformation(new Transformation(new Vector3f(), new Quaternionf(), new Vector3f(a.scala(), a.scala(), a.scala()), new Quaternionf()));
            x.setPersistent(true);
        });
        String capo = d.getUniqueId().toString();
        d.getPersistentDataContainer().set(chiaveArredo, PersistentDataType.STRING, a.id());
        d.getPersistentDataContainer().set(chiaveCapo, PersistentDataType.STRING, capo);

        StringBuilder salvate = new StringBuilder();
        for (Block b : celle) {
            b.setType(Material.BARRIER, false);
            salvate.append(b.getX()).append(',').append(b.getY()).append(',').append(b.getZ()).append(';');
        }
        if (a.luce()) {
            Block sopra = base.getRelative(0, 1, 0);
            if (sopra.getType().isAir()) {
                Light luce = (Light) Material.LIGHT.createBlockData();
                luce.setLevel(14);
                sopra.setBlockData(luce, false);
                salvate.append(sopra.getX()).append(',').append(sopra.getY()).append(',').append(sopra.getZ()).append(';');
            }
        }
        d.getPersistentDataContainer().set(chiaveCelle, PersistentDataType.STRING, salvate.toString());

        for (List<Number> s : a.sedute()) {
            // [verso destra, altezza in pixel, avanti]: destra e avanti in blocchi, anche con la virgola
            double[] o = gira(-s.get(0).doubleValue(), s.size() > 2 ? s.get(2).doubleValue() : 0.0, q);
            int h = s.get(1).intValue();
            interazione(base.getLocation().add(0.5 + o[0], 0, 0.5 + o[1]), capo, 0.7f, h / 16f + 0.2f, h);
        }
        if (a.sedute().isEmpty() && celle.isEmpty()) {
            interazione(base.getLocation().add(0.5, fondo, 0.5), capo, 0.8f, Math.max(0.2f, a.alto() / 16f), -1);
        }
        p.playSound(centro, Sound.BLOCK_WOOD_PLACE, 1f, 1f);
        if (p.getGameMode() != GameMode.CREATIVE) inMano.setAmount(inMano.getAmount() - 1);
    }

    private void interazione(Location dove, String capo, float largo, float alto, int seduta) {
        dove.getWorld().spawn(dove, Interaction.class, x -> {
            x.setInteractionWidth(largo);
            x.setInteractionHeight(alto);
            x.setPersistent(true);
            x.getPersistentDataContainer().set(chiaveCapo, PersistentDataType.STRING, capo);
            if (seduta >= 0) {
                x.setRotation(0, 0);
                x.getPersistentDataContainer().set(chiaveSeduta, PersistentDataType.INTEGER, seduta);
            }
        });
    }

    // ------------------------------------------------------------------ togliere

    /** L'arredo che occupa quel blocco con le sue barriere (o la sua luce). */
    private ItemDisplay padrone(Block b) {
        String cella = b.getX() + "," + b.getY() + "," + b.getZ() + ";";
        for (Entity x : b.getWorld().getNearbyEntities(b.getLocation(), 5, 5, 5)) {
            if (!(x instanceof ItemDisplay d)) continue;
            String celle = d.getPersistentDataContainer().get(chiaveCelle, PersistentDataType.STRING);
            if (celle != null && (";" + celle).contains(";" + cella)) return d;
        }
        return null;
    }

    private void togli(Player p, ItemDisplay d) {
        Arredo a = arredi.get(d.getPersistentDataContainer().get(chiaveArredo, PersistentDataType.STRING));
        String capo = d.getUniqueId().toString();
        String celle = d.getPersistentDataContainer().get(chiaveCelle, PersistentDataType.STRING);
        if (celle != null && !celle.isEmpty()) {
            for (String cella : celle.split(";")) {
                String[] c = cella.split(",");
                Block b = d.getWorld().getBlockAt(Integer.parseInt(c[0]), Integer.parseInt(c[1]), Integer.parseInt(c[2]));
                if (b.getType() == Material.BARRIER || b.getType() == Material.LIGHT) b.setType(Material.AIR, false);
            }
        }
        for (Entity x : d.getNearbyEntities(5, 5, 5)) {
            if (x instanceof Interaction && capo.equals(x.getPersistentDataContainer().get(chiaveCapo, PersistentDataType.STRING))) {
                x.remove();
            }
        }
        p.playSound(d.getLocation(), Sound.BLOCK_WOOD_BREAK, 1f, 1f);
        d.remove();
        if (a != null && p.getGameMode() != GameMode.CREATIVE) p.getInventory().addItem(oggetto(a, 1));
    }

    private static boolean puoTogliere(Player p) {
        return p.isSneaking() && p.hasPermission("scirocca.arredi");
    }

    @EventHandler
    public void onColpisceBlocco(PlayerInteractEvent e) {
        if (me.adryh.base.Stati.legato(e.getPlayer())) return;
        if (e.getAction() != Action.LEFT_CLICK_BLOCK || e.getClickedBlock().getType() != Material.BARRIER) return;
        ItemDisplay d = padrone(e.getClickedBlock());
        if (d == null) return;
        e.setCancelled(true);
        if (puoTogliere(e.getPlayer())) togli(e.getPlayer(), d);
    }

    /** In creativa le barriere si romperebbero con un colpo, lasciando l'arredo in aria. */
    @EventHandler(ignoreCancelled = true)
    public void onRompe(BlockBreakEvent e) {
        if (e.getBlock().getType() == Material.BARRIER && padrone(e.getBlock()) != null) e.setCancelled(true);
    }

    @EventHandler
    public void onColpisce(PrePlayerAttackEntityEvent e) {
        if (!(e.getAttacked() instanceof Interaction i)) return;
        String capo = i.getPersistentDataContainer().get(chiaveCapo, PersistentDataType.STRING);
        if (capo == null) return;
        e.setCancelled(true);
        if (!puoTogliere(e.getPlayer())) return;
        for (Entity x : i.getNearbyEntities(5, 5, 5)) {
            if (x instanceof ItemDisplay d && d.getUniqueId().toString().equals(capo)) {
                togli(e.getPlayer(), d);
                return;
            }
        }
        i.remove();     // arredo gia' sparito: resta solo il suo punto cliccabile
    }

    // ------------------------------------------------------------------ sedersi

    @EventHandler
    public void onSiede(PlayerInteractEntityEvent e) {
        if (me.adryh.base.Stati.legato(e.getPlayer())) return;
        if (e.getHand() != EquipmentSlot.HAND || !(e.getRightClicked() instanceof Interaction i)) return;
        Integer h = i.getPersistentDataContainer().get(chiaveSeduta, PersistentDataType.INTEGER);
        if (h == null) return;
        e.setCancelled(true);
        Player p = e.getPlayer();
        if (p.isSneaking() || p.isInsideVehicle()) return;
        Location dove = i.getLocation().add(0, h / 16.0, 0);
        if (dove.getNearbyEntitiesByType(ArmorStand.class, 0.3).stream()
                .anyMatch(x -> !x.getPassengers().isEmpty())) return;            // posto occupato
        dove.setYaw(p.getLocation().getYaw());
        ArmorStand sedia = dove.getWorld().spawn(dove, ArmorStand.class, x -> {
            x.setMarker(true);
            x.setInvisible(true);
            x.setPersistent(false);
            x.getPersistentDataContainer().set(chiaveSedia, PersistentDataType.BYTE, (byte) 1);
        });
        sedia.addPassenger(p);
    }

    private void alzati(Player p) {
        Entity v = p.getVehicle();
        if (v != null && v.getPersistentDataContainer().has(chiaveSedia)) v.remove();
    }

    @EventHandler
    public void onAlzato(EntityDismountEvent e) {
        Entity sedia = e.getDismounted();
        if (!sedia.getPersistentDataContainer().has(chiaveSedia)) return;
        Entity chi = e.getEntity();
        getServer().getScheduler().runTask(this, () -> {
            sedia.remove();
            if (chi.isValid()) chi.teleport(chi.getLocation().add(0, 0.5, 0));
        });
    }

    @EventHandler
    public void onEsce(PlayerQuitEvent e) {
        alzati(e.getPlayer());
    }
}
