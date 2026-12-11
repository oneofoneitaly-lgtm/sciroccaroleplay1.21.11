package me.adryh.citta;

import me.adryh.base.Testo;
import org.bukkit.Bukkit;
import org.bukkit.GameMode;
import org.bukkit.Material;
import org.bukkit.Sound;
import org.bukkit.Tag;
import org.bukkit.block.Block;
import org.bukkit.block.data.BlockData;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.block.BlockBreakEvent;
import org.bukkit.event.block.BlockPlaceEvent;
import org.bukkit.inventory.ItemStack;

import java.io.File;
import java.io.IOException;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

/** Minatore e boscaiolo: si scava, il blocco torna dopo un minuto, si vende all'NPC. */
final class Raccolta implements Listener {
    private final CittaPlugin plugin;
    /** blocchi rotti in attesa di tornare. */
    private final Map<Block, BlockData> attesa = new HashMap<>();
    /** tronchi e minerali messi a mano: non si rigenerano (altrimenti si moltiplicano). */
    private final Set<String> messi = new HashSet<>();
    private final File file;

    Raccolta(CittaPlugin plugin) {
        this.plugin = plugin;
        file = new File(plugin.getDataFolder(), "piazzati.yml");
        messi.addAll(YamlConfiguration.loadConfiguration(file).getStringList("blocchi"));
    }

    private static boolean legno(Material m) {
        return Tag.LOGS.isTagged(m);
    }

    private static boolean minerale(Material m) {
        return m.name().endsWith("_ORE") || m == Material.ANCIENT_DEBRIS;
    }

    private static String chiave(Block b) {
        return b.getWorld().getName() + ";" + b.getX() + ";" + b.getY() + ";" + b.getZ();
    }

    private void salva() {
        YamlConfiguration y = new YamlConfiguration();
        y.set("blocchi", new ArrayList<>(messi));
        try {
            y.save(file);
        } catch (IOException e) {
            plugin.getLogger().warning("Salvataggio blocchi fallito: " + e.getMessage());
        }
    }

    @EventHandler(priority = EventPriority.HIGH, ignoreCancelled = true)
    public void onRompi(BlockBreakEvent e) {
        Block b = e.getBlock();
        Player p = e.getPlayer();
        if (attesa.containsKey(b)) {
            e.setCancelled(true);
            return;
        }
        Material m = b.getType();
        if (!legno(m) && !minerale(m)) return;
        if (messi.remove(chiave(b))) {
            salva();
            return;
        }
        if (p.getGameMode() == GameMode.CREATIVE) return;
        ItemStack mano = p.getInventory().getItemInMainHand();
        String serve = legno(m) ? "_AXE" : "_PICKAXE";
        if (!mano.getType().name().endsWith(serve)) {
            e.setCancelled(true);
            p.sendActionBar(Testo.t(legno(m) ? "serve un'ascia (in vendita dal boscaiolo)" : "serve un piccone", Testo.ROSSO));
            return;
        }
        List<ItemStack> bottino = legno(m) ? List.of(new ItemStack(m)) : List.copyOf(b.getDrops(mano, p));
        if (bottino.isEmpty()) {
            e.setCancelled(true);
            p.sendActionBar(Testo.t("serve un piccone migliore", Testo.ROSSO));
            return;
        }
        e.setDropItems(false);
        e.setExpToDrop(0);
        bottino.forEach(i -> plugin.dai(p, i));
        BlockData prima = b.getBlockData().clone();
        attesa.put(b, prima);
        Material intanto = legno(m) ? Material.AIR : m.name().startsWith("DEEPSLATE_") ? Material.COBBLED_DEEPSLATE
                : m.name().startsWith("NETHER_") || m == Material.ANCIENT_DEBRIS ? Material.NETHERRACK : Material.COBBLESTONE;
        Bukkit.getScheduler().runTask(plugin, () -> b.setType(intanto, false));
        long secondi = Math.max(1, plugin.getConfig().getLong("raccolta.rigenera-secondi", 60));
        Bukkit.getScheduler().runTaskLater(plugin, () -> {
            BlockData d = attesa.remove(b);
            if (d != null) b.setBlockData(d, false);
        }, secondi * 20);
    }

    @EventHandler(priority = EventPriority.HIGH, ignoreCancelled = true)
    public void onPiazza(BlockPlaceEvent e) {
        Block b = e.getBlock();
        if (attesa.containsKey(b)) {
            e.setCancelled(true);
        } else if (legno(b.getType()) || minerale(b.getType())) {
            messi.add(chiave(b));
            salva();
        }
    }

    void ripristinaTutto() {
        attesa.forEach((b, d) -> b.setBlockData(d, false));
        attesa.clear();
    }

    // ------------------------------------------------------------------ vendita

    private double prezzo(String tipo, ItemStack i) {
        if (i == null || i.hasItemMeta() && i.getItemMeta().hasDisplayName()) return 0;
        if (tipo.equals("boscaiolo")) return legno(i.getType()) ? plugin.getConfig().getDouble("raccolta.legna", 3) : 0;
        return plugin.getConfig().getDouble("raccolta.minerali." + i.getType().name(), 0);
    }

    /** [pezzi, euro] di quello che ha addosso; se togli e' true li vende. */
    private double[] conta(Player p, String tipo, boolean togli) {
        ItemStack[] cose = p.getInventory().getStorageContents();
        double pezzi = 0, euro = 0;
        for (int k = 0; k < cose.length; k++) {
            double v = prezzo(tipo, cose[k]);
            if (v <= 0) continue;
            pezzi += cose[k].getAmount();
            euro += v * cose[k].getAmount();
            if (togli) cose[k] = null;
        }
        if (togli) p.getInventory().setStorageContents(cose);
        return new double[]{pezzi, euro};
    }

    void vendi(Player p, String tipo) {
        double[] c = conta(p, tipo, false);
        if (c[0] <= 0) {
            plugin.tutorial.dialogo(p, tipo, si -> {});
            return;
        }
        List<String> righe = List.of("Hai " + (int) c[0] + " pezzi da vendere.",
                "Ti do " + String.valueOf((int) Math.round(c[1])) + " euro. Vuoi vendere?");
        plugin.tutorial.dialogo(p, tipo, righe, true, si -> {
            if (!si) {
                plugin.tutorial.dialogo(p, tipo + "_no", x -> {});
                return;
            }
            double[] v = conta(p, tipo, true);
            if (v[0] <= 0) return;
            plugin.base.banca().versa(p.getUniqueId(), v[1]);
            plugin.quest.venduto(p);
            p.sendMessage(Testo.msg("hai venduto " + (int) v[0] + " pezzi: ", Testo.VERDE).append(Testo.n(Testo.euro(v[1]), Testo.ORO)));
            p.playSound(p.getLocation(), Sound.ENTITY_EXPERIENCE_ORB_PICKUP, 1f, 1f);
        });
    }
}
