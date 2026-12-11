package me.adryh.citta;

import me.adryh.base.Oggetti;
import me.adryh.base.Testo;
import net.kyori.adventure.bossbar.BossBar;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.Sound;
import org.bukkit.entity.Entity;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerInteractEntityEvent;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.ItemStack;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.scheduler.BukkitRunnable;

import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.ThreadLocalRandom;

/** Rapina all'ATM: shift + click destro con un'arma in mano. */
final class Rapina implements Listener {
    private final CittaPlugin plugin;
    private final NamespacedKey atm = new NamespacedKey("sciroccabanca", "atm");
    private final Map<UUID, Long> rapinati = new HashMap<>();
    private final Set<UUID> inCorso = new HashSet<>();
    private final Set<UUID> rapinatori = new HashSet<>();

    Rapina(CittaPlugin plugin) {
        this.plugin = plugin;
    }

    /** Un'arma vera (anche di WeaponMechanics); la pistola della benzina non conta. */
    private static boolean arma(ItemStack i) {
        if (i == null || i.getType().isAir() || "pistola".equals(Oggetti.tipo(i))) return false;
        Material m = i.getType();
        if (m.name().endsWith("_SWORD") || m == Material.BOW || m == Material.CROSSBOW || m == Material.TRIDENT) return true;
        return i.hasItemMeta() && i.getItemMeta().getPersistentDataContainer().getKeys().stream()
                .anyMatch(k -> k.getNamespace().equals("weaponmechanics"));
    }

    @EventHandler(priority = EventPriority.LOW)
    public void onClick(PlayerInteractEntityEvent e) {
        if (me.adryh.base.Stati.legato(e.getPlayer())) return;
        Entity bersaglio = e.getRightClicked();
        if (!bersaglio.getPersistentDataContainer().getKeys().contains(atm)) return;
        Player p = e.getPlayer();
        if (!p.isSneaking() || !arma(p.getInventory().getItemInMainHand())) return;
        e.setCancelled(true);
        if (e.getHand() == EquipmentSlot.HAND) inizia(p, bersaglio);
    }

    private void inizia(Player p, Entity bersaglio) {
        UUID id = bersaglio.getUniqueId();
        if (inCorso.contains(id) || rapinatori.contains(p.getUniqueId())) return;
        long attendi = rapinati.getOrDefault(id, 0L) - System.currentTimeMillis();
        if (attendi > 0) {
            p.sendMessage(Testo.msg("questo atm e' vuoto, riprova tra " + (attendi / 60_000 + 1) + " minuti", Testo.ROSSO));
            return;
        }
        List<Player> fdo = plugin.inServizio("polizia", "carabinieri", "finanza");
        if (fdo.size() < plugin.getConfig().getInt("rapina.fdo-minime", 0)) {
            p.sendMessage(Testo.msg("non puoi rapinare ora: non ci sono abbastanza forze dell'ordine", Testo.ROSSO));
            return;
        }
        Location l = bersaglio.getLocation();
        String dove = l.getBlockX() + " " + l.getBlockY() + " " + l.getBlockZ();
        for (Player t : fdo) {
            t.sendMessage(Testo.msg("RAPINA IN CORSO a un atm: " + dove, Testo.ROSSO));
            t.playSound(t.getLocation(), Sound.BLOCK_NOTE_BLOCK_PLING, 1f, 2f);
        }
        int secondi = Math.max(5, plugin.getConfig().getInt("rapina.secondi", 45));
        inCorso.add(id);
        rapinatori.add(p.getUniqueId());
        BossBar barra = BossBar.bossBar(Testo.t("rapina in corso: resta vicino", Testo.ROSSO), 0f,
                BossBar.Color.RED, BossBar.Overlay.PROGRESS);
        p.showBossBar(barra);
        p.sendMessage(Testo.msg("hai iniziato la rapina, le forze dell'ordine sono state avvisate", Testo.ROSSO));

        new BukkitRunnable() {
            private int mezzi;

            private void basta() {
                p.hideBossBar(barra);
                inCorso.remove(id);
                rapinatori.remove(p.getUniqueId());
                cancel();
            }

            @Override
            public void run() {
                if (!p.isOnline() || p.isDead() || !p.getWorld().equals(l.getWorld()) || p.getLocation().distanceSquared(l) > 16) {
                    basta();
                    rapinati.put(id, System.currentTimeMillis() + 60_000);
                    if (p.isOnline()) p.sendMessage(Testo.msg("rapina fallita", Testo.ROSSO));
                    return;
                }
                barra.progress(Math.min(1f, ++mezzi / (secondi * 2f)));
                p.getWorld().playSound(l, Sound.BLOCK_ANVIL_LAND, 0.25f, 1.8f);
                if (mezzi < secondi * 2) return;
                basta();
                premia(p, id, l);
            }
        }.runTaskTimer(plugin, 10L, 10L);
    }

    private void premia(Player p, UUID id, Location l) {
        int min = plugin.getConfig().getInt("rapina.bottino-minimo", 800);
        int max = Math.max(min, plugin.getConfig().getInt("rapina.bottino-massimo", 2000));
        int bottino = ThreadLocalRandom.current().nextInt(min, max + 1) / 5 * 5;
        plugin.base.contanti().aggiungi(p.getUniqueId(), bottino);
        rapinati.put(id, System.currentTimeMillis() + plugin.getConfig().getInt("rapina.attesa-minuti", 15) * 60_000L);
        p.sendMessage(Testo.msg("colpo riuscito: " + Testo.euro(bottino) + " in contanti, scappa!", Testo.VERDE));
        // l'allarme suona per una decina di secondi
        new BukkitRunnable() {
            private int n;

            @Override
            public void run() {
                l.getWorld().playSound(l, Sound.BLOCK_NOTE_BLOCK_BIT, 4f, n % 2 == 0 ? 2f : 1.2f);
                if (++n >= 40) cancel();
            }
        }.runTaskTimer(plugin, 0L, 5L);
    }
}
