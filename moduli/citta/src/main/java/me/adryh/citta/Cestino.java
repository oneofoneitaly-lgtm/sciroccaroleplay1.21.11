package me.adryh.citta;

import me.adryh.base.Menu;
import me.adryh.base.Testo;
import org.bukkit.Bukkit;
import org.bukkit.Sound;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.inventory.InventoryCloseEvent;
import org.bukkit.inventory.Inventory;
import org.bukkit.inventory.InventoryHolder;

import java.util.Arrays;
import java.util.Objects;

/** Il cestino: quello che ci lasci dentro sparisce quando chiudi. */
final class Cestino implements Listener {
    private static final class Bidone implements InventoryHolder {
        private Inventory inventario;

        @Override
        public Inventory getInventory() {
            return inventario;
        }
    }

    Cestino(CittaPlugin plugin) {
    }

    void apri(Player p) {
        Bidone b = new Bidone();
        b.inventario = Bukkit.createInventory(b, 27, Menu.sfondo("cestino", "cestino"));
        p.openInventory(b.inventario);
        p.playSound(p.getLocation(), Sound.BLOCK_BARREL_OPEN, 1f, 0.8f);
    }

    @EventHandler
    public void onChiudi(InventoryCloseEvent e) {
        if (!(e.getInventory().getHolder() instanceof Bidone) || !(e.getPlayer() instanceof Player p)) return;
        if (Arrays.stream(e.getInventory().getContents()).anyMatch(Objects::nonNull)) {
            p.sendMessage(Testo.msg("hai buttato via tutto", Testo.GRIGIO));
        }
        e.getInventory().clear();
        p.playSound(p.getLocation(), Sound.BLOCK_BARREL_CLOSE, 1f, 0.8f);
    }
}
