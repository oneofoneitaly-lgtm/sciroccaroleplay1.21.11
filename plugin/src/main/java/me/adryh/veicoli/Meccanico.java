package me.adryh.veicoli;

import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.text.format.TextColor;
import net.kyori.adventure.text.format.TextDecoration;
import org.bukkit.Bukkit;
import org.bukkit.Material;
import org.bukkit.Sound;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.inventory.InventoryClickEvent;
import org.bukkit.event.inventory.InventoryDragEvent;
import org.bukkit.inventory.Inventory;
import org.bukkit.inventory.InventoryHolder;
import org.bukkit.inventory.ItemFlag;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.LeatherArmorMeta;

import java.util.List;
import java.util.UUID;

/** Menu di verniciatura del meccanico (/veicolo colore). */
final class Meccanico implements Listener {
    private final VeicoliPlugin plugin;

    Meccanico(VeicoliPlugin plugin) {
        this.plugin = plugin;
    }

    private static final class Menu implements InventoryHolder {
        private final UUID veicolo;
        private final List<Colore> colori;
        private Inventory inventario;

        private Menu(UUID veicolo, List<Colore> colori) {
            this.veicolo = veicolo;
            this.colori = colori;
        }

        @Override
        public Inventory getInventory() {
            return inventario;
        }
    }

    void apri(Player p, Veicolo v) {
        if (!v.tipo.verniciabile()) {
            p.sendMessage(Component.text("La livrea di questo mezzo non si puo' cambiare.", NamedTextColor.RED));
            return;
        }
        Menu menu = new Menu(v.id, Colore.per(v.tipo, plugin.getConfig()));
        menu.inventario = Bukkit.createInventory(menu, 18, Component.text("Vernice: " + v.tipo.nome()));
        for (int i = 0; i < menu.colori.size(); i++) menu.inventario.setItem(i, campione(menu.colori.get(i)));
        p.openInventory(menu.inventario);
    }

    private ItemStack campione(Colore c) {
        ItemStack item = new ItemStack(Material.LEATHER_CHESTPLATE);
        LeatherArmorMeta m = (LeatherArmorMeta) item.getItemMeta();
        m.setColor(Colore.vero(c.hex()));
        m.displayName(Component.text(c.nome(), TextColor.color(Colore.vero(c.hex()).asRGB()))
                .decoration(TextDecoration.ITALIC, false));
        m.addItemFlags(ItemFlag.HIDE_ATTRIBUTES, ItemFlag.HIDE_DYE);
        item.setItemMeta(m);
        return item;
    }

    @EventHandler
    public void onClick(InventoryClickEvent e) {
        if (!(e.getView().getTopInventory().getHolder() instanceof Menu menu)) return;
        e.setCancelled(true);
        int i = e.getRawSlot();
        if (i < 0 || i >= menu.colori.size() || !(e.getWhoClicked() instanceof Player p)) return;
        Veicolo v = plugin.veicolo(menu.veicolo);
        if (v == null || !p.hasPermission("veicoli.meccanico") || !plugin.vicino(p, v, 8)) {
            p.closeInventory();
            return;
        }
        Colore c = menu.colori.get(i);
        v.vernicia(i == 0 && c.hex().equals(v.tipo.colore()) ? null : c.hex());
        plugin.salva();
        p.playSound(p.getLocation(), Sound.ITEM_BRUSH_BRUSHING_GENERIC, 1f, 1f);
        p.sendMessage(Component.text(v.tipo.nome() + " verniciato: " + c.nome(), NamedTextColor.GREEN));
        p.closeInventory();
    }

    @EventHandler
    public void onTrascina(InventoryDragEvent e) {
        if (e.getView().getTopInventory().getHolder() instanceof Menu) e.setCancelled(true);
    }
}
