package me.adryh.base;

import org.bukkit.Location;
import org.bukkit.NamespacedKey;
import org.bukkit.Sound;
import org.bukkit.block.Block;
import org.bukkit.entity.Entity;
import org.bukkit.entity.Interaction;
import org.bukkit.entity.ItemDisplay;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerInteractEntityEvent;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.util.Transformation;
import org.joml.Quaternionf;
import org.joml.Vector3f;

import java.util.UUID;
import java.util.function.Consumer;

/** Registratore di cassa: fa quello che fa il POS, ma sta sul bancone. */
final class Cassa implements Listener {
    private static final NamespacedKey CHIAVE = new NamespacedKey("rp", "cassa");

    private final BasePlugin base;

    Cassa(BasePlugin base) {
        this.base = base;
    }

    /** La appoggia sopra il blocco guardato, col davanti verso chi la piazza. */
    private void piazza(Player p) {
        Block b = p.getTargetBlockExact(5);
        if (b == null) {
            p.sendMessage(Testo.msg("guarda il blocco su cui appoggiarla", Testo.ROSSO));
            return;
        }
        double alto = b.getBoundingBox().getMaxY();
        float yaw = Math.round(p.getLocation().getYaw() / 90) * 90f + 180;
        Location l = new Location(b.getWorld(), b.getX() + 0.5, alto, b.getZ() + 0.5, yaw, 0);
        String id = UUID.randomUUID().toString();
        l.getWorld().spawn(l, ItemDisplay.class, d -> {
            d.setItemStack(Oggetti.icona("cassa", null));
            d.setTransformation(new Transformation(new Vector3f(0, 0.5f, 0), new Quaternionf(),
                    new Vector3f(1f, 1f, 1f), new Quaternionf()));
            d.getPersistentDataContainer().set(CHIAVE, PersistentDataType.STRING, id);
        });
        l.getWorld().spawn(l, Interaction.class, i -> {
            i.setInteractionWidth(0.95f);
            i.setInteractionHeight(0.9f);
            i.setResponsive(true);
            i.getPersistentDataContainer().set(CHIAVE, PersistentDataType.STRING, id);
        });
        p.sendMessage(Testo.msg("cassa piazzata", Testo.VERDE));
    }

    private void rimuovi(Player p) {
        String id = null;
        double migliore = 25;
        for (Entity e : p.getNearbyEntities(5, 4, 5)) {
            String s = e.getPersistentDataContainer().get(CHIAVE, PersistentDataType.STRING);
            if (s != null && e.getLocation().distanceSquared(p.getLocation()) < migliore) {
                migliore = e.getLocation().distanceSquared(p.getLocation());
                id = s;
            }
        }
        if (id == null) {
            p.sendMessage(Testo.msg("nessuna cassa vicina", Testo.ROSSO));
            return;
        }
        for (Entity e : p.getNearbyEntities(8, 6, 8)) {
            if (id.equals(e.getPersistentDataContainer().get(CHIAVE, PersistentDataType.STRING))) e.remove();
        }
        p.sendMessage(Testo.msg("cassa rimossa", Testo.VERDE));
    }

    void comando(Player p, String[] a) {
        if (a.length == 1 && a[0].equalsIgnoreCase("piazza")) piazza(p);
        else if (a.length == 1 && a[0].equalsIgnoreCase("rimuovi")) rimuovi(p);
        else p.sendMessage(Testo.msg("/cassa piazza | rimuovi", Testo.GRIGIO));
    }

    @EventHandler
    public void onUsa(PlayerInteractEntityEvent e) {
        if (me.adryh.base.Stati.legato(e.getPlayer())) return;
        if (!(e.getRightClicked() instanceof Interaction i)
                || !i.getPersistentDataContainer().has(CHIAVE, PersistentDataType.STRING)) return;
        e.setCancelled(true);
        if (e.getHand() != EquipmentSlot.HAND) return;
        Player p = e.getPlayer();
        Consumer<Player> app = base.appPos(p);
        if (app == null) {
            p.sendMessage(Testo.msg("la cassa e' per chi e' in servizio in un lavoro che incassa", Testo.ROSSO));
            return;
        }
        p.playSound(i.getLocation(), Sound.BLOCK_NOTE_BLOCK_BELL, 0.8f, 1.8f);
        app.accept(p);
    }
}
